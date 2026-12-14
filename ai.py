import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from settings import CONFIG

LOGGER = logging.getLogger(__name__)
RESPONSE_LIMIT = 128 * 1024


class ModelUnavailable(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def is_configured():
    return bool(CONFIG.get("YANDEX_API_KEY") and CONFIG.get("YANDEX_FOLDER_ID"))


def recommend(city, windows, interests, note, places, transfers, budget, people, max_leg):
    folder_id = CONFIG["YANDEX_FOLDER_ID"]
    model = CONFIG.get("YANDEX_MODEL") or "yandexgpt-5.1"
    brief = {
        "город": city, "интервалы прогулок по дням": windows,
        "бюджет на всю группу": budget, "человек": people,
        "максимум минут на переход": max_leg, "интересы": interests, "пожелания": note,
        "места": [{"id": str(p["id"]), "название": p["name"], "категория": p["category"],
                   "описание": p["description"], "минут на посещение": p["visit_minutes"],
                   "рублей за билет": p["price_rub"]} for p in places],
        "минут в пути (строки и столбцы в порядке списка мест)": transfers,
    }
    payload = {
        "model": f"gpt://{folder_id}/{model}",
        "temperature": 0.2,
        "max_completion_tokens": 1600,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": (
                "Составь последовательность посещения мест по дням, без повторов. "
                "Учти пожелания, интервалы дней, цены, время на осмотр и между местами. "
                "Ответь JSON: days — массив массивов строковых id в порядке посещения, "
                "по одному массиву на каждый день, включая пустые дни. "
                "reasons — объект id -> короткая причина выбора. Используй только id каталога."
            )},
            {"role": "user", "content": json.dumps(brief, ensure_ascii=False)},
        ],
    }
    outgoing = Request(
        "https://ai.api.cloud.yandex.net/v1/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Api-Key " + CONFIG["YANDEX_API_KEY"],
            "OpenAI-Project": folder_id,
        },
        method="POST",
    )
    try:
        with build_opener(NoRedirect()).open(outgoing, timeout=13) as response:
            raw = response.read(RESPONSE_LIMIT + 1)
        if len(raw) > RESPONSE_LIMIT:
            raise ValueError("Large model response")
        message = json.loads(raw)["choices"][0]["message"]["content"]
        suggestion = json.loads(message)
        days = suggestion["days"]
        reasons = suggestion.get("reasons", {})
        valid = {str(p["id"]) for p in places}
        if (not isinstance(days, list) or len(days) != len(windows)
                or not all(isinstance(day, list) for day in days)
                or not isinstance(reasons, dict)):
            raise ValueError("Invalid itinerary")
        flat = [entry for day in days for entry in day]
        if not flat or any(not isinstance(i, str) or i not in valid for i in flat) or len(flat) != len(set(flat)):
            raise ValueError("Invalid stops")
        return days, {i: reasons[i].strip()[:230] for i in flat if isinstance(reasons.get(i), str)}
    except (HTTPError, URLError, TimeoutError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        LOGGER.warning("Yandex AI request failed: %s %s", type(exc).__name__, getattr(exc, "code", ""))
        raise ModelUnavailable from None
