import json
import os
from typing import Iterable, Optional


CHAT_MODEL = "openai/gpt-oss-120b"


class GroqClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY is not configured.")
        try:
            from groq import Groq

            self.client = Groq(api_key=self.api_key)
        except ImportError as exc:
            raise RuntimeError("The groq package is not installed.") from exc

    def chat(
        self,
        messages: Iterable[dict],
        max_tokens: int = 500,
    ) -> str:
        response = self.client.chat.completions.create(
            model=CHAT_MODEL,
            messages=list(messages),
            max_completion_tokens=max_tokens,
        )
        content = response.choices[0].message.content
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Groq returned an empty response. Please retry.")
        return content.strip()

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
            max_tokens=900,
        )
        cleaned = response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        result = json.loads(cleaned)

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
