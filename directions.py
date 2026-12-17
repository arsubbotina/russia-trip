"""Street travel times and links for the locations in the city catalog."""

import json
import logging
import math
import re
import time
from dataclasses import dataclass
from functools import lru_cache
from threading import Lock
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

from settings import CONFIG, HTTPS_CONTEXT

LOGGER = logging.getLogger(__name__)
CACHE_SECONDS = 24 * 60 * 60
RETRY_SECONDS = 10 * 60
CITY_SLUGS = {1: "moscow", 2: "spb", 3: "kazan"}
CITY_CENTERS = {1: (37.6176, 55.7558), 2: (30.3141, 59.9386), 3: (49.1064, 55.7961)}
OSRM_HOST = "https://routing.openstreetmap.de"
OSRM_HEADERS = {"User-Agent": "RussiaTrip-Educational/2.0 (small university demo)"}
_cache = {}
_lock = Lock()
_last_osrm_request = 0


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@dataclass(frozen=True)
class Leg:
    minutes: int
    walking: bool
    meters: int | None = None
    source: str = "estimate"


def point(place):
    return place["lon"], place["lat"]


def _coordinate(location):
    return f"{location[0]:.6f},{location[1]:.6f}"


def map_place(city_id, place):
    name = place["name"]
    search = f'{name}, {place["address"]}' if place.get("address") else name
    return f"https://2gis.ru/{CITY_SLUGS[city_id]}/search/{quote(search, safe='')}"


def map_transition(city_id, left, right, walking):
    return map_route(city_id, [left, right], walking)


def map_route(city_id, places, walking):
    mode = "pedestrian" if walking else "car"
    coordinates = "%7C".join(_coordinate(point(place)) for place in places)
    return f"https://2gis.ru/{CITY_SLUGS[city_id]}/directions/tab/{mode}/points/{coordinates}"


def in_city_area(city_id, location):
    lon, lat = location
    center_lon, center_lat = CITY_CENTERS[city_id]
    return (abs(lon - center_lon) <= 1.2 and abs(lat - center_lat) <= 0.65)


def geocode(city_id, city, address):
    key = CONFIG.get("TWOGIS_API_KEY")
    if not key:
        raise ValueError("Поиск по адресу требует подключения 2ГИС. Выбери место из списка или введи координаты.")
    params = urlencode({"key": key, "q": f"{city}, {address}", "fields": "items.point,items.full_address_name"})
    request = Request("https://catalog.api.2gis.com/3.0/items/geocode?" + params)
    try:
        data = _read(request, timeout=4)
        for item in data.get("result", {}).get("items", []):
            location = item.get("point")
            if location and in_city_area(city_id, point(location)):
                return {"name": item.get("full_address_name") or item.get("name") or address, **location}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        LOGGER.info("2GIS geocoder unavailable: %s", type(error).__name__)
        raise ValueError("Поиск адресов 2ГИС недоступен. Выбери место из списка или введи координаты.") from None
    raise ValueError("2ГИС не нашёл этот адрес. Уточни улицу и номер дома.")


def _gis_route(points, walking):
    body = {
        "points": [{"lon": lon, "lat": lat, "type": "pref" if 0 < index < len(points) - 1 else "stop"}
                   for index, (lon, lat) in enumerate(points)],
        "transport": "walking" if walking else "driving",
        "route_mode": "fastest", "locale": "ru", "output": "detailed", "alternative": 0,
    }
    request = Request(
        "https://routing.api.2gis.com/routing/7.0.0/global?" + urlencode({"key": CONFIG["TWOGIS_API_KEY"]}),
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json"},
    )
    return _read(request, timeout=4)["result"][0]


def street_route(left, right, walking):
    if not CONFIG.get("TWOGIS_API_KEY"):
        return None
    try:
        route = _gis_route((point(left), point(right)), walking)
        leg = _measurement(route["total_duration"], route["total_distance"], walking, "2gis")
        if leg:
            instructions = []
            for maneuver in route.get("maneuvers", []):
                parts = (maneuver.get("comment"), maneuver.get("outcoming_path_comment"))
                line = " · ".join(dict.fromkeys(part for part in parts if isinstance(part, str) and part))
                if line:
                    instructions.append(line)
            return leg, instructions
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        LOGGER.info("2GIS route unavailable: %s", type(error).__name__)
    return None


def _gis_lines(route):
    # 2GIS returns ordered WKT components in manoeuvres and at the two ends.
    def geometry(section):
        item = section.get("geometry", [])
        return [item] if isinstance(item, dict) else item

    sections = geometry(route.get("begin_pedestrian_path") or {})
    for maneuver in route.get("maneuvers", []):
        sections.extend(geometry(maneuver.get("outcoming_path") or {}))
    sections.extend(geometry(route.get("end_pedestrian_path") or {}))
    lines = []
    for part in sections:
        match = re.fullmatch(r"LINESTRING(?: Z)?\s*\(([^()]*)\)", part.get("selection", ""))
        if match:
            coordinates = [tuple(map(float, coordinate.split()[:2])) for coordinate in match[1].split(",")]
            if len(coordinates) >= 2 and all(len(p) == 2 and all(map(math.isfinite, p)) for p in coordinates):
                lines.append(coordinates)
    return lines


