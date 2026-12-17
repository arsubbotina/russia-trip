#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Построитель маршрута по базе travel_routes.db

Работает двумя способами:
  1) из командной строки (для проверки);
  2) как модуль для сайта:  from build_route import plan, save_route, save_trip_request,
                                                  find_city, parse_duration, parse_preferences

Как это связано с анкетой на сайте:
  «Куда планируете поехать?»          -> find_city(conn, "хочу в Питер")  (None, если города нет)
  «На сколько часов / дней / недель?» -> parse_duration("5 дней")  -> (дни, часов в день)
  «Ваш бюджет (в рублях)»             -> budget  (на билеты всей группы)
  «Сколько человек поедет?»           -> people
  «Ваши предпочтения»                 -> parse_preferences(conn, "музеи, без долгих переходов")

Примеры из командной строки:
  python3 build_route.py Москва
  python3 build_route.py Москва --duration "2 дня" --people 2 --budget 6000
  python3 build_route.py Петербург --prefs "музеи, без долгих переходов"
  python3 build_route.py Казань --rain
  python3 build_route.py Москва --must "Кремль" --skip "ВДНХ" --save "Москва на 2 дня"
"""
import argparse
import os
import re
import sqlite3
import sys

MAX_LEG_MIN = 40       # переход между соседними пунктами дня не длиннее (мин)
WALK_LIMIT_MIN = 25    # дольше этого считаем, что человек едет, а не идёт
RANK_WEIGHT = 1.5      # сколько минут дороги «стоит» одна позиция в списке важности
TAG_BONUS = 60         # бонус за каждое совпадение с предпочтениями
SHORT_LEG_MIN = 15     # «без долгих переходов»


# ---------- разбор текста из анкеты ----------

def parse_duration(text, default_hours=8.0):
    """'5 дней' -> (5, 8.0); '2 недели' -> (14, 8.0); '4 часа' -> (1, 4.0); '' -> (1, 8.0)."""
    t = (text or "").lower().replace(",", ".")
    m = re.search(r"(\d+(?:\.\d+)?)?\s*(недел|нед\b|дн|ден|сут|час|ч\b)", t)
    if not m:
        return 1, default_hours
    num = float(m.group(1)) if m.group(1) else 1.0
    unit = m.group(2)
    if unit.startswith("нед"):
        return max(1, round(num * 7)), default_hours
    if unit.startswith(("дн", "ден", "сут")):
        return max(1, round(num)), default_hours
    return 1, max(1.0, num)


def parse_preferences(conn, text):
    """Из свободного текста берёт теги (по ключевым словам) и просьбу «без долгих переходов».
    Возвращает (set имён тегов, max_leg в минутах)."""
    t = (text or "").lower()
    tags = set()
    for name, keywords in conn.execute("SELECT name, keywords FROM tags"):
        if any(k and k in t for k in keywords.split(",")):
            tags.add(name)
    max_leg = MAX_LEG_MIN
    if ("долг" in t and "переход" in t) or "не люблю ходить" in t or "мало ходить" in t:
        max_leg = SHORT_LEG_MIN
    return tags, max_leg


# ---------- загрузка данных ----------

def fmt(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_time(text):
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def _norm(text):
    text = (text or "").lower().replace("ё", "е")
    return re.sub(r"[\s\-–—.,]+", " ", text).strip()


def find_city(conn, text):
    """Находит город по тому, что человек вписал в анкету: «Москва», «в Питер», «СПб», «Казани».
    Названия и прозвища берутся из cities.name и cities.aliases; окончания не мешают.
    Если в тексте несколько городов, берётся тот, что назван раньше. Нет совпадения -> None."""
    t = _norm(text)
    if not t:
        return None
    best = None
    for row in conn.execute("SELECT id, name, aliases FROM cities"):
        for alias in [row["name"]] + (row["aliases"] or "").split(","):
            alias = _norm(alias)
            if not alias:
                continue
            stem = alias if len(alias) <= 4 else alias[:-1]   # «москв» найдёт и «Москву», и «Москве»
            pos = t.find(stem)
            if pos != -1 and (best is None or pos < best[0]):
                best = (pos, row)
    return best[1] if best else None


def save_trip_request(conn, where_text, city_id=None, user_id=None, duration_text=None,
                      days=None, hours_per_day=None, budget_rub=None, people=1,
                      preferences_text=None, route_id=None):
    """Записывает ответы анкеты в trip_requests. Город может быть None (если его нет в базе):
    такие заявки полезно считать, чтобы знать, какие города добавлять."""
    rid = conn.execute(
        """INSERT INTO trip_requests (user_id, city_id, where_text, duration_text, days,
                                      hours_per_day, budget_rub, people, preferences_text, route_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, city_id, where_text, duration_text, days, hours_per_day,
         budget_rub, people, preferences_text, route_id),
    ).lastrowid
    conn.commit()
    return rid


