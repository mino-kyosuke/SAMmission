"""
攻殻機動隊 風 S.A.M.（Stand Alone Mission）体験アプリ
"""

import importlib.util
import sys
from pathlib import Path

_APP_DIR = Path(__file__).resolve().parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

# sys.path や作業ディレクトリに依存せず、必ず同じフォルダの sam_app_css.py を読む
_css_path = _APP_DIR / "sam_app_css.py"
if not _css_path.is_file():
    raise ImportError(f"sam_app_css.py が見つかりません: {_css_path}")
_css_spec = importlib.util.spec_from_file_location("sam_app_css", _css_path)
if _css_spec is None or _css_spec.loader is None:
    raise ImportError(f"sam_app_css の読み込みに失敗しました: {_css_path}")
_css_mod = importlib.util.module_from_spec(_css_spec)
sys.modules.setdefault("sam_app_css", _css_mod)
_css_spec.loader.exec_module(_css_mod)
SAM_APP_CSS = _css_mod.SAM_APP_CSS

# `python app.py` では Streamlit の実行コンテキストが無く session_state が壊れる。
# ターミナルや IDE の「Python で実行」でもブラウザで開けるよう、streamlit run に切り替える。
if __name__ == "__main__" and "streamlit" not in sys.modules:
    import subprocess

    raise SystemExit(
        subprocess.call(
            [sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve()), *sys.argv[1:]]
        )
    )

import streamlit as st

st.set_page_config(page_title="S.A.M.体験", layout="wide")

from sam_engine import (
    DEFAULT_CZ_GAMES,
    SamConfig,
    SYMBOL_STYLE,
    _expected_action,
    _init_state,
    _lamp,
    _phase_badge,
    _reel_marks,
    _render_reel_grid,
    execute_expected_action,
    press_max_bet,
    pull_lever,
    resolve_final_judge_button,
    start_chance_zone,
    stop_reel,
)

_init_state()

with st.sidebar:
    screen = st.radio(
        "画面",
        ["ゲーム", "ルールと抽選仕様"],
        key="app_main_screen",
    )

    if screen == "ゲーム":
        st.header("S.A.M.設定")
        st.caption("S.A.M.は11G+αでS.A.C.モード突入を目指すチャンスゾーンです。")

        st.slider("小役成立時の同期率上昇(%)", 1.0, 20.0, 6.0, 1.0, key="sam_sync_n")
        st.slider("レア役成立時の同期率上昇(%)", 5.0, 40.0, 18.0, 1.0, key="sam_sync_r")

        st.markdown("---")
        st.caption("成立役は解析値を参考にしたデモ用確率で内部抽選します。")

        _pay = Path(__file__).resolve().parent / "assets" / "paytable_ref.png"
        try:
            if _pay.is_file():
                st.image(str(_pay), caption="図柄・配当表", use_container_width=True)
        except OSError:
            pass
    else:
        st.caption("メイン欄にルール・抽選仕様を表示中です。「ゲーム」で筐体画面に戻ります。")

if screen == "ルールと抽選仕様":
    st.markdown(SAM_APP_CSS, unsafe_allow_html=True)
    from rules_content import render_rules_screen

    render_rules_screen(embedded=True)
    st.stop()

sync_up_normal = float(st.session_state.get("sam_sync_n", 6.0))
sync_up_rare = float(st.session_state.get("sam_sync_r", 18.0))
total_games = DEFAULT_CZ_GAMES

st.markdown(SAM_APP_CSS, unsafe_allow_html=True)

st.title("👾 S.A.M. - Stand Alone Mission 体験")
st.caption("公安9課、作戦開始。11G+αのCZでS.A.C.モード突入を目指せ。")

config = SamConfig(
    total_games=total_games,
    base_success_rate=0.0,
    rare_success_bonus=0.0,
    sync_up_normal=sync_up_normal,
    sync_up_rare=sync_up_rare,
    game_add_rate=0.0,
    game_add_count=0,
)

reel1, reel2, reel3 = _reel_marks()

stopped_labels = []
for idx, symbol in enumerate((reel1, reel2, reel3)):
    if idx < st.session_state.visible_reels:
        stopped_labels.append(f"[{SYMBOL_STYLE[symbol]['label']}]")
    else:
        stopped_labels.append("[---]")

stopped_line_text = " - ".join(stopped_labels)

spin_state_text = (
    "リール停止中: 左→中→右"
    if st.session_state.spin_in_progress
    else "待機中: 次ゲーム開始可能"
)

if not st.session_state.running or st.session_state.finished:
    flow_text = "作戦開始待機"
elif st.session_state.spin_in_progress:
    flow_text = "リール停止操作中"
elif st.session_state.bet_ready:
    flow_text = "レバーON待機"
