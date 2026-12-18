

import json
import logging
import math
import time
from datetime import datetime, timedelta
from functools import lru_cache
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from settings import HTTPS_CONTEXT


LOGGER = logging.getLogger(__name__)
LOCAL_TIME = ZoneInfo("Europe/Moscow")
ATTRIBUTION = "https://open-meteo.com/"

CITY_COORDINATES = {
    1: (55.7558, 37.6173),
    2: (59.9343, 30.3351),
    3: (55.7961, 49.1064),
}

FIELDS = (
    "temperature_2m",
    "apparent_temperature",
    "weather_code",
    "wind_speed_10m",
)


def today():
    return datetime.now(LOCAL_TIME).date()


def _get_json(url, params):
    request = Request(
        url + "?" + urlencode(params),
        headers={
            "User-Agent": "RussiaTrip/1.0 (https://github.com/arsubbotina/russia-trip)",
            "Accept": "application/json",
        },
    )
    with urlopen(request, context=HTTPS_CONTEXT, timeout=10) as response:
        return json.load(response)


def _condition(code):
    if code == 0:
        return "ясно"
    if code in (1, 2, 3):
        return "облачно"
    if code in (45, 48):
        return "туман"
    if code in (51, 53, 55, 56, 57):
        return "морось"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "дождь"
    if code in (71, 73, 75, 77, 85, 86):
        return "снег"
    if code in (95, 96, 99):
        return "гроза"
    return "нет описания"


def _sample(values):
    if not all(
        type(value) in (int, float) and math.isfinite(value)
        for value in values
    ):
        return None

    temperature, apparent, code, wind = values
    return {
        "temperature": round(temperature),
        "feels_like": round(apparent),
        "condition": _condition(code),
        "wind": round(wind),
    }


def _open_meteo(latitude, longitude):
    data = _get_json(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": latitude,
            "longitude": longitude,
            "timezone": LOCAL_TIME.key,
            "forecast_days": 16,
            "current": ",".join(FIELDS),
            "hourly": ",".join(FIELDS),
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
        },
    )

    current = data.get("current") or {}
    observation = _sample([current.get(name) for name in FIELDS])
    if observation and current.get("time"):
        observation["time"] = datetime.fromisoformat(
            current["time"]
        ).strftime("%d.%m %H:%M")

    hourly = data.get("hourly") or {}
    samples = []
    for stamp, *values in zip(
        hourly.get("time", []),
        *(hourly.get(name, []) for name in FIELDS),
    ):
        sample = _sample(values)
        if sample:
            samples.append((datetime.fromisoformat(stamp), sample))

    if not samples:
        raise ValueError("Open-Meteo returned no hourly forecast")
    return observation, samples


def _met_condition(symbol):
    translations = (
        ("thunder", "гроза"),
        ("sleet", "мокрый снег"),
        ("snow", "снег"),
        ("rain", "дождь"),
        ("fog", "туман"),
        ("partlycloudy", "переменная облачность"),
        ("cloud", "облачно"),
        ("fair", "малооблачно"),
        ("clearsky", "ясно"),
    )
    for fragment, condition in translations:
        if fragment in symbol:
            return condition
    return "нет описания"


def _met_norway(latitude, longitude):
    data = _get_json(
        "https://api.met.no/weatherapi/locationforecast/2.0/compact",
        {"lat": latitude, "lon": longitude},
    )

    samples = []
    for entry in data["properties"]["timeseries"]:
        forecast = entry["data"]
        hour = forecast.get("next_1_hours")
        if not hour:
            continue

        details = forecast["instant"]["details"]
        temperature = round(details["air_temperature"])
        stamp = datetime.fromisoformat(entry["time"].replace("Z", "+00:00"))
        local_stamp = stamp.astimezone(LOCAL_TIME).replace(tzinfo=None)

        samples.append((
            local_stamp,
            {
                "temperature": temperature,
                # MET Norway не передаёт ощущаемую температуру в этом ответе.
                "feels_like": None,
                "condition": _met_condition(hour["summary"]["symbol_code"]),
                "wind": round(details["wind_speed"] * 3.6),
            },
        ))

    if not samples:
        raise ValueError("MET Norway returned no hourly forecast")
    return None, samples


@lru_cache(maxsize=12)
def _load(city_id, interval):
    latitude, longitude = CITY_COORDINATES[city_id]

    try:
        return _open_meteo(latitude, longitude)
    except HTTPError as error:
        if error.code != 429:
            raise
        LOGGER.warning(
            "Weather: Open-Meteo returned 429 for city %s; trying MET Norway",
            city_id,
        )

    return _met_norway(latitude, longitude)


def _for_window(samples, day, start, duration):
    if duration <= 0:
        return None

    begin = datetime.combine(day, datetime.min.time()) + timedelta(minutes=start)
    end = begin + timedelta(minutes=duration)
    in_window = [
        sample for stamp, sample in samples
        if stamp < end and stamp + timedelta(hours=1) > begin
    ]
    if not in_window:
        return None

    conditions = list(dict.fromkeys(item["condition"] for item in in_window))
    temperatures = [item["temperature"] for item in in_window]
    comfort = [
        item["temperature"] if item["feels_like"] is None else item["feels_like"]
        for item in in_window
    ]

    reason = None
    if "гроза" in conditions:
        reason = "в часы прогулки возможна гроза"
    elif {"дождь", "морось", "снег", "мокрый снег"}.intersection(conditions):
        reason = "в часы прогулки ожидаются осадки"
    elif min(comfort) <= -12 or max(comfort) >= 33:
        reason = "некомфортная температура на улице"
    elif max(item["wind"] for item in in_window) >= 35:
        reason = "сильный ветер"

    return {
        "conditions": conditions,
        "min_temperature": min(temperatures),
        "max_temperature": max(temperatures),
        "indoor_reason": reason,
    }


def for_trip(city_id, first_day, windows):
    try:
        current, hourly = _load(int(city_id), int(time.time() // 900))
    except (OSError, ValueError, TypeError, KeyError) as error:
        LOGGER.warning("Weather forecast unavailable for city %s: %s", city_id, error)
        return None, [None for _ in windows]

    forecasts = [
        _for_window(hourly, first_day + timedelta(days=index), start, duration)
        for index, (start, duration) in enumerate(windows)
    ]
    return current, forecasts
