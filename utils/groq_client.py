import json
import re
from typing import Iterable, Optional

from utils.secrets import get_secret


CHAT_MODEL = "openai/gpt-oss-120b"


def _is_reasoning_model(model: str) -> bool:
    lowered = model.lower()
    return "gpt-oss" in lowered or "qwen3" in lowered or "deepseek-r1" in lowered


class GroqClient:
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = get_secret("GROQ_API_KEY", explicit=api_key)
        if not self.api_key:
            raise ValueError(
                "GROQ_API_KEY is missing. Add your Groq API key to .env, "
                "Streamlit Cloud Secrets, or the API Keys panel in setup."
            )
        if any(ch in self.api_key for ch in ("\r", "\n")):
            raise ValueError(
                "GROQ_API_KEY contains invalid newline characters. "
                "Update GROQ_API_KEY in .env or Streamlit Cloud Secrets."
            )
        self.model = model or CHAT_MODEL
        try:
            from groq import (
                APIConnectionError,
                APITimeoutError,
                AuthenticationError,
                BadRequestError,
                Groq,
                RateLimitError,
            )

            self._auth_error = AuthenticationError
            self._conn_errors = (APIConnectionError, APITimeoutError)
            self._rate_error = RateLimitError
            self._bad_request_error = BadRequestError
            self.client = Groq(api_key=self.api_key, timeout=30.0)
        except ImportError as exc:
            raise RuntimeError("The groq package is not installed.") from exc

    def _create_completion(
        self,
        messages: list[dict],
        max_completion_tokens: int,
        response_format: Optional[dict] = None,
    ):
        kwargs: dict = {
            "model": self.model,
            "messages": messages,
            "max_completion_tokens": max_completion_tokens,
        }
        if _is_reasoning_model(self.model):
            kwargs["reasoning_effort"] = "low"
        if response_format is not None:
            kwargs["response_format"] = response_format

        try:
            return self.client.chat.completions.create(**kwargs)
        except self._bad_request_error:
            # Retry without optional parameters if the selected model rejects them.
            kwargs.pop("reasoning_effort", None)
            kwargs.pop("response_format", None)
            return self.client.chat.completions.create(**kwargs)
        except self._auth_error as exc:
            raise ValueError(
                "Groq rejected the API key. Verify GROQ_API_KEY in .env or "
                "Streamlit Cloud Secrets (remove any extra spaces or quotes)."
            ) from exc
        except self._rate_error as exc:
            raise RuntimeError(
                "Groq rate limit reached. Please wait a few seconds and try again."
            ) from exc
        except self._conn_errors as exc:
            raise RuntimeError(
                "Could not reach Groq. Check your internet connection and try again."
            ) from exc

    def chat(
        self,
        messages: Iterable[dict],
        max_tokens: int = 500,
        response_format: Optional[dict] = None,
    ) -> str:
        message_list = list(messages)
        # Reasoning models spend completion tokens on hidden chain-of-thought
        # before emitting final content; ensure enough headroom so content is not empty.
        token_budget = max(max_tokens, 600) if _is_reasoning_model(self.model) else max_tokens

        response = self._create_completion(
            message_list,
            max_completion_tokens=token_budget,
            response_format=response_format,
        )
        choice = response.choices[0]
        content = choice.message.content

        if (not isinstance(content, str) or not content.strip()) and (
            getattr(choice, "finish_reason", None) == "length"
        ):
            retry_budget = max(token_budget * 2, 1600)
            response = self._create_completion(
                message_list,
                max_completion_tokens=retry_budget,
                response_format=response_format,
            )
            content = response.choices[0].message.content

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Groq returned an empty response. Please retry.")
        return content.strip()

    def test_connection(self) -> None:
        """Verify that the Groq API key authenticates successfully."""
        try:
            self.client.models.list()
        except self._auth_error as exc:
            raise ValueError(
                "Groq rejected the API key. Verify GROQ_API_KEY in .env or "
                "Streamlit Cloud Secrets."
            ) from exc
        except self._conn_errors as exc:
            raise RuntimeError(
                "Could not reach Groq. Check your internet connection and try again."
            ) from exc

    def evaluate(
        self,
        role: str,
        transcript: list[dict],
        resume_text: Optional[str] = None,
    ) -> dict:
        system = (
            "Analyze the following interview transcript for the role of "
            f"{role}. Provide a fair, constructive evaluation in strict JSON "
            "format with: overall_score (int 0-100), technical_score "
            "(int 0-100), communication_score (int 0-100), resume_alignment_score "
            "(int 0-100), strengths (list of exactly 3 strings), improvements "
            "(list of exactly 3 strings), and final_verdict (string)."
        )
        if resume_text:
            system += f"\n\nCandidate resume for resume-alignment scoring:\n{resume_text}"
        response = self.chat(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(transcript, ensure_ascii=False)},
            ],
            max_tokens=2048,
            response_format={"type": "json_object"},
        )
        cleaned = response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

        try:
            result = json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if not match:
                raise ValueError("The evaluator returned invalid JSON. Please retry.")
            result = json.loads(match.group(0))

        required = {
            "overall_score",
            "technical_score",
            "communication_score",
            "strengths",
            "improvements",
            "final_verdict",
        }
        if not required.issubset(result):
            raise ValueError("The evaluator returned an incomplete result.")
        return result
