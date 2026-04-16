"""AKShare 结构化数据采集模块"""

import re
import time
from datetime import datetime

import akshare as ak
import pandas as pd
import requests as req


# 请求间隔（秒），避免触发频率限制
_REQUEST_DELAY = 0.5

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}


def _format_item(content: str, source: str, time_str: str = "", link: str = "") -> dict:
    """统一返回格式"""
    item = {
        "content": content,
        "source": source,
        "time": time_str or datetime.now().strftime("%Y-%m-%d"),
    }
    if link:
        item["link"] = link
    return item


def _safe_call(func, *args, **kwargs) -> pd.DataFrame | None:
    """安全调用 AKShare 接口，失败返回 None"""
    try:
        time.sleep(_REQUEST_DELAY)
        result = func(*args, **kwargs)
        if isinstance(result, pd.DataFrame) and result.empty:
            return None
        return result
    except Exception:
        return None


def _fetch_org_info_datacenter(symbol: str) -> dict:
    """通过东方财富 datacenter 获取公司基本信息"""
    try:
        url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
        params = {
            "reportName": "RPT_F10_BASIC_ORGINFO",
            "columns": "ALL",
            "filter": f'(SECURITY_CODE="{symbol}")',
            "pageNumber": 1,
            "pageSize": 1,
        }
        resp = req.get(url, params=params, headers=_HEADERS, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            records = data.get("result", {}).get("data", [])
            if records:
                return records[0]
    except Exception:
        pass
    return {}


def get_individual_info(symbol: str) -> list[dict]:
    """获取公司基本信息（主营业务、行业等）"""
    items = []

    # 优先使用 datacenter API
    org_info = _fetch_org_info_datacenter(symbol)
    if org_info:
        field_map = {
            "ORG_NAME": "公司名称",
            "BOARD_NAME_LEVEL": "行业分类",
            "EM2016": "东财行业",
            "INDUSTRYCSRC1": "证监会行业",
            "MAIN_BUSINESS": "主营业务",
            "BUSINESS_SCOPE": "经营范围",
            "ORG_PROFILE": "公司简介",
            "CHAIRMAN": "董事长",
            "PRESIDENT": "行长/总经理",
            "LEGAL_PERSON": "法人代表",
            "SECRETARY": "董秘",
            "LISTING_DATE": "上市日期",
            "ADDRESS": "办公地址",
            "ORG_WEB": "公司网站",
            "EMP_NUM": "员工人数",
            "ACTUAL_HOLDER": "实际控制人",
        }
        for api_field, display_name in field_map.items():
            val = org_info.get(api_field)
            if val and str(val) not in ("None", "nan", ""):
                val_str = str(val)
                # 截断过长的内容
                if len(val_str) > 200:
                    val_str = val_str[:200] + "..."
                items.append(_format_item(f"{display_name}: {val_str}", "东方财富"))

    if not items:
        # 备选：AKShare
        df = _safe_call(ak.stock_individual_info_em, symbol=symbol)
        if df is not None:
            for _, row in df.iterrows():
                field = str(row.iloc[0])
                val = str(row.iloc[1])
                if val and val not in ("nan", "-", ""):
                    items.append(_format_item(f"{field}: {val}", "AKShare/东方财富"))

    return items


def get_financial_analysis(symbol: str) -> list[dict]:
    """获取财务分析指标（使用同花顺数据源，取最近几期）"""
    df = _safe_call(ak.stock_financial_abstract_ths, symbol=symbol, indicator="按报告期")
    if df is None:
        return []

    items = []
    for _, row in df.tail(4).iterrows():
        date_str = str(row.get("报告期", ""))
        parts = []
        for col in ["净利润", "基本每股收益", "每股净资产", "净资产收益率",
                     "净利润同比增长率", "营业总收入同比增长率", "销售净利率",
                     "资产负债率", "营业总收入"]:
            if col in row.index:
                val = row[col]
                if pd.notna(val) and str(val) not in ("False", "nan", "None"):
                    parts.append(f"{col}: {val}")
        if parts:
            content = f"【{date_str}】 " + "；".join(parts)
            items.append(_format_item(content, "同花顺", date_str))

    items.reverse()
    return items


def get_financial_report(symbol: str) -> list[dict]:
    """获取财务报表摘要（使用同花顺数据源，取最近几年）"""
    df = _safe_call(ak.stock_financial_abstract_ths, symbol=symbol, indicator="按年度")
    if df is None:
        return []

    items = []
    for _, row in df.tail(3).iterrows():
        date_str = str(row.get("报告期", ""))
        parts = []
        for col in ["净利润", "扣非净利润", "营业总收入", "基本每股收益",
                     "每股净资产", "净资产收益率", "净利润同比增长率"]:
            if col in row.index:
                val = row[col]
                if pd.notna(val) and str(val) not in ("False", "nan", "None"):
                    parts.append(f"{col}: {val}")
        if parts:
            content = f"【{date_str}】 " + "；".join(parts)
            items.append(_format_item(content, "同花顺", date_str))

    items.reverse()
    return items


def get_stock_news(symbol: str) -> list[dict]:
    """获取个股新闻（调用 news_scraper）"""
    from . import news_scraper
    stock_name = ""
    org_info = _fetch_org_info_datacenter(symbol)
    if org_info:
        stock_name = org_info.get("SECURITY_NAME_ABBR", "")
    return news_scraper.search_news(stock_name or symbol, stock_name="", max_items=10)


def get_top_shareholders(symbol: str) -> list[dict]:
    """获取十大流通股东（含外资识别）"""
    df = _safe_call(ak.stock_circulate_stock_holder, symbol=symbol)
    if df is None:
        return []

    items = []
    if "截止日期" in df.columns:
        latest_date = df["截止日期"].iloc[0]
        latest_df = df[df["截止日期"] == latest_date]
    else:
        latest_df = df.head(10)

    for _, row in latest_df.head(10).iterrows():
        holder_name = str(row.get("股东名称", ""))
        hold_ratio = ""
        for col in row.index:
            if "比例" in str(col):
                val = row[col]
                if pd.notna(val):
                    hold_ratio = f"持股比例: {val}%"
                break
        hold_count = ""
        if "持股数量" in row.index and pd.notna(row["持股数量"]):
            hold_count = f"持股数量: {row['持股数量']}"

        is_foreign = any(
            kw in holder_name
            for kw in ["香港", "深股通", "沪股通", "QFII", "MORGAN", "CITI", "UBS", "GOLDMAN", "境外"]
        )
        label = " [外资]" if is_foreign else ""
        content = f"股东: {holder_name}{label}"
        if hold_ratio:
            content += f"；{hold_ratio}"
        if hold_count:
            content += f"；{hold_count}"

        date_str = str(row.get("截止日期", ""))
        items.append(_format_item(content, "同花顺", date_str))

    return items


def get_shareholder_changes(symbol: str) -> list[dict]:
    """获取股东增减持（使用 stock_main_stock_holder 对比多期数据）"""
    df = _safe_call(ak.stock_main_stock_holder, stock=symbol)
    if df is None:
        return []

    items = []
    if "截至日期" not in df.columns:
        return items

    dates = df["截至日期"].unique()
    if len(dates) < 2:
        for _, row in df.head(10).iterrows():
            holder_name = str(row.get("股东名称", ""))
            ratio = row.get("持股比例", "")
            date_str = str(row.get("截至日期", ""))
            if holder_name and holder_name != "nan":
                content = f"股东: {holder_name}；持股比例: {ratio}%"
                items.append(_format_item(content, "同花顺", date_str))
        return items

    latest = dates[0]
    previous = dates[1]

    latest_df = df[df["截至日期"] == latest]
    previous_df = df[df["截至日期"] == previous]

    def normalize_name(name):
        return str(name).replace("\u4e00", "-").replace("—", "-").replace("一", "-").strip()

    latest_holders = {}
    for _, row in latest_df.iterrows():
        name = normalize_name(row.get("股东名称", ""))
        ratio = row.get("持股比例", 0)
        if name and name != "nan":
            try:
                latest_holders[name] = float(ratio)
            except (ValueError, TypeError):
                latest_holders[name] = 0

    previous_holders = {}
    for _, row in previous_df.iterrows():
        name = normalize_name(row.get("股东名称", ""))
        ratio = row.get("持股比例", 0)
        if name and name != "nan":
            try:
                previous_holders[name] = float(ratio)
            except (ValueError, TypeError):
                previous_holders[name] = 0

    all_holders = set(latest_holders.keys()) | set(previous_holders.keys())
    changes = []
    for holder in all_holders:
        new_ratio = latest_holders.get(holder, 0)
        old_ratio = previous_holders.get(holder, 0)
        change = new_ratio - old_ratio

        if abs(change) > 0.005:
            is_new = holder not in previous_holders
            is_exit = holder not in latest_holders

            if is_new:
                desc = f"新进，持股比例: {new_ratio:.2f}%"
            elif is_exit:
                desc = f"退出（上期持股: {old_ratio:.2f}%）"
            else:
                direction = "增持" if change > 0 else "减持"
                desc = f"{direction} {abs(change):.2f}%（{old_ratio:.2f}% → {new_ratio:.2f}%）"

            content = f"股东: {holder}；{desc}"
            changes.append((abs(change), _format_item(content, "同花顺", str(latest))))

    changes.sort(key=lambda x: x[0], reverse=True)
    items = [item for _, item in changes]
    return items


def get_industry_info(symbol: str) -> list[dict]:
    """获取所属行业板块信息"""
    org_info = _fetch_org_info_datacenter(symbol)
    items = []
    if org_info:
        for field in ["BOARD_NAME_LEVEL", "EM2016", "INDUSTRYCSRC1"]:
            val = org_info.get(field)
            if val and str(val) not in ("None", "nan", ""):
                display = {"BOARD_NAME_LEVEL": "申万行业", "EM2016": "东财行业", "INDUSTRYCSRC1": "证监会行业"}
                items.append(_format_item(f"{display.get(field, field)}: {val}", "东方财富"))

    if not items:
        info_df = _safe_call(ak.stock_individual_info_em, symbol=symbol)
        if info_df is not None:
            for _, row in info_df.iterrows():
                if str(row.iloc[0]) == "行业":
                    val = str(row.iloc[1])
                    if val and val != "nan":
                        items.append(_format_item(f"行业: {val}", "AKShare/东方财富"))

    return items


def get_profit_data(symbol: str) -> list[dict]:
    """获取利润数据（用于扭亏为盈判断）"""
    df = _safe_call(ak.stock_financial_abstract_ths, symbol=symbol, indicator="按报告期")
    if df is None:
        return []

    items = []
    for _, row in df.tail(4).iterrows():
        date_str = str(row.get("报告期", ""))
        parts = []
        for col in ["净利润", "净利润同比增长率", "基本每股收益",
                     "净资产收益率", "营业总收入", "扣非净利润"]:
            if col in row.index:
                val = row[col]
                if pd.notna(val) and str(val) not in ("False", "nan", "None"):
                    parts.append(f"{col}: {val}")
        if parts:
            content = f"【{date_str}】 " + "；".join(parts)
            items.append(_format_item(content, "同花顺", date_str))

    items.reverse()
    return items


def get_business_composition(symbol: str) -> list[dict]:
    """获取主营业务构成"""
    org_info = _fetch_org_info_datacenter(symbol)
    items = []
    if org_info:
        for field in ["MAIN_BUSINESS", "BUSINESS_SCOPE", "ORG_PROFILE"]:
            val = org_info.get(field)
            if val and str(val) not in ("None", "nan", ""):
                display = {"MAIN_BUSINESS": "主营业务", "BUSINESS_SCOPE": "经营范围", "ORG_PROFILE": "公司简介"}
                val_str = str(val)
                if len(val_str) > 300:
                    val_str = val_str[:300] + "..."
                items.append(_format_item(f"{display.get(field, field)}: {val_str}", "东方财富"))

    if not items:
        info_df = _safe_call(ak.stock_individual_info_em, symbol=symbol)
        if info_df is not None:
            for _, row in info_df.iterrows():
                field = str(row.iloc[0])
                val = str(row.iloc[1])
                if field in ("主营业务", "经营范围") and val and val not in ("nan", "-", ""):
                    items.append(_format_item(f"{field}: {val}", "AKShare/东方财富"))

    return items
