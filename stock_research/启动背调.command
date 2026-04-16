#!/bin/bash
# 股票背调信息搜集 - 一键启动脚本

cd "$(dirname "$0")"

# 激活虚拟环境
source venv/bin/activate

# 启动 Streamlit
echo "正在启动股票背调信息搜集应用..."
echo "浏览器将自动打开，如未打开请访问 http://localhost:8501"
echo ""
echo "按 Ctrl+C 停止应用"
echo ""

streamlit run app.py
