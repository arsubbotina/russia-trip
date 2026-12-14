import json
import math
import re
import sqlite3
from contextlib import closing
from urllib.parse import urlsplit

import build_route as engine
import directions
from settings import ROOT

CAFES = json.loads((ROOT / "data" / "cafes.json").read_text(encoding="utf-8"))
AIRPORTS = {
    1: [
        {"code": "SVO", "name": "Шереметьево", "minutes": 60},
        {"code": "DME", "name": "Домодедово", "minutes": 75},
        {"code": "VKO", "name": "Внуково", "minutes": 65},
        {"code": "ZIA", "name": "Жуковский", "minutes": 100},
    ],
    2: [{"code": "LED", "name": "Пулково", "minutes": 60}],
    3: [{"code": "KZN", "name": "Казань", "minutes": 55}],
}
DAY_MINUTES = 480
FOOD_MINUTES = 35
FOOD_EXTRA_MINUTES = 10
ARRIVAL_MINUTES = 35
MIN_AIRPORT_RESERVE = 120
MIN_CITY_MINUTES = 30


def connect():
    db = sqlite3.connect((ROOT / "travel_routes.db").as_uri() + "?mode=ro", uri=True)
    db.execute("PRAGMA foreign_keys = ON")
    db.row_factory = sqlite3.Row
    return closing(db)


def catalog():
    with connect() as db:
        cities = [
            {**dict(city), "airports": AIRPORTS.get(city["id"], [])}
            for city in db.execute(
                "SELECT id, name, tagline FROM cities ORDER BY sort_order, id"
            )
        ]
        popular = [dict(route) for route in db.execute(
            "SELECT route_id, title, city, days, description FROM popular_routes ORDER BY route_id"
        )]
    return cities, popular


def _text(payload, field, limit):
    value = payload.get(field, "")
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f"Допустимая длина поля — до {limit} символов.")
    return value.strip()


def _number(payload, field, label, low, high, default=None):
    value = payload.get(field)
    if value is None or value == "":
        return default
    if isinstance(value, bool) or not re.fullmatch(r"[0-9]{1,6}", str(value)):
        raise ValueError(f"Поле «{label}» должно содержать целое число.")
    value = int(value)
    if value < low or value > high:
        raise ValueError(f"«{label}»: укажи число от {low} до {high}.")
    return value


def _time(payload, field, default):
    time = _text(payload, field, 5) or default
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", time):
        raise ValueError("Укажи время в формате ЧЧ:ММ.")
    return engine.parse_time(time)


def _clock(minutes):
    offset, minute = divmod(minutes, 1440)
    return engine.fmt(minute) + (" (+1 день)" if offset else "")


def _airport(city_id, code):
    for airport in AIRPORTS.get(city_id, []):
        if airport["code"] == code:
            return airport
    raise ValueError("Выбери аэропорт для пересадки.")


def _distance(left, right):
    lat1, lat2 = math.radians(left["lat"]), math.radians(right["lat"])
    d_lat = lat2 - lat1
    d_lon = math.radians(right["lon"] - left["lon"])
    haversine = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(min(1, haversine)))


class CityTravel:
    def __init__(self, city_id, places, distances, transport="auto"):
        self.transport = transport
        self.places = {place["id"]: place for place in places}
        self.distances = distances
        cafes = CAFES.get(str(city_id), [])
        self.walking, self.driving = directions.for_city(places + cafes)

    def leg(self, left, right):
        pair = directions.point(left), directions.point(right)
        walk = self.walking.get(pair)
        drive = self.driving.get(pair)
        original = self.distances.get((left.get("id"), right.get("id")))
        km, walk_minutes = original or (_distance(left, right), None)
        if walk_minutes is None:
            walk_minutes = max(1, round(km * 1.3 / 5 * 60))
        if self.transport == "walking":
            return walk or directions.Leg(walk_minutes, walking=True)
        if self.transport == "driving":
            return drive or directions.Leg(round(10 + km * 3), walking=False)
        if walk and (walk.minutes <= engine.WALK_LIMIT_MIN or drive is None or walk.minutes <= drive.minutes):
            return walk
        if walk is None and walk_minutes <= engine.WALK_LIMIT_MIN:
            return directions.Leg(walk_minutes, walking=True)
        return drive or directions.Leg(round(10 + km * 3), walking=False)

    def minutes(self, origin_id, destination_id):
        return self.leg(self.places[origin_id], self.places[destination_id]).minutes


