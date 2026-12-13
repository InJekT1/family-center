import os
import json
import uuid
import ssl
import urllib.request
from datetime import datetime, date

def get_recommended_checkups(members: list, completed_codes: set, today: date) -> list:
    recs = []
    for m in members:
        if not m.birth_date:
            continue
        try:
            bdate = datetime.strptime(m.birth_date[:10], "%Y-%m-%d").date()
            age_years = (today - bdate).days // 365
            age_months = (today - bdate).days // 30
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
    try:
        ctx = ssl._create_unverified_context()
        oauth_host = "ngw.devices.sberbank.ru:9443"
        api_host = "gigachat.devices.sberbank.ru"
        
        req_tok = urllib.request.Request(
            f"https://{oauth_host}/api/v2/oauth",
            data=b"scope=GIGACHAT_API_PERS",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/json",
                "RqUID": str(uuid.uuid4()),
                "Authorization": f"Basic {auth_key}"
            }
        )
        with urllib.request.urlopen(req_tok, context=ctx, timeout=15) as r1:
            raw_tok = r1.read().decode("utf-8", errors="ignore")
            access_token = json.loads(raw_tok).get("access_token")
        if not access_token:
            return f"⚠️ Не удалось получить токен GigaChat. Ответ: {raw_tok[:120]}"

        body = json.dumps({
            "model": "GigaChat",
            "messages": [
                {"role": "system", "content": "Ты полезный семейный ИИ-помощник. Отвечай кратко, по делу и на русском языке."},
                {"role": "user", "content": prompt}
            ]
        }).encode("utf-8")
        req_chat = urllib.request.Request(
            f"https://{api_host}/api/v1/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {access_token}"
            }
        )
        with urllib.request.urlopen(req_chat, context=ctx, timeout=25) as r2:
            raw_chat = r2.read().decode("utf-8", errors="ignore")
            choices = json.loads(raw_chat).get("choices", [])
            if choices:
                return choices[0]["message"]["content"]
    except urllib.error.HTTPError as he:
        err_body = he.read().decode("utf-8", errors="ignore")
        return f"⚠️ Ошибка GigaChat ({he.code}): {err_body[:150]}"
    except Exception as e:
        return f"⚠️ Ошибка связи с GigaChat: {e}"
    return "🤖 Помощник на связи!"
