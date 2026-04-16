"""背调编排引擎 - 按 11 项维度精准编排数据采集"""

from dataclasses import dataclass, field

from . import akshare_data
from . import news_scraper


@dataclass
class ResearchItem:
    """单项背调结果"""
    id: int
    title: str
    description: str
    data: list[dict] = field(default_factory=list)
    error: str = ""


# ─── 11 项背调维度定义 ──────────────────────────────

RESEARCH_ITEMS = [
    {
        "id": 1,
        "title": "主营业务及占比",
        "description": "公司主营业务构成、各板块收入占比",
        "akshare_fn": ["get_individual_info", "get_business_composition", "get_financial_report"],
        "news_keywords": ["主营业务 收入", "业务构成"],
        "use_reports": False,
        "use_interact": False,
    },
    {
        "id": 2,
        "title": "国产替代/市场占比",
        "description": "国产替代角色、全球/国内市场份额、行业地位",
        "akshare_fn": ["get_industry_info"],
        "news_keywords": ["国产替代", "市场份额 全球", "行业地位 龙头"],
        "use_reports": False,
        "use_interact": True,
    },
    {
        "id": 3,
        "title": "核心技术及壁垒",
        "description": "核心技术、专利布局、技术壁垒、研发投入",
        "akshare_fn": [],
        "news_keywords": ["核心技术 专利", "技术壁垒 研发", "技术突破 创新"],
        "use_reports": False,
        "use_interact": True,
    },
    {
        "id": 4,
        "title": "核心技术市场预期",
        "description": "机构评级、目标价、业绩预期、调研纪要",
        "akshare_fn": [],
        "news_keywords": ["机构调研", "业绩预期 目标价"],
        "use_reports": True,   # 研报只在这个维度拉一次
        "use_interact": False,
    },
    {
        "id": 5,
        "title": "财务报表+最新消息",
        "description": "最新财务报表数据、近期重要消息",
        "akshare_fn": ["get_financial_analysis", "get_financial_report", "get_stock_news"],
        "news_keywords": ["年报 季报 业绩", "营收 利润"],
        "use_reports": False,
        "use_interact": False,
    },
    {
        "id": 6,
        "title": "新赛道布局",
        "description": "新业务/新赛道布局、收购并购、产能扩张",
        "akshare_fn": [],
        "news_keywords": ["新业务 新赛道", "收购 并购", "产能扩张 投产", "战略合作"],
        "use_reports": False,
        "use_interact": True,
    },
    {
        "id": 7,
        "title": "十大流通股东(外资)",
        "description": "十大流通股东构成，识别外资持股",
        "akshare_fn": ["get_top_shareholders"],
        "news_keywords": ["外资 持股", "北向资金"],
        "use_reports": False,
        "use_interact": False,
    },
    {
        "id": 8,
        "title": "股东减持",
        "description": "近期股东增减持、大宗交易",
        "akshare_fn": ["get_shareholder_changes"],
        "news_keywords": ["股东 减持", "股东 增持", "大宗交易"],
        "use_reports": False,
        "use_interact": False,
    },
    {
        "id": 9,
        "title": "上下游客户",
        "description": "供应链、主要客户、重大订单、合作伙伴",
        "akshare_fn": [],
        "news_keywords": ["客户 订单", "供应链 供应商", "合作 伙伴"],
        "use_reports": False,
        "use_interact": True,
    },
    {
        "id": 10,
        "title": "ST风险+业绩分析",
        "description": "是否面临ST/退市风险、业绩预警",
        "akshare_fn": ["get_financial_analysis", "get_profit_data"],
        "news_keywords": ["ST 风险", "退市 亏损", "业绩预警"],
        "use_reports": False,
        "use_interact": False,
    },
    {
        "id": 11,
        "title": "扭亏为盈",
        "description": "近期利润变化趋势、是否扭亏",
        "akshare_fn": ["get_profit_data"],
        "news_keywords": ["扭亏 盈利", "利润 增长"],
        "use_reports": False,
        "use_interact": False,
    },
]


def _fetch_akshare(fn_name: str, symbol: str) -> list[dict]:
    fn = getattr(akshare_data, fn_name, None)
    if fn is None:
        return []
    try:
        return fn(symbol)
    except Exception as e:
        return [{"content": f"数据获取失败: {e}", "source": "系统", "time": ""}]


def _research_single_item(item_def: dict, symbol: str, stock_name: str) -> ResearchItem:
    """采集单个背调维度"""
    result = ResearchItem(
        id=item_def["id"],
        title=item_def["title"],
        description=item_def["description"],
    )

    all_data = []
    errors = []

    # 1. AKShare 结构化数据
    for fn_name in item_def.get("akshare_fn", []):
        try:
            all_data.extend(_fetch_akshare(fn_name, symbol))
        except Exception as e:
            errors.append(f"{fn_name}: {e}")

    # 2. 新闻搜索（每个维度用专属关键词，最多搜 2 组）
    for kw in item_def.get("news_keywords", [])[:2]:
        try:
            all_data.extend(
                news_scraper.search_news(kw, stock_name=stock_name, max_items=5)
            )
        except Exception as e:
            errors.append(f"新闻({kw}): {e}")

    # 3. 研报（仅维度 4）
    if item_def.get("use_reports"):
        try:
            all_data.extend(news_scraper.search_reports(symbol, max_items=8))
        except Exception as e:
            errors.append(f"研报: {e}")

    # 4. 互动易（指定维度才拉）
    if item_def.get("use_interact") and symbol.startswith(("0", "3")):
        try:
            all_data.extend(news_scraper.search_interact(symbol, max_items=3))
        except Exception as e:
            errors.append(f"互动易: {e}")

    # 去重（按内容前 30 字符）
    seen = set()
    unique = []
    for d in all_data:
        key = d.get("content", "")[:30]
        if key and key not in seen:
            seen.add(key)
            unique.append(d)

    result.data = unique
    if errors:
        result.error = "; ".join(errors)
    return result


def run_research(symbol: str, stock_name: str, progress_callback=None) -> list[ResearchItem]:
    """执行完整 11 维背调"""
    results = []
    for item_def in RESEARCH_ITEMS:
        if progress_callback:
            progress_callback(item_def["id"], item_def["title"], "starting")
        results.append(_research_single_item(item_def, symbol, stock_name))
        if progress_callback:
            progress_callback(item_def["id"], item_def["title"], "done")
    return results