def _food_stop(day, cafes, travel, start, available):
    elapsed = 0
    best = None
    for index, anchor in enumerate(day):
        elapsed += anchor["visit_minutes"]
        following = day[index + 1] if index + 1 < len(day) else None
        direct = travel.leg(anchor, following).minutes if following else 0
        for cafe in cafes:
            approach = travel.leg(anchor, cafe)
            if not approach.walking or approach.minutes > 15:
                continue
            there = approach.minutes
            onward = travel.leg(cafe, following).minutes if following else 0
            extra = max(0, there + onward - direct) + FOOD_MINUTES
            arrival = (start + elapsed + there) % 1440
            if extra > available or not 11 * 60 <= arrival <= 20 * 60:
                continue
            score = extra + abs(arrival - 13 * 60) / 18 + (5 if cafe["category"] == "Перекус" else 0)
            if best is None or score < best[0]:
                best = (score, index, cafe)
        elapsed += direct
    if best is None:
        return day
    _, anchor_index, cafe = best
    meal = {
        **cafe, "visit_minutes": FOOD_MINUTES, "kind": "food",
        "description": cafe["address"], "price_rub": None,
    }
    return day[:anchor_index + 1] + [meal] + day[anchor_index + 1:]


def _web_url(value):
    return value if value and urlsplit(value).scheme in {"https", "http"} else ""


def _schedule(sequence, travel, city_id, start, reasons, number, limit=None, max_leg=None):
    steps = []
    clock = start
    included = []
    for place in sequence:
        incoming = None
        if included:
            previous = included[-1]
            leg = travel.leg(previous, place)
            actual = directions.street_route(previous, place, leg.walking)
            leg, instructions = actual or (leg, [])
            if max_leg is not None and leg.minutes > max_leg:
                continue
            if limit is not None and clock + leg.minutes + place["visit_minutes"] > limit:
                continue
            clock += leg.minutes
            incoming = {
                "minutes": leg.minutes,
                "meters": leg.meters,
                "instructions": instructions,
                "source": leg.source,
                "mode": "пешком" if leg.walking else "на машине",
                "map": directions.map_transition(city_id, previous, place, leg.walking),
            }
        end = clock + place["visit_minutes"]
        steps.append({
            "id": place.get("id"),
            "name": place["name"],
            "description": place.get("description") or "",
            "category": place["category"],
            "kind": place.get("kind", "sight"),
            "price": place.get("price_rub"),
            "free": bool(place.get("is_free")),
            "start": _clock(clock),
            "end": _clock(end),
            "minutes": place["visit_minutes"],
            "leg": incoming,
            "reason": reasons.get(str(place.get("id")), ""),
            "map": directions.map_place(city_id, place),
            "website": _web_url(place.get("website")),
        })
        clock = end
        included.append(place)
    modes = {step["leg"]["mode"] for step in steps if step["leg"]}
    day_map = directions.map_route(city_id, included, "пешком" in modes) if len(modes) == 1 else None
    return {"map": day_map, "number": number, "minutes": clock - start, "steps": steps, "end": _clock(clock)}


def _city_settings(payload, city):
    mode = payload.get("mode", "trip")
    if mode == "trip":
        duration = _text(payload, "duration", 40) or "1 день"
        if not re.fullmatch(r"[0-9]+(?:[.,][0-9]+)?\s*(?:день|дня|дней|дн\.?|сутки|суток|недел[яьиь]|недель|нед\.?|час(?:а|ов)?|ч\.?)", duration, re.I):
            raise ValueError("Укажи длительность, например «1 день», «3 дня» или «6 часов».")
        days, hours = engine.parse_duration(duration)
        number = float(re.match(r"[0-9]+(?:[.,][0-9]+)?", duration)[0].replace(",", "."))
        if number <= 0 or days > 14 or hours > 12:
            raise ValueError("Можно запланировать до 14 дней или до 12 часов.")
        start = _time(payload, "start", "10:00")
        minutes = min(round(hours * 60), 1440 - start)
        return mode, days, start, minutes, None

    if mode != "layover":
        raise ValueError("Выбери тип маршрута.")
    arrival = _time(payload, "start", "10:00")
    total = _number(payload, "layover_minutes", "Длительность пересадки", 60, 1380, 420)
    inbound = _airport(city["id"], _text(payload, "airport_in", 4))
    outbound = _airport(city["id"], _text(payload, "airport_out", 4))
    to_city = _number(payload, "to_city", "Дорога в город", 10, 300, inbound["minutes"])
    to_airport = _number(payload, "to_airport", "Дорога в аэропорт", 10, 300, outbound["minutes"])
    before_flight = _number(
        payload, "reserve", "Запас до вылета", MIN_AIRPORT_RESERVE, 360, 150,
    )
    city_start = arrival + ARRIVAL_MINUTES + to_city
    city_end = arrival + total - to_airport - before_flight
    info = {
        "from": _text(payload, "from", 60),
        "to": _text(payload, "to", 60),
        "airport_in": inbound["name"],
        "airport_out": outbound["name"],
        "arrival": _clock(arrival),
        "departure": _clock(arrival + total),
        "arrival_buffer": ARRIVAL_MINUTES,
        "to_city": to_city,
        "to_airport": to_airport,
        "reserve": before_flight,
        "city_start": _clock(city_start),
        "leave_city": _clock(city_end) if city_end >= city_start else None,
        "arrive_airport": _clock(arrival + total - before_flight) if city_end >= city_start else None,
        "free_minutes": max(0, city_end - city_start),
        "total": total,
    }
    return mode, 1, city_start, max(0, city_end - city_start), info


