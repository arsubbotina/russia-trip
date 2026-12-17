import json
import logging
import re
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

from settings import CONFIG, HTTPS_CONTEXT

LOGGER = logging.getLogger(__name__)
RESPONSE_LIMIT = 128 * 1024


class ModelUnavailable(Exception):
    pass


class ModelLimitReached(ModelUnavailable):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def provider():
    selected = CONFIG.get("AI_PROVIDER")
    if selected == "yandex":
        if CONFIG.get("YANDEX_API_KEY") and CONFIG.get("YANDEX_FOLDER_ID"):
            return "yandex"
        return None
    account_id = CONFIG.get("CLOUDFLARE_ACCOUNT_ID", "")
    token = CONFIG.get("CLOUDFLARE_API_TOKEN", "")
    if selected == "cloudflare" or (not selected and (account_id or token)):
        if token and re.fullmatch(r"[a-fA-F0-9]{32}", account_id):
            return "cloudflare"
        return None
    if selected in (None, "", "openrouter") and CONFIG.get("OPENROUTER_API_KEY"):
        return "openrouter"
    return None


def is_configured():
    return provider() is not None


def _request(payload, selected):
    headers = {"Content-Type": "application/json"}
    if selected == "cloudflare":
        account_id = CONFIG["CLOUDFLARE_ACCOUNT_ID"]
        url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"
        headers["Authorization"] = "Bearer " + CONFIG["CLOUDFLARE_API_TOKEN"]
        payload["model"] = "@cf/zai-org/glm-4.7-flash"
        payload["max_completion_tokens"] = 1600
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    elif selected == "openrouter":
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers["Authorization"] = "Bearer " + CONFIG["OPENROUTER_API_KEY"]
        payload["model"] = "openrouter/free"
        payload["max_tokens"] = 1600
        payload["provider"] = {
            "require_parameters": True,
            "max_price": {"prompt": 0, "completion": 0},
        }
    elif selected == "yandex":
        folder_id = CONFIG["YANDEX_FOLDER_ID"]
        model = CONFIG.get("YANDEX_MODEL") or "yandexgpt-5.1"
        url = "https://ai.api.cloud.yandex.net/v1/chat/completions"
        headers["Authorization"] = "Api-Key " + CONFIG["YANDEX_API_KEY"]
        headers["OpenAI-Project"] = folder_id
        payload["model"] = f"gpt://{folder_id}/{model}"
        payload["max_completion_tokens"] = 1600
    else:
        raise ModelUnavailable
    return Request(url, data=json.dumps(payload, ensure_ascii=False).encode(), headers=headers, method="POST")


def recommend(city, windows, interests, note, places, transfers, budget, people, max_leg, first_legs, meal_minutes, forecasts):
    selected = provider()
    brief = {
        "город": city, "интервалы прогулок по дням": windows,
        "бюджет на всю группу": budget, "человек": people,
        "прогноз в часы прогулки (по дням)": forecasts,
        "зарезервировано минут на еду в день": meal_minutes,
        "минут от общей отправной точки до каждого места": first_legs,
        "максимум минут на переход": max_leg, "интересы": interests, "пожелания": note,
        "места": [{"id": str(p["id"]), "название": p["name"], "категория": p["category"],
                   "описание": p["description"], "минут на посещение": p["visit_minutes"],
                   "на улице": bool(p["is_outdoor"]),
                   "рублей за билет": p["price_rub"] if p["price_verified"] else None} for p in places],
        "минут в пути (строки и столбцы в порядке списка мест)": transfers,
    }
    payload = {
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": (
                "Составь последовательность посещения мест по дням, без повторов. "
                "Учти пожелания, интервалы дней, цены, время на осмотр, еду и дорогу от старта и между местами. "
                "Когда для дня указана indoor_reason, предлагай только места в помещении и короткие переходы. "
                "Погоду и цены бери из переданных данных. Не выдумывай их и не обещай наличие билетов. "
                "При коротком дне оставь только те места, которые точно помещаются. "
                "Ответь JSON: days — массив массивов строковых id в порядке посещения, "
                "по одному массиву на каждый день, включая пустые дни. "
                "reasons — объект id -> короткая причина выбора. Используй только id каталога."
            )},
            {"role": "user", "content": json.dumps(brief, ensure_ascii=False)},
        ],
    }
    outgoing = _request(payload, selected)
    try:
        with build_opener(NoRedirect(), HTTPSHandler(context=HTTPS_CONTEXT)).open(outgoing, timeout=30) as response:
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
        if getattr(exc, "code", None) == 429:
            raise ModelLimitReached from None
        LOGGER.exception("AI request failed via %s", selected)
        raise ModelUnavailable from None
