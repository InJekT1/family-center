"""Pure legacy formatting, validation and password-policy helpers."""
import ipaddress
import re
from datetime import date, datetime
from urllib.parse import urlsplit


def check_password_errors(pw: str) -> str:
    missing = []
    if len(pw) < 8:
        missing.append("минимум 8 символов")
    if not re.search(r"[A-ZА-Я]", pw):
        missing.append("заглавная буква (A-Z)")
    if not re.search(r"[a-zа-я]", pw):
        missing.append("строчная буква (a-z)")
    if not re.search(r"\d", pw):
        missing.append("цифра (0-9)")
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", pw):
        missing.append("спецсимвол (!@#$% и т.д.)")
    if missing:
        return "Вы ввели неподходящий пароль, попробуйте снова. Отсутствует: " + ", ".join(missing) + "."
    return ""


def format_money(value):
    try:
        val = float(value or 0)
        if val.is_integer():
            return f"{int(val):,}".replace(",", " ")
        return f"{val:,.2f}".replace(",", " ")
    except Exception:
        return str(value)

def format_date_ru(value):
    if not value:
        return ""
    if isinstance(value, (datetime, date)):
        return value.strftime("%d.%m.%Y")
    try:
        dt = datetime.strptime(str(value)[:10], "%Y-%m-%d")
        return dt.strftime("%d.%m.%Y")
    except Exception:
        return str(value)


def format_age_ru(value):
    try:
        n = abs(int(value))
    except Exception:
        return f"{value} лет"
    if 11 <= (n % 100) <= 14:
        word = "лет"
    elif n % 10 == 1:
        word = "год"
    elif n % 10 in (2, 3, 4):
        word = "года"
    else:
        word = "лет"
    return f"{n} {word}"

MONTHS_RU_NOM = {
    "01": "январь", "02": "февраль", "03": "март", "04": "апрель",
    "05": "май", "06": "июнь", "07": "июль", "08": "август",
    "09": "сентябрь", "10": "октябрь", "11": "ноябрь", "12": "декабрь"
}

def safe_external_url(value: str) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 2048:
        return ""
    try:
        parsed = urlsplit(raw)
        if parsed.scheme.lower() in ("http", "https") and parsed.netloc and parsed.hostname:
            return raw
    except ValueError:
        pass
    return ""


def is_safe_push_endpoint(value: str) -> bool:
    raw = str(value or "").strip()
    if not raw or len(raw) > 2048:
        return False
    try:
        parsed = urlsplit(raw)
        host = (parsed.hostname or "").lower().rstrip(".")
        if (
            parsed.scheme.lower() != "https"
            or not host
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 443)
            or host in {"localhost", "metadata.google.internal"}
            or host.endswith((".local", ".internal", ".localhost", ".test", ".invalid"))
        ):
            return False
        try:
            address = ipaddress.ip_address(host)
            if not address.is_global:
                return False
        except ValueError:
            if "." not in host:
                return False
        return True
    except ValueError:
        return False


def normalize_expiry_date(value):
    raw = str(value or "").strip()
    if not raw:
        return ""
    if re.fullmatch(r"(0[1-9]|1[0-2])[./](19|20)\d{2}", raw):
        month, year = re.split(r"[./]", raw)
        return f"{year}-{month}"
    if re.fullmatch(r"(19|20)\d{2}-(0[1-9]|1[0-2])", raw):
        return raw
    return ""


def format_expiry_ru(value):
    s = str(value or "").strip()
    if len(s) >= 7 and s[4] == "-":
        yr, mo = s[:4], s[5:7]
        return f"{MONTHS_RU_NOM.get(mo, mo)} {yr}"
    if len(s) >= 7 and s[2] == ".":
        mo, yr = s[:2], s[3:7]
        return f"{MONTHS_RU_NOM.get(mo, mo)} {yr}"
    return s