def _windows(payload, count, start, minutes):
    arrival = 0
    departure = count * 1440
    if payload.get("arrival"):
        arrival = _time(payload, "arrival", "") + _number(payload, "arrival_buffer", "После прибытия", 0, 720, 0)
    if payload.get("departure"):
        departure = ((count - 1) * 1440 + _time(payload, "departure", "")
                     - _number(payload, "departure_buffer", "До отъезда", 0, 720, 0))
    windows = []
    for day in range(count):
        midnight = day * 1440
        begin = max(start, arrival - midnight)
        end = min(1440, begin + minutes, departure - midnight)
        windows.append((min(begin, 1440), max(0, end - begin)))
    return windows


def _catalog_day(places, minutes, tags, budget, people, max_leg, travel, start, cafes):
    kwargs = dict(tags=frozenset(tags), money=budget, people=people, max_leg=max_leg,
                  strict_budget=True, travel_minutes=travel.minutes)
    for available in (minutes - FOOD_MINUTES - FOOD_EXTRA_MINUTES, minutes):
        days, _ = engine.build_days(places, None, 1, available, set(), **kwargs)
        if days:
            day = days[0]
            if available == minutes:
                return day
            gap = minutes - engine.route_totals([day], None, travel_minutes=travel.minutes)[0]
            if len(_food_stop(day, cafes, travel, start, gap)) > len(day):
                return day
    return []


def _append_day(result, places, travel, city_id, start, minutes, reasons, number, max_leg=None, add_cafe=True, enforce_window=True):
    if not places:
        return
    used = engine.route_totals([places], None, travel_minutes=travel.minutes)[0]
    sequence = _food_stop(places, CAFES.get(str(city_id), []), travel, start, minutes - used) if add_cafe else places
    day = _schedule(sequence, travel, city_id, start, reasons, number, start + minutes if enforce_window else None, max_leg)
    if enforce_window:
        day["window"] = [_clock(start), _clock(start + minutes)]
    result["days"].append(day)


def _totals(result):
    result["tickets_per_person"] = sum(step["price"] or 0 for day in result["days"] for step in day["steps"])
    result["tickets_total"] = result["tickets_per_person"] * result["people"]
    result["minutes"] = sum(day["minutes"] for day in result["days"])
    return result


