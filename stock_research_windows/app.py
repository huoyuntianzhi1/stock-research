"""股票背调信息搜集应用 - Streamlit 主界面"""

import streamlit as st
from services.stock_basic import search_stock, resolve_stock
from services.research_engine import run_research, RESEARCH_ITEMS

st.set_page_config(
    page_title="股票背调信息搜集",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Apple 风格样式 ────────────────────────────────
st.markdown("""
<style>
/* ── 全局基础 ─────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

:root {
  --apple-blue: #0071e3;
  --apple-blue-hover: #0077ED;
  --apple-link: #0066cc;
  --apple-link-light: #2997ff;
  --apple-black: #1d1d1f;
  --apple-bg: #f5f5f7;
  --apple-bg-white: #ffffff;
  --apple-text-primary: #1d1d1f;
  --apple-text-secondary: rgba(0, 0, 0, 0.56);
  --apple-text-tertiary: rgba(0, 0, 0, 0.42);
  --apple-border: rgba(0, 0, 0, 0.08);
  --apple-card-radius: 12px;
  --apple-radius: 8px;
  --apple-shadow: rgba(0, 0, 0, 0.04) 0px 2px 8px 0px;
  --apple-shadow-elevated: rgba(0, 0, 0, 0.10) 0px 4px 24px 0px;
}

/* 全局字体 */
.stApp, .stApp * {
  font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text',
               'Helvetica Neue', Helvetica, 'PingFang SC', Arial, sans-serif !important;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ── 主区域背景 ───────────────────────── */
.stApp {
  background: var(--apple-bg) !important;
}

/* 去除 Streamlit 默认顶栏背景 */
header[data-testid="stHeader"] {
  background: rgba(255, 255, 255, 0.72) !important;
  backdrop-filter: saturate(180%) blur(20px) !important;
  -webkit-backdrop-filter: saturate(180%) blur(20px) !important;
  border-bottom: 1px solid var(--apple-border) !important;
}

/* ── 标题区域 ─────────────────────────── */
h1[tabindex="-1"] {
  font-size: 2.5rem !important;
  font-weight: 600 !important;
  letter-spacing: -0.025em !important;
  line-height: 1.1 !important;
  color: var(--apple-black) !important;
  margin-bottom: 0.25rem !important;
}

/* ── 搜索区域 ─────────────────────────── */
[data-testid="stTextInput"] input {
  background: var(--apple-bg-white) !important;
  border: 1px solid var(--apple-border) !important;
  border-radius: 11px !important;
  padding: 10px 16px !important;
  font-size: 1rem !important;
  color: var(--apple-text-primary) !important;
  letter-spacing: -0.022em !important;
  transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
  box-shadow: var(--apple-shadow) !important;
}

[data-testid="stTextInput"] input:focus {
  border-color: var(--apple-blue) !important;
  box-shadow: 0 0 0 3px rgba(0, 113, 227, 0.12) !important;
  outline: none !important;
}

[data-testid="stTextInput"] input::placeholder {
  color: var(--apple-text-tertiary) !important;
}

/* ── 主按钮（开始背调）────────────────── */
.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
  background: var(--apple-blue) !important;
  color: #ffffff !important;
  border: none !important;
  border-radius: var(--apple-radius) !important;
  padding: 10px 20px !important;
  font-size: 1rem !important;
  font-weight: 500 !important;
  letter-spacing: -0.022em !important;
  transition: all 0.2s ease !important;
  box-shadow: none !important;
}

.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
  background: var(--apple-blue-hover) !important;
  box-shadow: none !important;
}

.stButton > button[kind="primary"]:active,
.stButton > button[data-testid="stBaseButton-primary"]:active {
  transform: scale(0.98) !important;
}

/* ── 侧边栏 ───────────────────────────── */
[data-testid="stSidebar"] {
  background: var(--apple-bg-white) !important;
  border-right: 1px solid var(--apple-border) !important;
}

[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {
  border-bottom: 1px solid var(--apple-border) !important;
}

/* 侧边栏标题 */
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
  font-size: 0.8rem !important;
  font-weight: 600 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.04em !important;
  color: var(--apple-text-secondary) !important;
}

/* 侧边栏按钮 */
[data-testid="stSidebar"] .stButton > button {
  background: var(--apple-bg) !important;
  color: var(--apple-text-primary) !important;
  border: none !important;
  border-radius: var(--apple-radius) !important;
  padding: 8px 12px !important;
  font-size: 0.875rem !important;
  font-weight: 400 !important;
  text-align: left !important;
  transition: background 0.15s ease !important;
}

[data-testid="stSidebar"] .stButton > button:hover {
  background: #e8e8ed !important;
}

/* ── 来源标签 (Apple 风格) ─────────────── */
.tag {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.72rem;
  font-weight: 500;
  margin-right: 4px;
  letter-spacing: -0.01em;
  line-height: 1.5;
}
.tag-news   { background: rgba(52, 199, 89, 0.12); color: #248a3d; }
.tag-report { background: rgba(175, 82, 222, 0.12); color: #8944ab; }
.tag-ths    { background: rgba(0, 113, 227, 0.10); color: #0066cc; }
.tag-cninfo { background: rgba(0, 199, 190, 0.12); color: #00838f; }
.tag-dc     { background: rgba(255, 149, 0, 0.12); color: #c27200; }
.tag-other  { background: rgba(0, 0, 0, 0.05); color: rgba(0, 0, 0, 0.56); }

/* ── 信息条目 (Apple 风格卡片) ─────────── */
.item {
  padding: 14px 16px;
  border-bottom: 1px solid var(--apple-border);
  line-height: 1.55;
  transition: background 0.15s ease;
}
.item:last-child { border-bottom: none; }
.item:hover { background: rgba(0, 0, 0, 0.02); }

.item-content {
  color: var(--apple-text-primary);
  font-size: 0.9rem;
  letter-spacing: -0.022em;
  line-height: 1.55;
  text-decoration: none;
  transition: color 0.15s ease;
}
.item-content:hover { color: var(--apple-link); }

.item-meta { margin-top: 6px; display: flex; align-items: center; flex-wrap: wrap; gap: 4px; }
.item-time { color: var(--apple-text-tertiary); font-size: 0.75rem; letter-spacing: -0.01em; }
.item-link {
  color: var(--apple-link);
  font-size: 0.75rem;
  text-decoration: none;
  letter-spacing: -0.01em;
  transition: opacity 0.15s ease;
}
.item-link:hover { opacity: 0.7; }

/* ── 维度标题 (Apple 风格) ─────────────── */
.dim-header {
  margin-top: 2rem;
  margin-bottom: 0.5rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--apple-border);
}
.dim-header h3 {
  margin: 0;
  font-size: 1.25rem !important;
  font-weight: 600 !important;
  letter-spacing: -0.022em !important;
  color: var(--apple-black) !important;
  line-height: 1.2 !important;
}
.dim-count {
  color: var(--apple-text-secondary);
  font-size: 0.875rem;
  font-weight: 400;
}

/* ── 维度卡片容器 ─────────────────────── */
.dim-card {
  background: var(--apple-bg-white);
  border-radius: var(--apple-card-radius);
  box-shadow: var(--apple-shadow);
  overflow: hidden;
  margin-bottom: 0.5rem;
}

/* ── 进度条 (Apple 风格) ───────────────── */
[data-testid="stProgress"] > div > div > div > div {
  background: var(--apple-blue) !important;
  border-radius: 100px !important;
}

[data-testid="stProgress"] > div > div > div {
  background: rgba(0, 0, 0, 0.06) !important;
  border-radius: 100px !important;
  height: 6px !important;
}

/* ── Metric 卡片 (Apple 风格) ──────────── */
[data-testid="stMetricValue"] {
  font-size: 2.25rem !important;
  font-weight: 600 !important;
  letter-spacing: -0.025em !important;
  color: var(--apple-black) !important;
  line-height: 1.1 !important;
}

[data-testid="stMetricLabel"] {
  font-size: 0.8rem !important;
  font-weight: 500 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.02em !important;
  color: var(--apple-text-secondary) !important;
}

/* ── 分割线 ────────────────────────────── */
hr {
  border: none !important;
  border-top: 1px solid var(--apple-border) !important;
  margin: 2rem 0 !important;
}

/* ── Caption / 说明文字 ────────────────── */
.stCaption {
  color: var(--apple-text-secondary) !important;
  font-size: 0.875rem !important;
  letter-spacing: -0.022em !important;
}

/* ── Success / Info / Warning (Apple 风格) ─ */
.stAlert {
  border-radius: var(--apple-card-radius) !important;
  border: none !important;
  box-shadow: var(--apple-shadow) !important;
}

/* ── Spinner ───────────────────────────── */
.stSpinner > div {
  border-color: var(--apple-blue) transparent transparent transparent !important;
}

/* ── 页面底部 ──────────────────────────── */
footer { display: none !important; }

/* ── 整体内容区边距 ────────────────────── */
.block-container {
  padding-top: 4rem !important;
  padding-bottom: 4rem !important;
  max-width: 980px !important;
}

/* ── 侧边栏信息列表 ────────────────────── */
[data-testid="stSidebar"] ul {
  list-style: none !important;
  padding-left: 0 !important;
}

[data-testid="stSidebar"] li {
  padding: 4px 0 !important;
  font-size: 0.85rem !important;
  color: var(--apple-text-secondary) !important;
}

[data-testid="stSidebar"] li strong {
  color: var(--apple-text-primary) !important;
  font-weight: 500 !important;
}

/* ── 维度描述文字 ──────────────────────── */
.stCaption {
  color: var(--apple-text-secondary) !important;
}

/* ── 滚动条 (Apple 风格) ───────────────── */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.15);
  border-radius: 100px;
}
::-webkit-scrollbar-thumb:hover {
  background: rgba(0, 0, 0, 0.3);
}
</style>
""", unsafe_allow_html=True)


# ─── 渲染辅助 ──────────────────────────────

_SOURCE_CSS = {
    "东方财富新闻": "tag-news",
    "券商研报":    "tag-report",
    "同花顺":      "tag-ths",
    "互动易(深交所)": "tag-cninfo",
    "东方财富":    "tag-dc",
}


def _source_tag(source: str) -> str:
    css = _SOURCE_CSS.get(source, "tag-other")
    return f'<span class="tag {css}">{source}</span>'


def _render_item(item: dict):
    content = item.get("content", "")
    source = item.get("source", "")
    time_str = item.get("time", "")
    link = item.get("link", "")

    if link:
        content_html = f'<a href="{link}" target="_blank" class="item-content">{content}</a>'
    else:
        content_html = f'<span class="item-content">{content}</span>'

    meta_parts = [_source_tag(source)]
    if time_str:
        meta_parts.append(f'<span class="item-time">{time_str}</span>')
    if link:
        meta_parts.append(f'<a href="{link}" target="_blank" class="item-link">查看原文 ›</a>')

    st.markdown(
        f'<div class="item">'
        f'<div>{content_html}</div>'
        f'<div class="item-meta">{"".join(meta_parts)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


# ─── 侧边栏 ──────────────────────────────

with st.sidebar:
    st.header("查询历史")
    if "history" not in st.session_state:
        st.session_state.history = []
    if st.session_state.history:
        for i, h in enumerate(reversed(st.session_state.history[-10:])):
            if st.button(f"{h['symbol']} {h['name']}", key=f"h{i}", use_container_width=True):
                st.session_state.quick_search = h["symbol"]
                st.rerun()
    else:
        st.caption("暂无查询记录")

    st.divider()
    st.header("数据源")
    st.markdown("""
- **东方财富数据中心** — 公司信息
- **东方财富新闻** — 资讯搜索
- **券商研报** — 机构研究
- **同花顺(THS)** — 财务/股东
- **互动易** — 投资者问答
    """)


# ─── 主界面 ──────────────────────────────

st.markdown("""
<div style="margin-bottom: 0.25rem;">
<span style="font-size: 2.5rem; font-weight: 600; letter-spacing: -0.025em; line-height: 1.1; color: #1d1d1f;">
股票背调信息搜集
</span>
</div>
""", unsafe_allow_html=True)
st.caption("输入股票名称或代码，自动搜集 11 个维度的背调信息，每条标注来源和原文链接")

col1, col2 = st.columns([5, 1])
with col1:
    default_val = st.session_state.get("quick_search", "")
    if default_val:
        st.session_state.pop("quick_search", None)
    search_input = st.text_input(
        "股票名称/代码",
        value=default_val,
        placeholder="输入股票名称或代码，例如：比亚迪、002594",
        label_visibility="collapsed",
    )
with col2:
    search_clicked = st.button("开始背调", type="primary", use_container_width=True)

if not (search_clicked and search_input.strip()):
    st.stop()

# ─── 1. 解析股票 ──────────────────────────────
with st.spinner("正在查询股票..."):
    try:
        stock_info = resolve_stock(search_input.strip())
    except ValueError as e:
        st.error(str(e))
        st.stop()
    except Exception as e:
        st.error(f"查询失败: {e}")
        st.stop()

symbol = stock_info["symbol"]
name = stock_info["name"]

if not any(h["symbol"] == symbol for h in st.session_state.history):
    st.session_state.history.append({"symbol": symbol, "name": name})

# 多匹配提示
try:
    matches = search_stock(search_input.strip())
    if len(matches) > 1:
        chosen = f"**{symbol} {name}**"
        others = ", ".join(f"`{m['symbol']}` {m['name']}" for m in matches if m["symbol"] != symbol)
        st.info(f"已选择 {chosen}（共 {len(matches)} 个匹配: {others}）")
    else:
        st.success(f"已定位: **{symbol} {name}**")
except Exception:
    st.success(f"已定位: **{symbol} {name}**")

# ─── 2. 执行背调 ──────────────────────────────
st.divider()
progress_bar = st.progress(0, text="准备开始...")
status_text = st.empty()
step_done = {}


def on_progress(item_id, title, status):
    step_done[item_id] = status == "done"
    done = sum(step_done.values())
    progress_bar.progress(done / 11, text=f"[{done}/11] {title}")
    status_text.info(f"正在采集「{title}」...")


try:
    results = run_research(symbol, name, progress_callback=on_progress)
except Exception as e:
    st.error(f"背调出错: {e}")
    st.stop()

progress_bar.progress(1.0, text="背调完成")
status_text.empty()

# ─── 3. 汇总统计 ──────────────────────────────
st.divider()
total = sum(len(r.data) for r in results)
hit = sum(1 for r in results if r.data)
col_a, col_b = st.columns(2)
col_a.metric("信息总条数", total)
col_b.metric("有数据维度", f"{hit}/11")

# ─── 4. 逐维度展示 ──────────────────────────────
st.divider()

for result in results:
    count = len(result.data)
    st.markdown(
        f'<div class="dim-header">'
        f'<h3>{result.id}. {result.title} '
        f'<span class="dim-count">({count} 条)</span></h3>'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.caption(result.description)

    if result.data:
        st.markdown('<div class="dim-card">', unsafe_allow_html=True)
        for item in result.data:
            _render_item(item)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.caption("_暂未获取到相关数据_")

st.divider()
st.caption("数据来源：东方财富、券商研报、同花顺、互动易  ·  信息仅供参考，不构成投资建议")
