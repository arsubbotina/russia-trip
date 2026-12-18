import json
import math
import re
import sqlite3
import time
from contextlib import closing
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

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
ARRIVAL_MINUTES = 35
MIN_AIRPORT_RESERVE = 120


def connect():
    db = sqlite3.connect((ROOT / "travel_routes.db").as_uri() + "?mode=ro", uri=True)
    db.execute("PRAGMA foreign_keys = ON")
    db.row_factory = sqlite3.Row
    return closing(db)


def catalog():
    with connect() as db:
        cities = [
            {
                **dict(city),
                "airports": AIRPORTS.get(city["id"], []),
                "start_places": [
                    {"id": p["id"], "name": p["name"]}
                    for p in engine.load_places(db, city["id"])
                ],
            }
            for city in db.execute(
                "SELECT id, name, tagline FROM cities ORDER BY sort_order, id"
            )
        ]
        popular = [dict(route) for route in db.execute(
            "SELECT route_id, title, city, days, description "
            "FROM popular_routes ORDER BY route_id"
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
    value = _text(payload, field, 5) or default
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise ValueError("Укажи время в формате ЧЧ:ММ.")
    return engine.parse_time(value)


def _trip_date(payload):
    value = _text(payload, "trip_date", 10)
    today = datetime.now(ZoneInfo("Europe/Moscow")).date()
    if not value:
        return today
    try:
        first_day = date.fromisoformat(value)
    except ValueError:
        raise ValueError("Укажи дату начала поездки.") from None
    if not today <= first_day <= today + timedelta(days=366):
        raise ValueError("Укажи дату начала от сегодняшнего дня до года вперёд.")
    return first_day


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
    haversine = (
        math.sin(d_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2
    )
    return 6371 * 2 * math.asin(math.sqrt(min(1, haversine)))


def _origin(payload, city, places):
    origin_id = _text(payload, "origin_id", 12)
    address = _text(payload, "origin_address", 180)
    if not origin_id and not address:
        return None
    if address:
        match = re.fullmatch(
            r"(-?\d{1,3}(?:\.\d+)?)\s*[,;]\s*(-?\d{1,3}(?:\.\d+)?)",
            address,
        )
        if match:
            lat, lon = map(float, match.groups())
            place = dict(name="Старт по координатам", lat=lat, lon=lon)
        else:
            place = directions.geocode(city["id"], city["name"], address)
        if not directions.in_city_area(city["id"], directions.point(place)):
            raise ValueError("Отправная точка должна быть рядом с выбранным городом.")
    else:
        place = next((p for p in places if str(p["id"]) == origin_id), None)
        if place is None:
            raise ValueError("Выбери отправную точку в выбранном городе.")
    return {
        **place, "id": "origin", "category": "Начало маршрута", "kind": "origin",
        "visit_minutes": 0, "price_rub": None, "is_free": False,
        "description": "", "website": None,
    }


class CityTravel:
    def __init__(self, city_id, places, distances, transport="auto"):
        self.transport = transport
        self.places = {place["id"]: place for place in places}
        self.distances = distances
        self.details = {}
        self.detail_deadline = None
        cafes = CAFES.get(str(city_id), [])
        self.walking, self.driving = directions.for_city(places + cafes)

    def leg(self, left, right):
        pair = directions.point(left), directions.point(right)
        if pair[0] == pair[1]:
            return directions.Leg(0, walking=self.transport != "driving")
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
        if walk and (
            walk.minutes <= engine.WALK_LIMIT_MIN
            or drive is None
            or walk.minutes <= drive.minutes
        ):
            return walk
        if walk is None and walk_minutes <= engine.WALK_LIMIT_MIN:
            return directions.Leg(walk_minutes, walking=True)
        return drive or directions.Leg(round(10 + km * 3), walking=False)

    def detail(self, left, right, walking):
        key = directions.point(left), directions.point(right), walking
        if key not in self.details:
            if self.detail_deadline is None:
                self.detail_deadline = time.monotonic() + 8
            if time.monotonic() >= self.detail_deadline:
                return None
            self.details[key] = directions.street_route(left, right, walking)
        return self.details[key]

    def minutes(self, origin_id, destination_id):
        return self.leg(self.places[origin_id], self.places[destination_id]).minutes


def _food_stops(day, cafes, travel, minutes, meals, origin, max_leg):
    sequence = ([origin] if origin else []) + day
    if not meals or not sequence:
        return day

    duration = sum(p["visit_minutes"] for p in sequence)
    duration += sum(travel.leg(a, b).minutes for a, b in zip(sequence, sequence[1:]))
    meal_count = min(meals, max(0, (minutes - duration) // FOOD_MINUTES))
    used_cafes = set()

    for meal_number in range(1, meal_count + 1):
        reserved = (meal_count - meal_number + 1) * FOOD_MINUTES
        target = (duration + reserved) * meal_number / (meal_count + 1)
        extra_time = minutes - duration - reserved
        elapsed = 0
        best = None

        for index, anchor in enumerate(sequence):
            elapsed += anchor["visit_minutes"]
            following = sequence[index + 1] if index + 1 < len(sequence) else None
            direct = travel.leg(anchor, following).minutes if following else 0
            adjacent = anchor.get("kind") == "food" or (
                following and following.get("kind") == "food"
            )
            if not adjacent:
                for cafe in [*cafes, None]:
                    if cafe and cafe["name"] in used_cafes:
                        continue
                    there = travel.leg(anchor, cafe).minutes if cafe else 0
                    onward = travel.leg(cafe, following).minutes if cafe and following else direct
                    detour = there + onward - direct
                    leg_limit = 15 if max_leg is None else min(15, max_leg)
                    if there > leg_limit or detour > extra_time:
                        continue
                    if cafe and max_leg is not None and onward > max_leg:
                        continue
                    # Реальное кафе получает приоритет, если дорога укладывается в расписание.
                    score = (cafe is None, abs(elapsed + there - target) + max(0, detour))
                    if best is None or score < best[0]:
                        best = score, index, cafe, detour
            elapsed += direct

        if best is None:
            break
        _, index, cafe, detour = best
        if cafe:
            used_cafes.add(cafe["name"])
            stop = {**cafe, "description": cafe["address"]}
        else:
            anchor = sequence[index]
            stop = {
                "name": "Перерыв на еду", "category": "Приём пищи", "pause": True,
                "lat": anchor["lat"], "lon": anchor["lon"],
            }
        sequence.insert(index + 1, {**stop, "kind": "food", "visit_minutes": FOOD_MINUTES})
        duration += FOOD_MINUTES + detour
    return sequence[1:] if origin else sequence


def _web_url(value):
    return value if value and urlsplit(value).scheme in {"https", "http"} else ""


def _schedule(sequence, travel, city_id, start, reasons, number,
              limit=None, max_leg=None, origin=None):
    steps = []
    clock = start
    included = []
    for place in ([origin] if origin else []) + sequence:
        incoming = None
        if included:
            previous = included[-1]
            leg = travel.leg(previous, place)
            if leg.minutes:
                actual = travel.detail(previous, place, leg.walking)
                leg, instructions = actual or (leg, [])
                incoming = {
                    "minutes": leg.minutes, "meters": leg.meters,
                    "instructions": instructions, "source": leg.source,
                    "mode": "пешком" if leg.walking else "на машине",
                    "map": directions.map_transition(city_id, previous, place, leg.walking),
                }
            if max_leg is not None and previous is not origin and leg.minutes > max_leg:
                continue
        journey = incoming["minutes"] if incoming else 0
        end = clock + journey + place["visit_minutes"]
        if limit is not None and end > limit:
            continue
        steps.append({
            "id": place.get("id"), "name": place["name"],
            "description": place.get("description") or "",
            "category": place["category"], "kind": place.get("kind", "sight"),
            "price": place.get("price_rub") if place.get("price_verified") else None,
            "free": bool(place.get("is_free")),
            "start": _clock(clock + journey), "end": _clock(end),
            "minutes": place["visit_minutes"], "leg": incoming,
            "reason": reasons.get(str(place.get("id")), ""),
            "map": None if place.get("pause") else directions.map_place(city_id, place),
            "website": _web_url(place.get("website")),
        })
        clock = end
        included.append(place)

    stops = []
    for place in included:
        if not place.get("pause") and (
            not stops or directions.point(stops[-1]) != directions.point(place)
        ):
            stops.append(place)
    points = [directions.point(place) for place in stops]
    modes = {step["leg"]["mode"] for step in steps if step["leg"]}
    walking = "пешком" in modes
    day_map = (
        directions.map_route(city_id, stops, walking)
        if len(points) > 1 and len(modes) == 1 else None
    )
    return {
        "map": day_map, "number": number, "minutes": clock - start,
        "steps": steps, "end": _clock(clock),
        "map_route": {"city": city_id, "points": points, "walking": walking}
        if day_map else None,
    }


def _city_settings(payload, city):
    mode = payload.get("mode", "trip")
    if mode == "trip":
        duration = _text(payload, "duration", 40) or "1 день"
        pattern = (
            r"[0-9]+(?:[.,][0-9]+)?\s*"
            r"(?:день|дня|дней|дн\.?|сутки|суток|недел[яьиь]|недель|нед\.?|час(?:а|ов)?|ч\.?)"
        )
        if not re.fullmatch(pattern, duration, re.I):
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
        "airport_in": inbound["name"], "airport_out": outbound["name"],
        "arrival": _clock(arrival), "departure": _clock(arrival + total),
        "arrival_buffer": ARRIVAL_MINUTES, "to_city": to_city,
        "to_airport": to_airport, "reserve": before_flight,
        "city_start": _clock(city_start),
        "leave_city": _clock(city_end) if city_end >= city_start else None,
        "arrive_airport": _clock(arrival + total - before_flight)
        if city_end >= city_start else None,
        "free_minutes": max(0, city_end - city_start), "total": total,
    }
    return mode, 1, city_start, max(0, city_end - city_start), info


def _windows(payload, count, start, minutes):
    arrival = 0
    departure = count * 1440
    if payload.get("arrival"):
        arrival = _time(payload, "arrival", "") + _number(
            payload, "arrival_buffer", "После прибытия", 0, 720, 0,
        )
    if payload.get("departure"):
        departure = (
            (count - 1) * 1440 + _time(payload, "departure", "")
            - _number(payload, "departure_buffer", "До отъезда", 0, 720, 0)
        )
    overrides = payload.get("day_windows", [])
    if not isinstance(overrides, list) or len(overrides) > count:
        raise ValueError("Проверь расписание по дням.")
    windows = []
    for day in range(count):
        midnight = day * 1440
        custom = overrides[day] if day < len(overrides) else {}
        if not isinstance(custom, dict):
            raise ValueError("Проверь расписание по дням.")
        custom_start = _time(custom, "start", _clock(start))
        begin = max(custom_start, arrival - midnight)
        end = min(1440, begin + minutes, departure - midnight)
        if custom.get("end"):
            custom_end = _time(custom, "end", "")
            if custom_end <= custom_start:
                raise ValueError(f"День {day + 1}: окончание должно быть позже начала.")
            end = min(custom_end, departure - midnight)
        windows.append((min(begin, 1440), max(0, end - begin)))
    return windows


def _catalog_day(places, minutes, tags, budget, people, max_leg, travel, origin, max_stops):
    days, _ = engine.build_days(
        places, None, 1, minutes, set(), tags=frozenset(tags), money=budget,
        people=people, max_leg=max_leg, strict_budget=True, travel_minutes=travel.minutes,
        origin=origin, max_stops=max_stops,
    )
    return days[0] if days else []


def _append_day(result, places, travel, city_id, start, minutes, reasons, number,
                max_leg=None, origin=None, meals=1, enforce_window=True):
    if not places:
        return None
    cafes = CAFES.get(str(city_id), [])
    sequence = _food_stops(places, cafes, travel, minutes, meals, origin, max_leg)
    day = _schedule(sequence, travel, city_id, start, reasons, number,
                    start + minutes if enforce_window else None, max_leg, origin)
    if not any(step["kind"] == "sight" for step in day["steps"]):
        return None
    day["meals"] = sum(step["kind"] == "food" for step in day["steps"])
    day["requested_meals"] = meals
    if enforce_window:
        day["window"] = [_clock(start), _clock(start + minutes)]
    result["days"].append(day)
    return day


def _totals(result):
    result["tickets_per_person"] = sum(
        step["price"] or 0 for day in result["days"] for step in day["steps"]
    )
    result["tickets_total"] = result["tickets_per_person"] * result["people"]
    result["minutes"] = sum(day["minutes"] for day in result["days"])
    result["unknown_ticket_prices"] = sum(
        step["kind"] == "sight" and step["price"] is None and not step["free"]
        for day in result["days"] for step in day["steps"]
    )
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

    first_day = _trip_date(payload)
    transport = payload.get("transport", "auto")
    if transport not in ("walking", "driving", "auto"):
        raise ValueError("Выбери способ передвижения.")
    meals = _number(payload, "meals", "Приёмов пищи в день", 0, 3, 1)
    origin = _origin(payload, city, places)
    if budget is not None:
        original_count = len(places)
        places = [place for place in places if engine.ticket_price(place) is not None]
        if len(places) < original_count:
            result["price_message"] = (
                "При заданном бюджете подбираем бесплатные места "
                "и места с проверенной ценой билета."
            )

    travel = CityTravel(city["id"], places + ([origin] if origin else []), distances, transport)
    suggestion = None
    reasons = {}
    if recommender:
        transfers = [[travel.minutes(a["id"], b["id"]) for b in places] for a in places]
        first_legs = [travel.leg(origin, p).minutes for p in places] if origin else None
        suggestion = recommender(
            city["name"], [[_clock(t), _clock(t + n), n] for t, n in windows],
            sorted(tags), prefs, places, transfers, budget, people, max_leg,
            first_legs, meals * FOOD_MINUTES,
        )
        if suggestion:
            _, reasons = suggestion

    by_id = {str(p["id"]): p for p in places}
    spent = 0
    remaining = list(places)
    ai_days = 0
    for number, (start, minutes) in enumerate(windows, 1):
        if not minutes:
            continue
        day = []
        usable_minutes = minutes - meals * FOOD_MINUTES
        if suggestion:
            used = cost = 0
            previous = origin
            available_ids = {p["id"] for p in remaining}
            for key in suggestion[0][number - 1]:
                place = by_id[key]
                if place["id"] not in available_ids:
                    continue
                leg = travel.leg(previous, place).minutes if previous else 0
                visit = leg + place["visit_minutes"]
                price = people * (engine.ticket_price(place) or 0)
                if (
                    (previous is origin or leg <= max_leg)
                    and used + visit <= usable_minutes
                    and (budget is None or spent + cost + price <= budget)
                ):
                    day.append(place)
                    previous = place
                    used += visit
                    cost += price
        planned_by_ai = bool(day)

        if not day:
            later_days = sum(length > 0 for _, length in windows[number:])
            max_stops = max(1, len(remaining) - later_days)
            for breaks in range(meals, -1, -1):
                available = minutes - breaks * FOOD_MINUTES
                day = _catalog_day(
                    remaining, available, tags,
                    None if budget is None else budget - spent,
                    people, max_leg, travel, origin, max_stops,
                )
                if day:
                    break

        scheduled = _append_day(
            result, day, travel, city["id"], start, minutes,
            reasons if planned_by_ai else {}, number,
            max_leg=max_leg, origin=origin, meals=meals,
        )
        if scheduled:
            scheduled["date"] = (first_day + timedelta(days=number - 1)).isoformat()
            ai_days += planned_by_ai
            stops = scheduled["steps"]
            used_ids = {step["id"] for step in stops}
            remaining = [p for p in remaining if p["id"] not in used_ids]
            spent += people * sum(step["price"] or 0 for step in stops)

    if ai_days:
        result["source"] = "ai" if ai_days == len(result["days"]) else "mixed"
    elif suggestion:
        result["ai_message"] = "Вариант ИИ не уложился в ограничения. Использован подбор по каталогу."
    if not result["days"]:
        result["message"] = "Для доступного времени и бюджета подходящих остановок не нашлось."
    elif len(result["days"]) < count:
        result["message"] = (
            "В расписании показаны дни, на которые удалось подобрать "
            "остановки с учётом времени и бюджета."
        )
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
        minutes = max(
            DAY_MINUTES,
            engine.route_totals([day], None, travel_minutes=travel.minutes)[0],
        )
        _append_day(result, day, travel, route["city_id"], 600, minutes, {}, number,
                    enforce_window=False)
    return _totals(result)
