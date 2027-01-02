"""Background Open-Meteo precipitation alerts delivered through V2 Web Push."""
import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from urllib.request import Request, urlopen

from sqlalchemy import select

from .identity.models import User
from .push.models import PushSubscriptionV2
from .push.service import send_push_to_user

logger = logging.getLogger(__name__)
_CACHE_TTL_SECONDS = 30 * 60
_forecast_cache: dict[tuple[float, float], tuple[float, dict]] = {}
_SNOW_CODES = {71, 73, 75, 77, 85, 86}
_RAIN_CODES = set(range(51, 66)) | {80, 81, 82} | set(range(95, 100))


def _get_hourly_forecast(latitude: float, longitude: float) -> dict:
    key = (round(float(latitude), 4), round(float(longitude), 4))
    cached = _forecast_cache.get(key)
    now_mono = time.monotonic()
    if cached and now_mono - cached[0] < _CACHE_TTL_SECONDS:
        return cached[1]
    url = (
        "https://api.open-meteo.com/v1/forecast?latitude=" + str(key[0])
        + "&longitude=" + str(key[1])
        + "&hourly=temperature_2m,weather_code&forecast_days=2&timezone=auto"
    )
    request = Request(url, headers={"User-Agent": "FamilyCenter/2.0 weather-alerts"})
    with urlopen(request, timeout=12) as response:
        payload = json.loads(response.read().decode("utf-8"))
    _forecast_cache[key] = (now_mono, payload)
    return payload


def _nearest_hour_index(times: list[str], target: datetime) -> int | None:
    best_index, best_delta = None, None
    for index, value in enumerate(times):
        try:
            stamp = datetime.fromisoformat(value)
        except (TypeError, ValueError):
            continue
        delta = abs((stamp - target).total_seconds())
        if best_delta is None or delta < best_delta:
            best_index, best_delta = index, delta
    return best_index if best_delta is not None and best_delta <= 3600 else None


def run_weather_alert_tick(session_factory) -> int:
    sent_count = 0
    with session_factory() as db:
        users = db.scalars(
            select(User).join(PushSubscriptionV2, PushSubscriptionV2.user_id == User.id)
            .where(User.weather_alerts_enabled.is_(True)).distinct()
        ).all()
        for user in users:
            if user.weather_lat is None or user.weather_lon is None:
                continue
            try:
                forecast = _get_hourly_forecast(user.weather_lat, user.weather_lon)
                hourly = forecast.get("hourly") or {}
                times = hourly.get("time") or []
                codes = hourly.get("weather_code") or hourly.get("weathercode") or []
                temps = hourly.get("temperature_2m") or []
                offset_seconds = int(forecast.get("utc_offset_seconds") or 0)
                local_now = datetime.utcnow() + timedelta(seconds=offset_seconds)
                current_index = _nearest_hour_index(times, local_now)
                target_index = _nearest_hour_index(times, local_now + timedelta(hours=2))
                if current_index is None or target_index is None or current_index >= len(codes) or target_index >= len(codes):
                    continue
                current_code, target_code = int(codes[current_index]), int(codes[target_index])
                if current_code >= 51 or target_code not in (_SNOW_CODES | _RAIN_CODES):
                    continue
                target_time = datetime.fromisoformat(times[target_index]).strftime("%Y-%m-%dT%H")
                event_key = f"{target_time}:{target_code}"
                if user.last_weather_alert_key == event_key:
                    continue
                temp_value = temps[target_index] if target_index < len(temps) else None
                temp_text = str(round(float(temp_value))) if temp_value is not None else "?"
                if target_code in _SNOW_CODES:
                    title = "❄️ Ожидается снег"
                    body = f"❄️ Через 2 часа ожидается снег (около {temp_text}°)"
                else:
                    title = "🌧️ Ожидается дождь"
                    body = f"🌧️ Через 2 часа ожидается дождь (около {temp_text}°)"
                delivered = send_push_to_user(db, user.id, title, body, "/?section=today", None)
                if delivered > 0:
                    user.last_weather_alert_key = event_key[:80]
                    db.commit()
                    sent_count += delivered
            except Exception:
                logger.exception("Weather alert processing failed for user_id=%s", user.id)
    return sent_count


async def weather_alert_loop(session_factory):
    while True:
        try:
            await asyncio.to_thread(run_weather_alert_tick, session_factory)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("V2 weather alert tick failed")
        await asyncio.sleep(_CACHE_TTL_SECONDS)