@lru_cache(maxsize=64)
def route_map(points, walking, interval):
    map_key = CONFIG.get("TWOGIS_MAPGL_KEY")
    if map_key and CONFIG.get("TWOGIS_API_KEY"):
        try:
            lines = _gis_lines(_gis_route(points, walking))
            if lines:
                return {"lines": lines, "provider": "2gis", "map_key": map_key}
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
            LOGGER.info("2GIS map route unavailable: %s", type(error).__name__)
    if CONFIG.get("OSM_ROUTING", "1") != "0":
        try:
            profile = "foot" if walking else "car"
            coordinates = ";".join(map(_coordinate, points))
            request = Request(
                f"{OSRM_HOST}/routed-{profile}/route/v1/driving/{coordinates}"
                "?overview=full&geometries=geojson&alternatives=false",
                headers=OSRM_HEADERS,
            )
            with _lock:
                _pace_osrm()
                data = _read(request, timeout=5)
            path = data["routes"][0]["geometry"]["coordinates"]
            if len(path) >= 2 and all(len(p) == 2 and all(map(math.isfinite, p)) for p in path):
                return {"lines": [path], "provider": "osm"}
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
            LOGGER.info("OSRM map route unavailable: %s", type(error).__name__)
    return {"lines": [], "provider": None}


def _read(request, timeout):
    with build_opener(NoRedirect(), HTTPSHandler(context=HTTPS_CONTEXT)).open(request, timeout=timeout) as response:
        return json.load(response)


def _measurement(seconds, meters, walking, source):
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0
           for value in (seconds, meters)):
        return None
    return Leg(max(1, math.ceil(seconds / 60)), walking, round(meters), source)


def _gis_matrix(points, walking):
    params = urlencode({"key": CONFIG["TWOGIS_API_KEY"], "version": "2.0"})
    indexes = list(range(len(points)))
    body = {
        "points": [{"lon": lon, "lat": lat} for lon, lat in points],
        "sources": indexes,
        "targets": indexes,
        "transport": "walking" if walking else "driving",
    }
    request = Request(
        "https://routing.api.2gis.com/get_dist_matrix?" + params,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    result = {}
    for entry in _read(request, timeout=5)["routes"]:
        origin, destination = entry["source_id"], entry["target_id"]
        if entry["status"] != "OK" or not 0 <= origin < len(points) or not 0 <= destination < len(points):
            continue
        leg = _measurement(entry["duration"], entry["distance"], walking, "2gis")
        if leg:
            result[points[origin], points[destination]] = leg
    return result


def _pace_osrm():
    global _last_osrm_request
    delay = 1.05 - (time.monotonic() - _last_osrm_request)
    if delay > 0:
        time.sleep(delay)
    _last_osrm_request = time.monotonic()


def _osm_matrix(points, walking):
    _pace_osrm()
    profile = "foot" if walking else "car"
    coordinates = ";".join(map(_coordinate, points))
    request = Request(
        f"{OSRM_HOST}/routed-{profile}/table/v1/driving/"
        f"{coordinates}?annotations=duration,distance",
        headers=OSRM_HEADERS,
    )
    data = _read(request, timeout=3)
    if data["code"] != "Ok":
        return {}
    result = {}
    for origin, left in enumerate(points):
        for destination, right in enumerate(points):
            leg = _measurement(
                data["durations"][origin][destination],
                data["distances"][origin][destination],
                walking, "osm",
            )
            if leg:
                result[left, right] = leg
    return result


def _load_city(provider, points):
    try:
        walking = provider(points, walking=True)
    except (URLError, OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        LOGGER.info("Walking routing unavailable: %s", type(error).__name__)
        return {}, {}
    if not walking:
        return {}, {}
    try:
        driving = provider(points, walking=False)
    except (URLError, OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        LOGGER.info("Driving routing unavailable: %s", type(error).__name__)
        driving = {}
    return walking, driving


def for_city(places):
    """Reuse the two small matrices for a city across requests."""
    points = tuple(sorted(set(map(point, places))))
    if len(points) < 2:
        return {}, {}
    with _lock:
        cache = _cache.get(points)
        if cache and cache[0] > time.monotonic():
            return cache[1]
        matrices = ({}, {})
        if CONFIG.get("TWOGIS_API_KEY") and len(points) <= 25:
            matrices = _load_city(_gis_matrix, points)
        if not matrices[0] and CONFIG.get("OSM_ROUTING", "1") != "0":
            matrices = _load_city(_osm_matrix, points)
        age = CACHE_SECONDS if all(matrices) else RETRY_SECONDS
        _cache[points] = time.monotonic() + age, matrices
        return matrices
