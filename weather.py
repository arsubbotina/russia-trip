"""Current conditions and hourly forecasts for the cities in the catalog."""

import json
import logging
import math
import time
from datetime import datetime, timedelta
from functools import lru_cache
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from settings import HTTPS_CONTEXT

LOGGER = logging.getLogger(__name__)
LOCAL_TIME = ZoneInfo("Europe/Moscow")
ATTRIBUTION = "https://open-meteo.com/"

FIELDS = (
    "temperature_2m",
    "apparent_temperature",
    "weather_code",
    "wind_speed_10m",
)

CITY_COORDINATES = {
    1: (55.7558, 37.6173),
    2: (59.9343, 30.3351),
    3: (55.7961, 49.1064),
}


def today():
    return datetime.now(LOCAL_TIME).date()


def _condition(code):
    if code == 0:
        return "ясно"
    if code in {1, 2, 3}:
        return "облачно"
    if code in {45, 48}:
        return "туман"
    if code in {51, 53, 55, 56, 57}:
        return "морось"
    if code in {61, 63, 65, 66, 67, 80, 81, 82}:
        return "дождь"
    if code in {71, 73, 75, 77, 85, 86}:
        return "снег"
    if code in {95, 96, 99}:
        return "гроза"
    return "нет описания"


def _sample(values):
    temperature, apparent, code, wind = values

    if not all(
        type(value) in (float, int)
        and math.isfinite(value)
        for value in values
    ):
        return None

    return {
        "temperature": round(temperature),
        "feels_like": round(apparent),
        "condition": _condition(code),
        "wind": round(wind),
    }


@lru_cache(maxsize=12)
def _load(city_id, interval):

    latitude, longitude = CITY_COORDINATES[int(city_id)]

    params = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "timezone": LOCAL_TIME.key,
        "forecast_days": 16,
        "current": ",".join(FIELDS),
        "hourly": ",".join(FIELDS),
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
    })

    url = "https://api.open-meteo.com/v1/forecast?" + params

    request = Request(
        url,
        headers={
            "User-Agent": "RussiaTrip/1.0",
            "Accept": "application/json",
        },
    )

    for attempt in range(2):
        try:
            with urlopen(
                request,
                context=HTTPS_CONTEXT,
                timeout=10,
            ) as response:
                data = json.load(response)

            if data.get("error"):
                raise ValueError(
                    data.get("reason", "Weather API error")
                )

            current = data.get("current") or {}

            observation = _sample(
                [current.get(name) for name in FIELDS]
            )

            if observation and current.get("time"):
                observation["time"] = datetime.fromisoformat(
                    current["time"]
                ).strftime("%d.%m %H:%M")

            hourly = data.get("hourly") or {}

            samples = []

            for stamp, *values in zip(
                hourly.get("time", []),
                *(hourly.get(name, []) for name in FIELDS)
            ):
                sample = _sample(values)

                if sample:
                    samples.append((
                        datetime.fromisoformat(stamp),
                        sample,
                    ))

            if not samples:
                raise ValueError("No hourly weather data")

            LOGGER.info(
                "Weather forecast loaded: city=%s, hours=%s",
                city_id,
                len(samples),
            )

            return observation, samples

        except (OSError, ValueError, TypeError, KeyError) as error:

            LOGGER.warning(
                "Weather forecast attempt %s failed: %s: %s",
                attempt + 1,
                type(error).__name__,
                error,
            )

            if attempt == 1:
                raise

            if getattr(error, "code", None) in (400, 401, 403, 429):
                raise

            time.sleep(0.5)


def _for_window(samples, day, start, duration):

    begin = datetime.combine(
        day,
        datetime.min.time()
    ) + timedelta(minutes=start)

    end = begin + timedelta(minutes=duration)

    in_window = [
        sample
        for stamp, sample in samples
        if stamp < end
        and stamp + timedelta(hours=1) > begin
    ]

    if not duration or not in_window:
        return None

    conditions = list(dict.fromkeys(
        sample["condition"]
        for sample in in_window
    ))

    feels_like = min(
        sample["feels_like"]
        for sample in in_window
    )

    max_feels_like = max(
        sample["feels_like"]
        for sample in in_window
    )

    wind = max(
        sample["wind"]
        for sample in in_window
    )

    reason = None

    if "гроза" in conditions:
        reason = "в часы прогулки возможна гроза"

    elif set(conditions).intersection(
        ("дождь", "морось", "снег")
    ):
        reason = "в часы прогулки ожидаются осадки"

    elif feels_like <= -12 or max_feels_like >= 33:
        reason = "некомфортная температура на улице"

    elif wind >= 35:
        reason = "сильный ветер"

    return {
        "conditions": conditions,
        "min_temperature": min(
            sample["temperature"]
            for sample in in_window
        ),
        "max_temperature": max(
            sample["temperature"]
            for sample in in_window
        ),
        "indoor_reason": reason,
    }


def for_trip(city_id, first_day, windows):

    try:
        current, hourly = _load(
            city_id,
            int(time.time() // 900)
        )

    except (OSError, ValueError, TypeError, KeyError):
        LOGGER.exception(
            "Weather forecast unavailable for city %s",
            city_id,
        )
        return None, [None for _ in windows]

    forecasts = [
        _for_window(
            hourly,
            first_day + timedelta(days=index),
            start,
            duration,
        )
        for index, (start, duration) in enumerate(windows)
    ]

    return current, forecasts
