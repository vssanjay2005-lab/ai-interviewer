import os
from typing import Any, Optional
from urllib.parse import quote

import requests


API_URL = "https://api.bey.dev/v1"


class BeyondPresenceClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("BEYOND_PRESENCE_API_KEY")
        if not self.api_key:
            raise ValueError(
                "BEYOND_PRESENCE_API_KEY is missing. Add your Beyond Presence API "
                "key to the project's .env file or Streamlit Cloud Secrets to load avatars."
            )

    def _request(self, method: str, path: str, **kwargs) -> Any:
        try:
            response = requests.request(
                method,
                f"{API_URL}{path}",
                headers={"x-api-key": self.api_key},
                timeout=20,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise RuntimeError(
                "Could not reach Beyond Presence. Check your internet connection and try again."
            ) from exc

        if not response.ok:
            try:
                detail = response.json().get("detail")
            except (ValueError, AttributeError):
                detail = None

            if response.status_code == 401:
                raise ValueError(
                    "Beyond Presence rejected the API key. Create a key in Studio > "
                    "Settings > API Keys and update BEYOND_PRESENCE_API_KEY in .env "
                    "or Streamlit Cloud Secrets."
                )
            if response.status_code == 402:
                raise ValueError(
                    detail or "Your Beyond Presence plan does not allow this action."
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
            avatars.extend(
                avatar
                for avatar in page.get("data", [])
                if avatar.get("status") == "available"
                and avatar.get("id")
                and avatar.get("name")
            )

            if not page.get("has_more"):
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
    ) -> dict:
        prompt = (
            f"You are an experienced, encouraging, and rigorous interviewer for the "
            f"{role} role. You are interviewing {candidate_name}. Conduct a five-question "
            "mock interview. Ask one concise question at a time, wait for the candidate "
            "to answer before continuing, and ask relevant technical and behavioral "
            "questions for the role. Do not provide answers for the candidate. At the end, "
            "thank them and clearly conclude the interview."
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
            conversation_id = next(
                (
                    conversation["id"]
                    for conversation in page.get("data", [])
                    if conversation.get("agent_id") == agent_id
                    and conversation.get("id")
                ),
                None,
            )
            if conversation_id:
                break
            if not page.get("has_more"):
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

        messages = self._request(
            "GET",
            f"/conversations/{quote(conversation_id, safe='')}/messages",
        )
        return [
            {
                "role": "assistant" if item.get("sender") == "ai" else "user",
                "content": item.get("message", "").strip(),
            }
            for item in messages
            if item.get("sender") in ("ai", "user")
            and item.get("message", "").strip()
        ]
