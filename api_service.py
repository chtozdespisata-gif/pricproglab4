import random
import time
import urllib3
import requests

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

DOMAIN = ".".join(["ru", "wikipedia", "org"])
PATH = "/".join(["w", "api.php"])
API_URL = f"https://{DOMAIN}/{PATH}"

# Официальный формат User-Agent для API Википедии, чтобы не резало запросы
HEADERS = {
    "User-Agent": "StudentFactsBot/1.0 (https://github.com; contact@example.com)"
}


class ApiRequestError(Exception):
    """Ошибка при обращении к внешнему API."""
    pass


def _make_request(params):
    """Делает запрос к API с одной повторной попыткой при случайном сбое сети."""
    for attempt in range(2):
        try:
            resp = requests.get(
                API_URL, params=params, headers=HEADERS, timeout=12, verify=False
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as err:
            print(f"[DEBUG API ERROR (попытка {attempt + 1})]: {err}")
            if attempt == 0:
                time.sleep(0.5)  # Пауза полсекунды перед повтором
            else:
                raise ApiRequestError(
                    "Не удалось получить ответ от сервера. Попробуй еще раз."
                )


def get_random_fact(short_mode=True):
    params = {
        "action": "query",
        "format": "json",
        "generator": "random",
        "grnnamespace": 0,
        "grnlimit": 1,
        "prop": "extracts|info",
        "exintro": True,
        "explaintext": True,
        "inprop": "url",
    }
    data = _make_request(params)

    pages = data.get("query", {}).get("pages", {})
    if not pages:
        raise ApiRequestError("Пустой ответ от базы знаний, попробуй еще раз.")

    page = next(iter(pages.values()))
    title = page.get("title", "Без названия")
    text = page.get("extract", "").strip()
    page_url = page.get("fullurl", "")

    if not text:
        return get_random_fact(short_mode)

    if short_mode:
        sentences = text.split(". ")
        text = ". ".join(sentences[:2])
        if not text.endswith("."):
            text += "."

    return {
        "title": title,
        "text": text,
        "url": page_url,
    }


def get_fact_by_topic(topic, short_mode=True):
    # Ищем статьи и сразу получаем их тексты за ОДИН запрос (generator=search)
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": topic.strip(),
        "gsrlimit": 15,
        "prop": "extracts|info",
        "exintro": True,
        "explaintext": True,
        "inprop": "url",
    }
    data = _make_request(params)

    pages = data.get("query", {}).get("pages", {})
    if not pages:
        raise ApiRequestError(
            f"По теме «{topic}» ничего не нашлось. Попробуй другое слово."
        )

    # Оставляем только те статьи, где реально есть текст
    valid_pages = [
        p for p in pages.values()
        if p.get("extract", "").strip() and "может означать:" not in p.get("extract", "").lower()
    ]

    if not valid_pages:
        raise ApiRequestError(
            f"По теме «{topic}» не удалось найти подходящее описание."
        )

    chosen = random.choice(valid_pages)
    title = chosen.get("title", topic)
    text = chosen.get("extract", "").strip()
    page_url = chosen.get("fullurl", "")

    if short_mode:
        sentences = text.split(". ")
        text = ". ".join(sentences[:2])
        if not text.endswith("."):
            text += "."

    return {
        "title": title,
        "text": text,
        "url": page_url,
    }
