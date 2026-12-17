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

    return Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers=headers,
        method="POST"
    )


def recommend(
    city, windows, interests, note, places, transfers,
    budget, people, max_leg, first_legs, meal_minutes,
    forecasts
):
    selected = provider()

    brief = {
        "город": city,
        "количество дней": len(windows),
        "интервалы прогулок по дням": windows,
        "бюджет на всю группу": budget,
        "человек": people,
        "прогноз в часы прогулки (по дням)": forecasts,
        "зарезервировано минут на еду в день": meal_minutes,
        "минут от общей отправной точки до каждого места": first_legs,
        "максимум минут на переход": max_leg,
        "интересы": interests,
        "пожелания": note,
        "места": [
            {
                "id": str(p["id"]),
                "название": p["name"],
                "категория": p["category"],
                "описание": p["description"],
                "минут на посещение": p["visit_minutes"],
                "на улице": bool(p["is_outdoor"]),
                "рублей за билет": (
                    p["price_rub"] if p["price_verified"] else None
                )
            }
            for p in places
        ],
        "минут в пути (строки и столбцы в порядке списка мест)": transfers,
    }

    payload = {
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "Составь последовательность посещения мест по дням, без повторов. "
                    "Учти пожелания, интервалы дней, цены, время на осмотр, "
                    "еду и дорогу от старта и между местами. "
                    "Когда для дня указана indoor_reason, предлагай только "
                    "места в помещении и короткие переходы. "
                    "Погоду и цены бери из переданных данных. "
                    "Не выдумывай их и не обещай наличие билетов. "
                    "При коротком дне оставь только те места, которые точно помещаются. "
                    "Верни только корректный JSON без Markdown и дополнительного текста. "
                    "JSON должен содержать два ключа: days и reasons. "
                    "days — массив массивов строковых id в порядке посещения. "
                    f"Количество вложенных массивов должно быть равно {len(windows)}. "
                    "Даже для одного дня используй вложенный массив. "
                    "Пример структуры для одного дня: "
                    '{"days":[["id1","id2"]],"reasons":{"id1":"Причина выбора"}}. '
                    "Пример структуры для двух дней: "
                    '{"days":[["id1","id2"],["id3"]],"reasons":{}}. '
                    "Это только примеры структуры, не используй их условные id. "
                    "Используй исключительно реальные id из переданного каталога. "
                    "Если в какой-то день нет мест, верни для него пустой массив. "
                    "reasons — объект, где ключом является id места, "
                    "а значением короткая причина выбора."
                )
            },
            {
                "role": "user",
                "content": json.dumps(brief, ensure_ascii=False)
            },
        ],
    }

    try:
        outgoing = _request(payload, selected)

        with build_opener(
            NoRedirect(),
            HTTPSHandler(context=HTTPS_CONTEXT)
        ).open(outgoing, timeout=30) as response:
            raw = response.read(RESPONSE_LIMIT + 1)

        if len(raw) > RESPONSE_LIMIT:
            raise ValueError("Large model response")

        result = json.loads(raw)
        message = result["choices"][0]["message"]["content"]

        if not message:
            raise ValueError("Empty AI response")

        if isinstance(message, str):
            message = message.strip()

            if message.startswith("```"):
                message = re.sub(
                    r"^```(?:json)?\s*",
                    "",
                    message,
                    flags=re.IGNORECASE
                )
                message = re.sub(r"\s*```$", "", message)

            suggestion = json.loads(message)

        elif isinstance(message, dict):
            suggestion = message

        else:
            raise ValueError("Unsupported AI response format")

        if not isinstance(suggestion, dict):
            raise ValueError("Invalid AI response")

        days = suggestion.get("days")
        reasons = suggestion.get("reasons", {})

        if not isinstance(reasons, dict):
            reasons = {}

        if isinstance(days, list) and len(windows) == 1:
            if days and all(
                isinstance(i, (str, int, dict))
                for i in days
            ):
                days = [days]

        if not isinstance(days, list):
            raise ValueError("Invalid days format")

        if len(days) != len(windows):
            raise ValueError(
                f"Invalid number of days: expected {len(windows)}, "
                f"received {len(days)}"
            )

        valid = {str(p["id"]) for p in places}
        used = set()
        normalized = []

        for day in days:
            if not isinstance(day, list):
                raise ValueError("Invalid day format")

            stops = []

            for entry in day:
                if isinstance(entry, dict):
                    entry = entry.get("id")

                if isinstance(entry, bool):
                    continue

                if not isinstance(entry, (str, int)):
                    continue

                entry = str(entry).strip()

                if entry in valid and entry not in used:
                    stops.append(entry)
                    used.add(entry)

            normalized.append(stops)

        if not used:
            raise ValueError("No valid stops")

        clean_reasons = {
            i: reasons[i].strip()[:230]
            for i in used
            if isinstance(reasons.get(i), str)
        }

        LOGGER.info(
            "AI itinerary accepted via %s: %s days, %s stops",
            selected,
            len(normalized),
            len(used)
        )

        return normalized, clean_reasons

    except (
        HTTPError,
        URLError,
        TimeoutError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError
    ) as exc:

        if getattr(exc, "code", None) == 429:
            raise ModelLimitReached from None

        LOGGER.exception("AI request failed via %s", selected)
        raise ModelUnavailable from None