else:
    flow_text = "MAX BET待機"

hack_wait_text = "待機中" if st.session_state.hack_pending else "なし"
hack_active_text = st.session_state.hack_pattern if st.session_state.hack_active else "なし"

hack_rate_text = (
    f" / 狙え期待度: {st.session_state.hack_pattern_rate * 100:.1f}%"
    if st.session_state.hack_active and st.session_state.hack_pattern_rate > 0
    else ""
)

notice_color = {
    "strong": "#ff5b7f",
    "weak": "#ffd166",
    "normal": "#8ecae6",
}.get(st.session_state.hack_notice_level, "#8ecae6")

flash_overlay_html = (
    "<div class='flash-overlay'></div>"
    if st.session_state.rough_flash_now
    else ""
)

judge_overlay_html = ""
if st.session_state.final_judge_pending and st.session_state.running and not st.session_state.finished:
    push_class = "push-text red" if st.session_state.final_judge_push_red else "push-text"
    judge_overlay_html = (
        f"<div class='judge-overlay'><div class='judge-card'>"
        f"<div style='font-size:0.9rem;color:#c8d4ea;'>FINAL JUDGE / EP{st.session_state.episode_stage}</div>"
        f"<div class='{push_class}'>押せ!!!</div></div></div>"
    )

ep_theme = {
    1: {"main": "#67b7ff", "sub": "#9ed0ff", "glow": "rgba(103,183,255,0.35)"},
    2: {"main": "#52d273", "sub": "#9ff0b4", "glow": "rgba(82,210,115,0.35)"},
    3: {"main": "#ff5f6d", "sub": "#ff9aa2", "glow": "rgba(255,95,109,0.35)"},
    4: {"main": "#ffd166", "sub": "#ffe29a", "glow": "rgba(255,209,102,0.40)"},
}.get(
    st.session_state.episode_stage,
    {"main": "#67b7ff", "sub": "#9ed0ff", "glow": "rgba(103,183,255,0.35)"},
)

lamp_row = (
    _lamp(st.session_state.running, "#38bdf8", "SYSTEM ONLINE")
    + _lamp(st.session_state.hack_pending, "#f59e0b", "NEXT HACK")
    + _lamp(st.session_state.success, "#ff4d6d", "RUSH READY")
)

# Markdown treats 4+ leading spaces as a code fence; HTML must be flush (no indent) per line.
_cabinet_html_parts = [
    '<div class="cabinet">',
    '<div class="hud-title">STAND ALONE MISSION</div>',
    f'<div style="display:flex;gap:18px;flex-wrap:wrap;margin-bottom:8px;">{lamp_row}</div>',
    '<div class="scanner"></div>',
    f'<div class="machine-panel" style="box-shadow: inset 0 0 22px {ep_theme["glow"]}; border-color: {ep_theme["main"]};">',
]
if flash_overlay_html:
    _cabinet_html_parts.append(flash_overlay_html)
if judge_overlay_html:
    _cabinet_html_parts.append(judge_overlay_html)
_cabinet_html_parts.extend(
    [
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">',
        "<div>",
        f'<div style="font-size:0.9rem;color:{ep_theme["sub"]};">EPISODE STAGE</div>',
        f'<div style="font-size:1.6rem;font-weight:800;color:{ep_theme["main"]};">EP{st.session_state.episode_stage}</div>',
        "</div>",
        "<div>",
        '<div style="font-size:0.9rem;color:#9eb9e0;">残りG数</div>',
        f'<div style="font-size:1.6rem;font-weight:800;color:#ffd166;">{st.session_state.remain_games}</div>',
        "</div>",
        f"<div>{_phase_badge(st.session_state.phase)}</div>",
        '<div style="min-width:220px;flex:1;">',
        f'<div style="font-size:0.86rem;color:{ep_theme["sub"]};">EP4到達でS.A.C.モード突入</div>',
        '<div style="height:14px;background:#0c1529;border-radius:999px;border:1px solid #2b4470;margin-top:6px;">',
        f'<div style="height:100%;width:{st.session_state.episode_stage * 25}%;background:{ep_theme["main"]};border-radius:999px;"></div>',
        "</div>",
        "</div>",
        "</div>",
        f'<div style="margin:8px 0 10px;font-size:0.82rem;color:#9ec2ee;">停止出目: {stopped_line_text}</div>',
        f'<div style="margin:-2px 0 8px;font-size:0.78rem;color:#97b9e6;">回胴HACK予約: {hack_wait_text} / 狙え演出: {hack_active_text}{hack_rate_text}</div>',
        f'<div style="margin:-2px 0 8px;font-size:0.88rem;color:{notice_color};font-weight:800;">{st.session_state.hack_notice}</div>',
        f'<div style="margin:-4px 0 8px;font-size:0.75rem;color:#7fa7d8;">現在の状態: {flow_text} / {spin_state_text}</div>',
        f"<div>{_render_reel_grid()}</div>",
        "</div>",
        "</div>",
    ]
)
st.markdown("".join(_cabinet_html_parts), unsafe_allow_html=True)

