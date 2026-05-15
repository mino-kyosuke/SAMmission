"""ルール・抽選仕様（マルチページ）。メイン app でも同じ内容をサイドバーから表示できます。"""

import sys
from pathlib import Path

import streamlit as st

_APP_DIR = Path(__file__).resolve().parent.parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

st.set_page_config(page_title="ルールと抽選仕様 | Stand Alone Mission", layout="wide")

from sam_app_css import SAM_APP_CSS
from rules_content import render_rules_screen

st.markdown(SAM_APP_CSS, unsafe_allow_html=True)
render_rules_screen(embedded=False)