def load_places(conn, city_id, free_only=False, indoor_only=False):
    rows = conn.execute(
        """SELECT p.*, c.name AS category
           FROM places p JOIN categories c ON c.id = p.category_id
           WHERE p.city_id = ? ORDER BY p.id""",
        (city_id,),
    ).fetchall()
    tag_map = {}
    for r in conn.execute(
        "SELECT pt.place_id, t.name FROM place_tags pt JOIN tags t ON t.id = pt.tag_id"
    ):
        tag_map.setdefault(r["place_id"], set()).add(r["name"])
    places = []
    for rank, r in enumerate(rows):
        p = dict(r)
        p["rank"] = rank  # важность считаем по полному списку города
        p["tags"] = tag_map.get(p["id"], set())
        places.append(p)
    if free_only:
        places = [p for p in places if p["is_free"]]
    if indoor_only:
        places = [p for p in places if not p["is_outdoor"]]
    return places


def load_distances(conn, city_id):
    dist = {}
    for r in conn.execute(
        """SELECT d.place_a, d.place_b, d.distance_km, d.walk_min
           FROM place_distances d JOIN places p ON p.id = d.place_a
           WHERE p.city_id = ?""",
        (city_id,),
    ):
        dist[(r["place_a"], r["place_b"])] = (r["distance_km"], r["walk_min"])
    return dist


# ---------- построение ----------

def leg(dist, a, b):
    """Время перехода в минутах и признак «пешком»."""
    km, walk = dist[(a, b)]
    if walk <= WALK_LIMIT_MIN:
        return walk, True
    return round(10 + km * 3), False  # транспорт: ожидание + ~20 км/ч


def leg_duration(dist, first, second, travel_minutes=None):
    if travel_minutes is not None:
        return travel_minutes(first, second)
    return leg(dist, first, second)[0]


def path_cost(order, dist, travel_minutes=None):
    return sum(leg_duration(dist, a["id"], b["id"], travel_minutes)
               for a, b in zip(order, order[1:]))


def optimize(order, dist, max_leg=None, travel_minutes=None, origin=None):
    """2-opt: разворачиваем куски маршрута, пока дорога сокращается."""
    best = list(order)
    prefix = [origin] if origin else []
    improved = True
    while improved:
        improved = False
        for i in range(len(best) - 1):
            for j in range(i + 1, len(best)):
                cand = best[:i] + best[i:j + 1][::-1] + best[j + 1:]
                candidate_path = prefix + cand
                if max_leg is not None and any(
                    leg_duration(dist, left["id"], right["id"], travel_minutes) > max_leg
                    for left, right in zip(cand, cand[1:])
                ):
                    continue
                if path_cost(candidate_path, dist, travel_minutes) < path_cost(prefix + best, dist, travel_minutes):
                    best, improved = cand, True
    return best


def ticket_price(place):
    if place["is_free"]:
        return 0
    return place["price_rub"] if place["price_verified"] else None


