import os
import time

import requests


class LLMClient:
    """通过deepseek调用 LLM。"""

    def __init__(
        self,
        model: str = "deepseek-flash",
        max_retries: int = 3,
    ):
        api_key = os.getenv("DEEPSEEK_API_KEY")

        if not api_key:
            raise RuntimeError(
                "没有找到 DEEPSEEK_API_KEY 环境变量。"
            )

        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries

        self.url = (
            "https://api.deepseek.com/chat/completions"
        )

    def chat(
        self,
        messages: list,
        tools: list,
    ) -> tuple[dict, str]:

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",    
            "thinking": {
                "type": "disabled",
            },
        }

        last_error = None

        for attempt in range(
            1,
            self.max_retries + 1,
        ):
            try:
                response = requests.post(
                    self.url,
                    headers=headers,
                    json=payload,
                    timeout=120,
                )

                if response.status_code == 429:
                    print(
                        f"[Network Retry] Rate limit on attempt "
                        f"{attempt}/{self.max_retries}"
                    )

                    if attempt < self.max_retries:
                        time.sleep(5 * attempt)
                        continue

                if not response.ok:
                    raise RuntimeError(
                        "LLM API request failed.\n"
                        f"Status: {response.status_code}\n"
                        f"Response: {repr(response.text[:2000])}"
                    )

                data = response.json()

                message = (
                    data["choices"][0]["message"]
                )

                actual_model = data.get(
                    "model",
                    self.model,
                )

                return message, actual_model

            except (
                requests.exceptions.SSLError,
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout,
            ) as e:

                last_error = e

                print(
                    f"[Network Retry] 请求失败 "
                    f"({attempt}/{self.max_retries}): "
                    f"{type(e).__name__}"
                )

                if attempt < self.max_retries:
                    time.sleep(2 * attempt)

        raise RuntimeError(
            "LLM API 连续请求失败。\n"
            f"Last error: {last_error}"
        )