def make_plan(payload, recommender=None):
    requested_city = _text(payload, "city", 100)
    prefs = _text(payload, "prefs", 550)
    people = _number(payload, "people", "Количество человек", 1, 50, 1)
    budget = _number(payload, "budget", "Бюджет на билеты", 0, 999999)
    with connect() as db:
        city = engine.find_city(db, requested_city)
        if not city:
            raise ValueError("Выбери Москву, Санкт-Петербург или Казань.")
        if "days" in payload or "hours" in payload:
            count = _number(payload, "days", "Дней в городе", 1, 14, 1)
            raw = str(payload.get("hours", "4")).replace(",", ".")
            if not re.fullmatch(r"[0-9]{1,2}(?:[.]0|[.]5)?", raw) or not 0.5 <= float(raw) <= 12:
                raise ValueError("Укажи от 0,5 до 12 часов с шагом в полчаса.")
            start = _time(payload, "start", "10:00")
            minutes = round(float(raw) * 60)
            mode, layover = "trip", None
        else:
            mode, count, start, minutes, layover = _city_settings(payload, city)
        tags, max_leg = engine.parse_preferences(db, prefs)
        places = engine.load_places(db, city["id"])
        distances = engine.load_distances(db, city["id"])
    result = {
        "city": city["name"], "mode": mode, "requested_days": count, "days": [],
        "layover": layover, "source": "algorithm", "people": people,
    }
    windows = [(start, minutes)] if layover else _windows(payload, count, start, minutes)
    if not any(length for _, length in windows):
        result["message"] = "После учёта прибытия, отъезда и запаса времени часов на прогулку не осталось."
        return _totals(result)
    transport = payload.get("transport", "auto")
    if transport not in ("walking", "driving", "auto"):
        raise ValueError("Выбери способ передвижения.")
    travel = CityTravel(city["id"], places, distances, transport)
    candidates = list(places)
    suggestion = None
    reasons = {}
    if recommender:
        for index, cafe in enumerate(CAFES.get(str(city["id"]), [])):
            candidates.append({**cafe, "id": f"cafe-{index}", "kind": "food",
                               "description": cafe["address"], "price_rub": None,
                               "visit_minutes": FOOD_MINUTES})
        travel.places.update({p["id"]: p for p in candidates})
        transfers = [[travel.minutes(a["id"], b["id"]) if a != b else 0 for b in candidates] for a in candidates]
        suggestion = recommender(city["name"], [[_clock(t), _clock(t+n), n] for t, n in windows],
                                 sorted(tags), prefs, candidates, transfers, budget, people, max_leg)
        if suggestion:
            _, reasons = suggestion
            result["source"] = "ai"
    by_id = {str(p["id"]): p for p in candidates}
    spent = 0
    remaining = list(places)
    for number, (start, minutes) in enumerate(windows, 1):
        if not minutes:
            continue
        if suggestion:
            day = []
            used = cost = 0
            for key in suggestion[0][number - 1]:
                place = by_id[key]
                leg = travel.minutes(day[-1]["id"], place["id"]) if day else 0
                visit = leg + place["visit_minutes"]
                price = people * (place["price_rub"] or 0)
                if (leg <= max_leg and used + visit <= minutes
                        and (budget is None or spent + cost + price <= budget)):
                    day.append(place)
                    used += visit
                    cost += price
        else:
            day = _catalog_day(remaining, minutes, tags, None if budget is None else budget - spent,
                               people, max_leg, travel, start, CAFES.get(str(city["id"]), []))
        if day:
            _append_day(result, day, travel, city["id"], start, minutes, reasons, number, max_leg, add_cafe=not suggestion)
            stops = result["days"][-1]["steps"]
            used_ids = {step["id"] for step in stops}
            remaining = [p for p in remaining if p["id"] not in used_ids]
            spent += people * sum(step["price"] or 0 for step in stops)
    if suggestion and not result["days"]:
        fallback = make_plan(payload)
        fallback["ai_message"] = "Вариант ИИ не уложился в ограничения. Использован подбор по каталогу."
        return fallback
    if not result["days"]:
        result["message"] = "Для доступного времени и бюджета подходящих остановок не нашлось."
    elif len(result["days"]) < count:
        result["message"] = "В расписании показаны дни, на которые удалось подобрать остановки."
    return _totals(result)


def popular_plan(route_id):
    with connect() as db:
        route = db.execute("""
            SELECT r.city_id, r.title, c.name FROM routes r
            JOIN cities c ON r.city_id = c.id
            WHERE r.is_popular = 1 AND r.id = ?
        """, (route_id,)).fetchone()
        if route is None:
            return None
        places = {p["id"]: p for p in engine.load_places(db, route["city_id"])}
        distances = engine.load_distances(db, route["city_id"])
        grouped = {}
        for item in db.execute("""
            SELECT day_number, place_id FROM route_items WHERE route_id = ?
            ORDER BY day_number, position
        """, (route_id,)):
            grouped.setdefault(item["day_number"], []).append(places[item["place_id"]])
    days = list(grouped.values())
    result = {
        "city": route["name"], "title": route["title"], "mode": "trip",
        "source": "catalog", "people": 1, "days": [], "requested_days": len(days),
        "layover": None,
    }
    travel = CityTravel(route["city_id"], list(places.values()), distances)
    for number, day in enumerate(days, 1):
        minutes = max(DAY_MINUTES, engine.route_totals([day], None, travel_minutes=travel.minutes)[0])
        _append_day(result, day, travel, route["city_id"], 600, minutes, {}, number, enforce_window=False)
    return _totals(result)
