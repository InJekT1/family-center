import os
import json
import uuid
import httpx
from datetime import datetime, date

def get_recommended_checkups(members: list, completed_codes: set, today: date) -> list:
    recs = []
    for m in members:
        if not m.birth_date:
            continue
        try:
            bdate = datetime.strptime(m.birth_date[:10], "%Y-%m-%d").date()
            age_years = today.year - bdate.year - ((today.month, today.day) < (bdate.month, bdate.day))
            age_months = (today.year - bdate.year) * 12 + today.month - bdate.month
            if today.day < bdate.day:
                age_months -= 1
        except Exception:
            continue

        items = []
        if age_years < 18:
            age_lbl = f"{age_months} мес." if age_years < 2 else f"{age_years} лет"
            items.append(("514n_ped", "Педиатр (ежегодный профилактический осмотр)"))
            items.append(("514n_dent", "Детский стоматолог (профосмотр 1 раз в год)"))
            items.append(("514n_blood", "Общий анализ крови и мочи"))
            if age_years in (1, 3, 6, 7, 10, 14, 15, 16, 17):
                items.extend([
                    ("514n_neuro", "Невролог"),
                    ("514n_oph", "Офтальмолог (проверка зрения)"),
                    ("514n_ent", "Оториноларинголог (ЛОР)"),
                    ("514n_surg", "Детский хирург / Ортопед"),
                ])
            if age_years >= 14:
                items.append(("514n_endo", "Детский эндокринолог и УЗИ брюшной полости"))
        else:
            age_lbl = f"{age_years} лет"
            items.extend([
                ("404n_ther", "Терапевт + измерение АД и ИМТ"),
                ("404n_fluor", "Флюорография / Рентген лёгких (раз в 1–2 года)"),
                ("404n_blood", "Анализ крови на глюкозу и общий холестерин"),
                ("404n_ecg", "ЭКГ (электрокардиография)"),
                ("404n_oph", "Офтальмолог (измерение внутриглазного давления с 40 лет)"),
            ])
            if m.gender == "F":
                items.append(("404n_gyn", "Акушер-гинеколог + цитология (ежегодно)"))
                if age_years >= 40:
                    items.append(("404n_mammo", "Маммография (раз в 2 года)"))
            if age_years >= 40:
                items.append(("404n_fgds", "Эзофагогастродуоденоскопия (ФГДС) в 45 лет"))

        for code, title in items:
            full_code = f"{m.id}_{today.year}_{code}"
            if full_code not in completed_codes:
                recs.append({
                    "member_id": m.id,
                    "member_name": m.display_name,
                    "age_label": age_lbl,
                    "code": full_code,
                    "title": title
                })
    return recs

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
