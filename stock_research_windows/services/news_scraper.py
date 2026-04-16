"""多源新闻/研报/互动易抓取模块"""

import json
import re
import time
from datetime import datetime, timedelta

import requests


_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}

_REQUEST_DELAY = 0.3
_TIMEOUT = 10


def _format_item(content: str, source: str, time_str: str = "", link: str = "") -> dict:
    item = {
        "content": content,
        "source": source,
        "time": time_str or datetime.now().strftime("%Y-%m-%d"),
    }
    if link:
        item["link"] = link
    return item


def _is_recent(time_str: str, days: int = 120) -> bool:
    if not time_str or time_str == "nan":
        return True
    for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y%m%d"]:
        try:
            dt = datetime.strptime(time_str.strip(), fmt)
            return dt >= datetime.now() - timedelta(days=days)
        except ValueError:
            continue
    return True


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


# ─── 东方财富新闻搜索 ────────────────────────────────

def search_news(keyword: str, stock_name: str = "", max_items: int = 6) -> list[dict]:
    """纯新闻搜索（不含研报），用东方财富搜索接口"""
    search_kw = f"{stock_name} {keyword}".strip() if stock_name else keyword
    items = []
    try:
        time.sleep(_REQUEST_DELAY)
        jsonp_param = json.dumps({
            "uid": "", "keyword": search_kw,
            "type": ["cmsArticleWebOld"],
            "client": "web", "clientType": "web", "clientVersion": "curr",
            "param": {"cmsArticleWebOld": {
                "searchScope": "default", "sort": "default",
                "pageIndex": 1, "pageSize": max_items,
                "preTag": "", "postTag": "",
            }},
        }, ensure_ascii=False)
        r = requests.get(
            "https://search-api-web.eastmoney.com/search/jsonp",
            params={"cb": "jQuery", "param": jsonp_param},
            headers={**_HEADERS, "Referer": "https://so.eastmoney.com/"},
            timeout=_TIMEOUT,
        )
        if r.status_code == 200:
            raw = re.sub(r"^[^(]+\(", "", r.text)
            raw = re.sub(r"\)$", "", raw)
            data = json.loads(raw)
            for entry in data.get("result", {}).get("cmsArticleWebOld", []):
                title = _strip_html(entry.get("title", ""))
                content = _strip_html(entry.get("content", ""))
                pub_time = entry.get("date", "")
                url = entry.get("article_url", "") or entry.get("url", "")
                text = title
                if content and content != title:
                    text = f"{title} — {content[:120]}"
                if text and _is_recent(pub_time):
                    items.append(_format_item(text, "东方财富新闻", pub_time, url))
    except Exception:
        pass
    return items


# ─── 券商研报 ────────────────────────────────

def search_reports(code: str, max_items: int = 8) -> list[dict]:
    """拉取该股票的券商研报"""
    items = []
    try:
        time.sleep(_REQUEST_DELAY)
        r = requests.get(
            "https://reportapi.eastmoney.com/report/list",
            params={
                "industryCode": "*", "pageSize": max_items,
                "industry": "*", "rating": "*", "ratingChange": "*",
                "beginTime": "2024-01-01",
                "endTime": datetime.now().strftime("%Y-%m-%d"),
                "pageNo": 1, "fields": "", "qType": 0,
                "orgCode": "", "code": code,
            },
            headers=_HEADERS,
            timeout=_TIMEOUT,
        )
        if r.status_code == 200:
            for d in r.json().get("data", []):
                title = d.get("title", "")
                org = d.get("orgSName", "")
                rating = d.get("emRatingName", "")
                pub_date = str(d.get("publishDate", ""))[:10]
                encode_url = d.get("encodeUrl", "")
                url = f"https://data.eastmoney.com/report/zw_stock.jshtml?encodeUrl={encode_url}" if encode_url else ""
                content = f"{title}"
                if org:
                    content += f" | 来源: {org}"
                if rating:
                    content += f" | 评级: {rating}"
                if content:
                    items.append(_format_item(content, "券商研报", pub_date, url))
    except Exception:
        pass
    return items


# ─── 深交所互动易 ────────────────────────────────

def search_interact(code: str, max_items: int = 5) -> list[dict]:
    """互动易 — 投资者问答"""
    items = []
    try:
        time.sleep(_REQUEST_DELAY)
        r = requests.get(
            "https://irm.cninfo.com.cn/ircs/interaction/queryQuestionList.do",
            params={"stockcode": code, "pageNo": 1, "pageSize": max_items, "isDesc": 1},
            headers={**_HEADERS, "Referer": "https://irm.cninfo.com.cn/"},
            timeout=_TIMEOUT,
        )
        if r.status_code == 200:
            data = r.json()
            rows = data.get("data", data.get("list", []))
            if isinstance(rows, dict):
                rows = rows.get("interactions", rows.get("list", []))
            if isinstance(rows, list):
                for row in rows[:max_items]:
                    question = row.get("mainContent", row.get("questionContent", ""))
                    answer = row.get("attachedContent", row.get("answerContent", ""))
                    pub_time = row.get("questionDate", row.get("createdTime", ""))
                    q = _strip_html(str(question))[:80]
                    a = _strip_html(str(answer))[:80]
                    text = f"问: {q}"
                    if a:
                        text += f" → 答: {a}"
                    if text and text not in ("问: ", "问: None"):
                        items.append(_format_item(text, "互动易(深交所)", str(pub_time)[:10]))
    except Exception:
        pass
    return items