st.session_state.rough_flash_now = False

if st.session_state.hack_callout:
    st.markdown(
        f"<div class='hack-callout'>{st.session_state.hack_callout}</div>",
        unsafe_allow_html=True,
    )

top1, top2, top3, top4 = st.columns([1.2, 1, 1, 1.2])

with top1:
    if st.button("S.A.M.開始 / リセット", key="below_start", use_container_width=True):
        start_chance_zone(config)

with top2:
    if st.button(
        "① MAX BET",
        key="below_maxbet",
        disabled=not (
            st.session_state.running
            and not st.session_state.finished
            and not st.session_state.spin_in_progress
            and not st.session_state.bet_ready
            and not st.session_state.final_judge_pending
        ),
        use_container_width=True,
    ):
        press_max_bet()

with top3:
    if st.button(
        "② レバーON",
        key="below_lever",
        disabled=not (
            st.session_state.running
            and not st.session_state.finished
            and st.session_state.bet_ready
            and not st.session_state.spin_in_progress
            and not st.session_state.final_judge_pending
        ),
        use_container_width=True,
    ):
        pull_lever(config)

with top4:
    if st.button(
        "▶ 次の操作",
        key="next_action_shortcut",
        disabled=(_expected_action() == "none") or st.session_state.final_judge_pending,
        use_container_width=True,
    ):
        execute_expected_action(config)

st.markdown("#### リール停止")

sp1, left_col, center_col, right_col, sp2 = st.columns([1.2, 1, 1, 1, 1.2])

with left_col:
    if st.button(
        "🔴 左停止",
        key="below_left",
        disabled=not (
            st.session_state.spin_in_progress
            and st.session_state.visible_reels == 0
            and not st.session_state.final_judge_pending
        ),
        use_container_width=True,
    ):
        stop_reel(config, 0)

with center_col:
    center_label = "🔥 押せ!!! 🔥" if st.session_state.final_judge_pending else "🔴 中停止"
    center_disabled = not (
        (
            st.session_state.final_judge_pending
            and st.session_state.running
            and not st.session_state.finished
        )
        or (
            st.session_state.spin_in_progress
            and st.session_state.visible_reels == 1
            and not st.session_state.final_judge_pending
        )
    )

    if st.button(
        center_label,
        key="below_center",
        disabled=center_disabled,
        use_container_width=True,
    ):
        if st.session_state.final_judge_pending:
            resolve_final_judge_button()
        else:
            stop_reel(config, 1)

with right_col:
    if st.button(
        "🔴 右停止",
        key="below_right",
        disabled=not (
            st.session_state.spin_in_progress
            and st.session_state.visible_reels == 2
            and not st.session_state.final_judge_pending
        ),
        use_container_width=True,
    ):
        stop_reel(config, 2)

if st.session_state.celebration_id > st.session_state.celebration_seen_id:
    st.session_state.celebration_seen_id = st.session_state.celebration_id
    st.balloons()

if st.session_state.celebration_type == "rough":
    st.markdown(
        "<div class='celebrate-banner'>!!! ラフ目停止成功 !!!</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='se-burst'>ｷｭｲﾝ! ｷｭｲﾝ! ｷｭｷｭｷｭｲｰﾝ!!!</div>",
        unsafe_allow_html=True,
    )

elif st.session_state.celebration_type == "at":
    st.markdown(
        "<div class='celebrate-banner'>★★★ S.A.M. CLEAR - S.A.C.モード突入 ★★★</div>",
        unsafe_allow_html=True,
    )

if st.session_state.finished:
    if st.session_state.success:
        st.success(">>> GHOST DIVE AUTHORIZED - S.A.C.モード突入")
    else:
        st.error(">>> ACCESS DENIED - 作戦失敗")

elif st.session_state.running:
    if st.session_state.final_judge_pending:
        st.info("最終ジャッジ発生中: 中央の「押せ!!!」をタップしてください")
    else:
        st.info("操作順: MAX BET → レバーON → 左停止 → 中停止 → 右停止")

else:
    st.warning("STANDBY: S.A.M.開始 / リセットで作戦開始")

st.subheader("作戦ログ")

if st.session_state.log:
    log_html = "<br>".join(f"・{line}" for line in reversed(st.session_state.log))
    st.markdown(f"<div class='log-box'>{log_html}</div>", unsafe_allow_html=True)
else:
    st.caption("作戦ログはまだありません。")