def build_days(places, dist, days, budget_min, musts, tags=frozenset(),
               money=None, people=1, max_leg=MAX_LEG_MIN, strict_budget=False,
               travel_minutes=None, origin=None, max_stops=None):
    remaining = sorted(places, key=lambda p: p["rank"])
    spent = 0

    def cost(p):
        return (ticket_price(p) or 0) * people

    def affordable(p):
        return money is None or (ticket_price(p) is not None and spent + cost(p) <= money)

    def base_score(p):
        return (RANK_WEIGHT * p["rank"]
                - TAG_BONUS * len(p["tags"] & tags)
                - (1000 if p["id"] in musts else 0))

    def approach(place):
        return leg_duration(dist, origin["id"], place["id"], travel_minutes) if origin else 0

    result = []
    for _ in range(days):
        candidates = [p for p in remaining if affordable(p)]
        if not candidates:
            break
        fits = [p for p in candidates
                if p["visit_minutes"] + approach(p) <= budget_min]
        if strict_budget and not fits:
            break
        fits = fits or candidates
        seed = min(fits, key=lambda p: base_score(p) + approach(p))
        remaining.remove(seed)
        spent += cost(seed)
        day = [seed]
        used = seed["visit_minutes"] + approach(seed)
        while max_stops is None or len(day) < max_stops:
            cur = day[-1]
            best = None
            for p in remaining:
                minutes = leg_duration(dist, cur["id"], p["id"], travel_minutes)
                if minutes > max_leg or used + minutes + p["visit_minutes"] > budget_min or not affordable(p):
                    continue
                key = minutes + base_score(p)
                if best is None or key < best[0]:
                    best = (key, p, minutes)
            if best is None:
                break
            _key, p, minutes = best
            remaining.remove(p)
            spent += cost(p)
            day.append(p)
            used += minutes + p["visit_minutes"]
        result.append(optimize(day, dist, max_leg if strict_budget else None, travel_minutes, origin))
    return result, remaining


def match_names(places, patterns):
    ids = set()
    for pat in patterns or []:
        found = [p["id"] for p in places if pat.lower() in p["name"].lower()]
        if not found:
            print(f"Предупреждение: не нашёл место по запросу «{pat}»", file=sys.stderr)
        ids.update(found)
    return ids


def plan(conn, city_id, days=1, hours=8.0, free_only=False, indoor_only=False,
         must=(), skip=(), tags=(), budget=None, people=1, max_leg=MAX_LEG_MIN):
    """Главная функция для сайта. Возвращает (дни, не вошедшие места, расстояния)."""
    places = load_places(conn, city_id, free_only, indoor_only)
    skip_ids = match_names(places, skip)
    musts = match_names(places, must)
    places = [p for p in places if p["id"] not in skip_ids]
    dist = load_distances(conn, city_id)
    day_list, left = build_days(places, dist, days, round(hours * 60), musts,
                                frozenset(tags), budget, people, max_leg)
    return day_list, left, dist


def route_totals(day_list, dist, people=1, travel_minutes=None):
    """Сколько минут занимает маршрут и сколько стоят билеты (на человека и на группу)."""
    minutes = 0
    cost_pp = 0
    for day in day_list:
        minutes += sum(p["visit_minutes"] for p in day) + path_cost(day, dist, travel_minutes)
        cost_pp += sum(ticket_price(p) or 0 for p in day)
    return minutes, cost_pp, cost_pp * people


