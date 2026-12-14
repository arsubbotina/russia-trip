import errno
import json
import logging
import mimetypes
import os
import re
import subprocess
import sys
from socketserver import ThreadingMixIn
from urllib.error import URLError
from urllib.request import urlopen
from wsgiref.simple_server import WSGIServer, make_server

import ai
import limits
import planner
from settings import ROOT

LOGGER = logging.getLogger(__name__)
STATIC = ROOT / "static"
PLANNER_VERSION = 3


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def json_payload(environ):
    if environ.get("HTTP_SEC_FETCH_SITE") == "cross-site":
        raise RequestError("403 Forbidden", "Этот запрос должен быть отправлен с сайта Russia Trip.")
    mime = environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower()
    if mime != "application/json":
        raise RequestError("415 Unsupported Media Type", "Ожидается запрос в формате JSON.")
    try:
        size = int(environ.get("CONTENT_LENGTH", ""))
        if not 0 < size <= 8192:
            raise ValueError
        data = json.loads(environ["wsgi.input"].read(size))
        if not isinstance(data, dict):
            raise ValueError
        return data
    except (ValueError, UnicodeError):
        raise RequestError("400 Bad Request", "Проверь данные формы.") from None


def _plan(data):
    wants_ai = data.get("use_ai") is True
    explanation = None

    def recommend(*args):
        nonlocal explanation
        if not ai.is_configured():
            explanation = "Построили маршрут по каталогу. ИИ пока не настроен."
            return None
        if not limits.reserve_ai_request():
            explanation = "Построили маршрут по каталогу. Лимит запросов к ИИ временно исчерпан."
            return None
        try:
            return ai.recommend(*args)
        except ai.ModelUnavailable:
            explanation = "Построили маршрут по каталогу. Сервис ИИ не ответил."
            return None

    result = planner.make_plan(data, recommend if wants_ai else None)
    if explanation:
        result["ai_message"] = explanation
    return result


def dispatch(environ):
    method = environ["REQUEST_METHOD"]
    path = environ.get("PATH_INFO", "/")
    if method == "GET" and path == "/health":
        return {"ok": True, "app": "Russia Trip", "planner_version": PLANNER_VERSION}, []
    if method == "GET" and path == "/api/catalog":
        cities, popular = planner.catalog()
        return {"cities": cities, "popular": popular, "ai_configured": ai.is_configured()}, []
    if method == "GET" and (match := re.fullmatch(r"/api/popular/([0-9]{1,6})", path)):
        result = planner.popular_plan(int(match[1]))
        if result is not None:
            return result, []

    if method == "POST" and path == "/api/plan":
        return _plan(json_payload(environ)), []
    raise RequestError("404 Not Found", "Страница не найдена.")


def static_file(path):
    if path == "/":
        return STATIC / "index.html"
    if re.fullmatch(r"/static/[a-z0-9._-]+", path):
        return STATIC / path[len("/static/"):]
    return None


def application(environ, start_response):
    status = "200 OK"
    extra = []
    headers = [
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
        ("Content-Security-Policy", (
            "default-src 'self'; img-src 'self' https://upload.wikimedia.org https://thumb.wikimedia.org; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
        )),
    ]
    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/")
    try:
        file = static_file(path) if method in {"GET", "HEAD"} else None
        if file and file.is_file():
            body = file.read_bytes()
            content_type = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            if content_type.startswith("text/") or content_type == "application/javascript":
                content_type += "; charset=utf-8"
            headers.append(("Cache-Control", "no-cache"))
        else:
            payload, extra = dispatch(environ)
            body = json.dumps(payload, ensure_ascii=False).encode()
            content_type = "application/json; charset=utf-8"
    except (RequestError, ValueError) as error:
        status = error.status if isinstance(error, RequestError) else "400 Bad Request"
        body = json.dumps({"error": str(error)}, ensure_ascii=False).encode()
        content_type = "application/json; charset=utf-8"
    except Exception:
        LOGGER.exception("Request processing failed")
        status = "500 Internal Server Error"
        body = '{"error":"Не удалось обработать запрос. Попробуй ещё раз."}'.encode()
        content_type = "application/json; charset=utf-8"
    if content_type.startswith("application/json"):
        headers.append(("Cache-Control", "no-store"))
    headers.extend(extra)
    headers.extend([("Content-Type", content_type), ("Content-Length", str(len(body)))])
    start_response(status, headers)
    return [b"" if method == "HEAD" else body]


class LocalServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


def _running_site(port):
    try:
        with urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as response:
            status = json.load(response)
            return status.get("app") == "Russia Trip" and status.get("planner_version") == PLANNER_VERSION
    except (OSError, URLError, ValueError, AttributeError):
        return False


def serve_local(open_browser=False):
    port = int(os.environ.get("PORT", "8000"))
    try:
        server = make_server("127.0.0.1", port, application, server_class=LocalServer)
    except OSError as error:
        if not open_browser or error.errno != errno.EADDRINUSE:
            raise
        if _running_site(port):
            subprocess.run(["/usr/bin/open", f"http://127.0.0.1:{port}"], check=True)
            return
        server = make_server("127.0.0.1", 0, application, server_class=LocalServer)

    with server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"Russia Trip → {url}", flush=True)
        if open_browser:
            subprocess.run(["/usr/bin/open", url], check=True)
        server.serve_forever()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    serve_local(open_browser="--open-browser" in sys.argv[1:])
