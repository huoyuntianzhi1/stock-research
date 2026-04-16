"""股票代码查询与验证模块"""

import re

import requests


_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://so.eastmoney.com/",
}


def search_stock(keyword: str) -> list[dict]:
    """
    根据股票名称/代码/拼音模糊查询，使用东方财富搜索接口。
    返回匹配结果列表，每个结果包含 symbol(代码) 和 name(名称)。
    """
    keyword = keyword.strip()
    if not keyword:
        return []

    results = []

    # 1. 东方财富搜索建议接口
    try:
        url = "https://searchapi.eastmoney.com/api/suggest/get"
        params = {
            "input": keyword,
            "type": "14",
            "token": "D43BF722C8E33BDC906FB84D85E326E8",
            "count": "20",
        }
        resp = requests.get(url, params=params, headers=_HEADERS, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            items = data.get("QuotationCodeTable", {}).get("Data", [])
            for item in items:
                classify = item.get("Classify", "")
                if classify == "AStock":
                    results.append({
                        "symbol": item["Code"],
                        "name": item["Name"],
                    })
    except Exception:
        pass

    if results:
        return results

    # 2. 备选：东方财富 datacenter 搜索
    try:
        url = "https://search-api-web.eastmoney.com/search/jsonp"
        jsonp_param = (
            '{"uid":"","keyword":"' + keyword + '",'
            '"type":["secucode"],"client":"web","clientType":"web",'
            '"clientVersion":"curr",'
            '"param":{"secucode":{"searchScope":"default","sort":"default",'
            '"pageIndex":1,"pageSize":20,"preTag":"","postTag":""}}}'
        )
        params = {"cb": "jQuery", "param": jsonp_param}
        resp = requests.get(url, params=params, headers=_HEADERS, timeout=10)
        if resp.status_code == 200:
            json_str = re.sub(r"^[^(]+\(", "", resp.text)
            json_str = re.sub(r"\)$", "", json_str)
            import json
            data = json.loads(json_str)
            secucode = data.get("result", {}).get("secucode", [])
            for item in secucode:
                code = item.get("Code", "")
                name = item.get("Name", "")
                security_type = item.get("SecurityTypeName", "")
                if "A" in security_type and code and name:
                    results.append({"symbol": code, "name": name})
    except Exception:
        pass

    return results


def resolve_stock(keyword: str) -> dict:
    """
    解析用户输入，返回唯一匹配的股票信息。
    优先精确匹配代码，其次精确匹配名称，最后取第一个模糊匹配。

    返回: {"symbol": "000001", "name": "平安银行"}
    """
    keyword = keyword.strip()
    if not keyword:
        raise ValueError("请输入股票名称或代码")

    results = search_stock(keyword)
    if not results:
        raise ValueError(f"未找到与「{keyword}」匹配的 A 股")

    # 优先精确匹配代码
    for r in results:
        if r["symbol"] == keyword:
            return r

    # 优先精确匹配名称
    for r in results:
        if r["name"] == keyword:
            return r

    # 返回第一个模糊匹配
    return results[0]
