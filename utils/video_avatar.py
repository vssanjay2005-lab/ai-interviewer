from typing import Any, Optional
from urllib.parse import quote

import requests

from utils.secrets import get_secret


DEFAULT_API_URL = "https://api.bey.dev/v1"


def _normalize_api_url(url: Optional[str]) -> str:
    base = (url or DEFAULT_API_URL).strip().rstrip("/")
    if not base:
        return DEFAULT_API_URL
    if base.endswith("api.bey.dev"):
        return f"{base}/v1"
    return base


class BeyondPresenceClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
    ):
        self.api_key = get_secret("BEYOND_PRESENCE_API_KEY", explicit=api_key)
        self.api_url = _normalize_api_url(
            api_url or get_secret("BEYOND_PRESENCE_API_URL")
        )
        if not self.api_key:
            raise ValueError(
                "BEYOND_PRESENCE_API_KEY is missing. Add BEYOND_PRESENCE_API_KEY "
                "(or BEY_API_KEY) to your .env file, Streamlit Cloud Secrets, or "
                "the API Keys panel in setup."
            )
        if any(ch in self.api_key for ch in ("\r", "\n")):
            raise ValueError(
                "BEYOND_PRESENCE_API_KEY contains invalid newline characters. "
                "Update BEYOND_PRESENCE_API_KEY in .env or Streamlit Cloud Secrets."
            )

    def _request(self, method: str, path: str, **kwargs) -> Any:
        try:
            response = requests.request(
                method,
                f"{self.api_url}{path}",
                headers={"x-api-key": self.api_key},
                timeout=20,
                **kwargs,
            )
        except requests.exceptions.InvalidHeader as exc:
            raise ValueError(
                "BEYOND_PRESENCE_API_KEY has an invalid format. Remove extra spaces, "
                "newlines, or quotes in .env or Streamlit Cloud Secrets."
            ) from exc
        except requests.RequestException as exc:
            raise RuntimeError(
                "Could not reach Beyond Presence. Check your internet connection and try again."
            ) from exc

        if not response.ok:
            try:
                payload = response.json()
                detail = payload.get("detail") if isinstance(payload, dict) else None
            except (ValueError, AttributeError):
                detail = None

            if response.status_code in (401, 403):
                raise ValueError(
                    "Beyond Presence rejected the API key. Create or copy a valid key "
                    "in Beyond Presence Studio > Settings > API Keys and update "
                    "BEYOND_PRESENCE_API_KEY in .env or Streamlit Cloud Secrets."
                )
            if response.status_code == 402:
                raise ValueError(
                    detail or "Your Beyond Presence plan does not allow this action."
                )
            if response.status_code == 429:
                raise RuntimeError(
                    detail or "Beyond Presence rate or concurrency limit reached. Please retry shortly."
                )
            raise RuntimeError(
                detail or f"Beyond Presence returned HTTP {response.status_code}."
            )

        try:
            return response.json()
        except ValueError as exc:
            raise RuntimeError("Beyond Presence returned an invalid response.") from exc

    def list_avatars(self) -> list[dict]:
        avatars = []
        cursor = None

        while True:
            params = {"limit": 50}
            if cursor:
                params["cursor"] = cursor
            page = self._request("GET", "/avatars", params=params)
            items = page if isinstance(page, list) else page.get("data", [])
            avatars.extend(
                avatar
                for avatar in items
                if isinstance(avatar, dict)
                and avatar.get("status") == "available"
                and avatar.get("id")
                and avatar.get("name")
            )

            if isinstance(page, list) or not page.get("has_more"):
                return avatars
            cursor = page.get("next_cursor")
            if not cursor:
                raise RuntimeError(
                    "Beyond Presence indicated more avatars but returned no next page cursor."
                )

    def create_interview_agent(
        self,
        avatar_id: str,
        candidate_name: str,
        role: str,
        resume_text: str = "",
    ) -> dict:
        resume_context = ""
        if resume_text and resume_text.strip():
            excerpt = resume_text.strip()[:2000]
            resume_context = (
                f"\n\nCandidate resume excerpt to tailor your questions:\n{excerpt}"
            )

        prompt = (
            f"You are an experienced, encouraging, and rigorous interviewer for the "
            f"{role} role. You are interviewing {candidate_name}. Conduct a five-question "
            "mock interview. Ask one concise question at a time, wait for the candidate "
            "to answer before continuing, and ask relevant technical and behavioral "
            "questions for the role. Do not provide answers for the candidate. At the end, "
            f"thank them and clearly conclude the interview.{resume_context}"
        )
        agent = self._request(
            "POST",
            "/agents",
            json={
                "name": "AI Interview Practice",
                "avatar_id": avatar_id,
                "system_prompt": prompt,
                "greeting": (
                    f"Welcome, {candidate_name}. I will interview you for the {role} role. "
                    "To begin, tell me briefly about yourself."
                ),
                "language": "en",
                "max_session_length_minutes": 60,
            },
        )
        if not agent.get("id"):
            raise RuntimeError("Beyond Presence created an agent without returning its ID.")
        return agent

    def get_agent_url(self, agent_id: str) -> str:
        if not agent_id.strip():
            raise ValueError("Beyond Presence did not return an agent ID.")
        return f"https://bey.chat/{quote(agent_id.strip(), safe='')}"

    def get_transcript(self, agent_id: str) -> list[dict]:
        cursor = None
        conversation_id = None

        while True:
            params = {"limit": 50}
            if cursor:
                params["cursor"] = cursor
            page = self._request("GET", "/conversations", params=params)
            conversations = page if isinstance(page, list) else page.get("data", [])
            conversation_id = next(
                (
                    conversation["id"]
                    for conversation in conversations
                    if isinstance(conversation, dict)
                    and conversation.get("agent_id") == agent_id
                    and conversation.get("id")
                ),
                None,
            )
            if conversation_id:
                break
            if isinstance(page, list) or not page.get("has_more"):
                break
            cursor = page.get("next_cursor")
            if not cursor:
                raise RuntimeError(
                    "Beyond Presence returned a conversation page without its next cursor."
                )

        if not conversation_id:
            raise ValueError(
                "No avatar conversation was found yet. Start and finish the voice call, "
                "then try again."
            )

        payload = self._request(
            "GET",
            f"/conversations/{quote(conversation_id, safe='')}/messages",
        )
        messages = payload if isinstance(payload, list) else payload.get("data", [])
        return [
            {
                "role": "assistant" if item.get("sender") == "ai" else "user",
                "content": item.get("message", "").strip(),
            }
            for item in messages
            if isinstance(item, dict)
            and item.get("sender") in ("ai", "user")
            and item.get("message", "").strip()
        ]