def save_route(conn, city_id, title, day_list, dist, user_id=None, is_popular=0,
               description=None, people=1):
    minutes, cost_pp, _ = route_totals(day_list, dist, people)
    rid = conn.execute(
        """INSERT INTO routes (city_id, title, user_id, is_popular, description,
                               days, total_minutes, cost_per_person_rub)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (city_id, title, user_id, is_popular, description, len(day_list), minutes, cost_pp),
    ).lastrowid
    for d, day in enumerate(day_list, 1):
        for pos, p in enumerate(day, 1):
            conn.execute(
                "INSERT INTO route_items (route_id, place_id, day_number, position) VALUES (?, ?, ?, ?)",
                (rid, p["id"], d, pos),
            )
    conn.commit()
    return rid


# ---------- вывод в консоль ----------

def print_day(number, day, dist, start):
    clock = start
    lines = []
    travel_total = 0
    for i, p in enumerate(day):
        if i:
            minutes, walk = leg(dist, day[i - 1]["id"], p["id"])
            travel_total += minutes
            how = "пешком" if walk else "на транспорте (оценка)"
            lines.append(f"      ↓ {minutes} мин {how}")
            clock += minutes
        arrive, leave = clock, clock + p["visit_minutes"]
        clock = leave
        price = "бесплатно" if p["is_free"] else (f"~{ticket_price(p)} ₽" if ticket_price(p) else "цена на сайте места")
        metro = f" · м. {p['metro']} ({p['metro_walk_min']} мин пешком)" if p["metro"] else ""
        lines.append(f"  {fmt(arrive)}–{fmt(leave)}  {p['name']} · {p['visit_minutes']} мин · {price}{metro}")
        if p["transport_note"]:
            lines.append(f"               ({p['transport_note']})")
    print(f"\nДень {number}: {fmt(start)}–{fmt(clock)}, дорога между местами: {travel_total} мин")
    print("\n".join(lines))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Построитель маршрута по городу")
    ap.add_argument("city", help="Москва, Санкт-Петербург (или Петербург), Казань")
    ap.add_argument("--days", type=int, default=1, help="число дней (по умолчанию 1)")
    ap.add_argument("--hours", type=float, default=8, help="часов в день на маршрут (по умолчанию 8)")
    ap.add_argument("--duration", help="как в анкете: «5 дней», «2 недели», «4 часа» (заменяет --days и --hours)")
    ap.add_argument("--start", default="10:00", help="время начала дня, например 10:00")
    ap.add_argument("--budget", type=int, help="бюджет на билеты для всей группы, ₽")
    ap.add_argument("--people", type=int, default=1, help="сколько человек (по умолчанию 1)")
    ap.add_argument("--prefs", help="предпочтения текстом, как в анкете: «музеи, без долгих переходов»")
    ap.add_argument("--tags", help="теги через запятую, например: музеи,архитектура")
    ap.add_argument("--free-only", action="store_true", help="только бесплатные места")
    ap.add_argument("--rain", action="store_true", help="плохая погода: только места в помещении")
    ap.add_argument("--must", action="append", help="обязательно включить (часть названия)")
    ap.add_argument("--skip", action="append", help="исключить (часть названия)")
    ap.add_argument("--save", metavar="НАЗВАНИЕ", help="сохранить маршрут в базу")
    ap.add_argument("--db", default=os.path.join(here, "travel_routes.db"), help="путь к базе")
    args = ap.parse_args()

    conn = sqlite3.connect(args.db)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    city = find_city(conn, args.city) or find_city(conn, "санкт-" + args.city)
    if not city:
        names = ", ".join(r["name"] for r in conn.execute("SELECT name FROM cities"))
        sys.exit(f"Город «{args.city}» не найден. Есть: {names}")

    days, hours = (parse_duration(args.duration) if args.duration else (args.days, args.hours))
    tags, max_leg = parse_preferences(conn, args.prefs)
    if args.tags:
        tags |= {t.strip() for t in args.tags.split(",") if t.strip()}

    day_list, left, dist = plan(conn, city["id"], days, hours, args.free_only, args.rain,
                                args.must, args.skip, tags, args.budget, args.people, max_leg)
    if not day_list:
        sys.exit("С такими условиями не нашлось ни одного места (проверь бюджет и фильтры).")

    print(f"Маршрут: {city['name']}, дней: {len(day_list)}")
    if tags:
        print("Учтены предпочтения: " + ", ".join(sorted(tags)))
    for i, day in enumerate(day_list, 1):
        print_day(i, day, dist, parse_time(args.start))

    _min, cost_pp, cost_all = route_totals(day_list, dist, args.people)
    print(f"\nБилеты (цены примерные): ~{cost_pp} ₽ на человека, ~{cost_all} ₽ на {args.people} чел.")
    if args.budget and cost_all > args.budget:
        print("Предупреждение: билеты вышли дороже бюджета.")
    if len(day_list) < days:
        print(f"Мест хватило только на {len(day_list)} дн. из {days}.")
    if left:
        print("Не вошло в маршрут: " + ", ".join(p["name"] for p in left))

    if args.save:
        rid = save_route(conn, city["id"], args.save, day_list, dist, people=args.people)
        print(f"Маршрут сохранён в базу (routes.id = {rid}).")


if __name__ == "__main__":
    main()
