import os
import json
import uuid
import httpx

from .checkups import get_recommended_checkups

async def ask_gigachat(prompt: str) -> str:
    auth_key = os.getenv("GIGACHAT_AUTH_KEY", "").strip()
    if not auth_key:
        return (
            "🤖 Я ваш личный семейный помощник!\n"
            "• Отправляйте сюда списки покупок и пересылайте их супругу.\n"
            "• Чтобы включить генеративные ответы нейросети GigaChat от Сбера, добавьте ключ в переменную GIGACHAT_AUTH_KEY."
        )
    timeout = httpx.Timeout(25.0, connect=10.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            token_response = await client.post(
                "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
                data={"scope": "GIGACHAT_API_PERS"},
                headers={
                    "Accept": "application/json",
                    "RqUID": str(uuid.uuid4()),
                    "Authorization": f"Basic {auth_key}",
                },
            )
            token_response.raise_for_status()
            access_token = token_response.json().get("access_token")
            if not access_token:
                return "⚠️ Не удалось получить токен GigaChat."
            chat_response = await client.post(
                "https://gigachat.devices.sberbank.ru/api/v1/chat/completions",
                json={
                    "model": "GigaChat",
                    "messages": [
                        {"role": "system", "content": "Ты полезный семейный ИИ-помощник. Отвечай кратко, по делу и на русском языке."},
                        {"role": "user", "content": prompt},
                    ],
                },
                headers={"Accept": "application/json", "Authorization": f"Bearer {access_token}"},
            )
            chat_response.raise_for_status()
            choices = chat_response.json().get("choices", [])
            if choices:
                return choices[0]["message"]["content"]
    except httpx.HTTPStatusError as exc:
        return f"⚠️ Ошибка GigaChat ({exc.response.status_code}): {exc.response.text[:150]}"
    except Exception as exc:
        return f"⚠️ Ошибка связи с GigaChat: {str(exc)[:150]}"
    return "🤖 Помощник на связи!"
