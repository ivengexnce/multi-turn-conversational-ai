import os
import time
import requests

class GeminiService:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        self.system_prompt = "You are a helpful assistant. Maintain context across the conversation."

    def generate_response(self, user_message: str, history: list) -> str:
        if not self.api_key:
            return "Error: GEMINI_API_KEY is not configured in .env."

        # Format multi-turn context
        contents = [
            {"role": "user", "parts": [{"text": self.system_prompt}]}
        ]

        for turn in history:
            contents.append({"role": "user", "parts": [{"text": turn["user"]}]})
            contents.append({"role": "model", "parts": [{"text": turn["assistant"]}]})

        contents.append({"role": "user", "parts": [{"text": user_message}]})

        # Max 3 retries with exponential backoff
        max_retries = 3
        backoff = 1.0

        for attempt in range(max_retries):
            try:
                response = requests.post(
                    self.endpoint,
                    json={"contents": contents},
                    headers={"Content-Type": "application/json"},
                    timeout=15
                )

                if response.status_code == 200:
                    data = response.json()
                    return data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "No response generated.")
                elif response.status_code in [429, 500, 503]:
                    time.sleep(backoff)
                    backoff *= 2.0
                else:
                    return f"API Error: HTTP {response.status_code} - {response.text}"
            except requests.exceptions.RequestException as e:
                if attempt == max_retries - 1:
                    return f"Connection Failed: {str(e)}"
                time.sleep(backoff)
                backoff *= 2.0

        return "Service unavailable after 3 retry attempts."
