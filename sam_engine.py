"""S.A.M.（Stand Alone Mission）のゲームロジック。UI は app.py。"""

from __future__ import annotations

import base64
import random
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

DEFAULT_CZ_GAMES = 11

SYMBOL_STYLE = {
    "red7": {"label": "7", "bg": "#cf1020", "fg": "#ffffff"},
    "white7": {"label": "W7", "bg": "#f3f4f6", "fg": "#0b1222"},
    "bar": {"label": "BAR", "bg": "#111827", "fg": "#d1d5db"},
    "blue": {"label": "氷", "bg": "#2da8ff", "fg": "#f5fcff"},
    "suika": {"label": "ス", "bg": "#22c55e", "fg": "#052e16"},
    "bell": {"label": "鈴", "bg": "#ffcb3d", "fg": "#4a2a00"},
    "cherry": {"label": "🍒", "bg": "#f35b93", "fg": "#ffffff"},
    "replay": {"label": "RE", "bg": "#1a4dbf", "fg": "#d6ecff"},
    "blank": {"label": "●", "bg": "#9aa3af", "fg": "#f3f4f6"},
    "sam": {"label": "S.A.M.", "bg": "#3ed2a6", "fg": "#062019"},
}

BASE_DIR = Path(__file__).resolve().parent

SYMBOL_IMAGE_FILES = {
    "red7": BASE_DIR / "assets" / "symbols" / "red7.png",
    "white7": BASE_DIR / "assets" / "symbols" / "white7.png",
    "bar": BASE_DIR / "assets" / "symbols" / "bar.png",
    "blue": BASE_DIR / "assets" / "symbols" / "blue.png",
    "suika": BASE_DIR / "assets" / "symbols" / "suika.png",
    "bell": BASE_DIR / "assets" / "symbols" / "bell.png",
    "cherry": BASE_DIR / "assets" / "symbols" / "cherry.png",
    "replay": BASE_DIR / "assets" / "symbols" / "replay.png",
    "blank": BASE_DIR / "assets" / "symbols" / "blank.png",
    "sam": BASE_DIR / "assets" / "symbols" / "sam.png",
}

REEL_STRIPS = [
    [
        "bell", "suika", "cherry", "bar", "replay", "bell", "suika", "blue", "suika", "bell",
        "replay", "blank", "white7", "replay", "bell", "suika", "red7", "replay", "bar", "blank",
    ],
    [
        "bell", "replay", "bar", "blank", "bar", "bell", "cherry", "blue", "suika", "bell",
        "replay", "white7", "blank", "white7", "bell", "replay", "red7", "suika", "replay", "blank",
    ],
    [
        "replay", "bell", "blank", "bar", "replay", "blue", "suika", "blue", "blank", "replay",
        "bell", "white7", "blank", "replay", "blue", "suika", "red7", "blank", "bell", "cherry",
    ],
]

ROLE_WEIGHTS = [
    ("replay", 1 / 9.6),
    ("common_bell", 1 / 12.0),
    ("common_bell", 1 / 27.3),
    ("weak_cherry", 1 / 99.9),
    ("suika", 1 / 99.9),
    ("weak_chance", 1 / 105.7),
    ("strong_chance", 1 / 546.1),
    ("strong_cherry", 1 / 546.1),
]

ROLE_LABEL = {
    "replay": "リプレイ",
    "bell_a": "押し順ベルA",
    "bell_b": "押し順ベルB",
    "common_bell": "共通ベル",
    "weak_cherry": "弱チェリー",
    "suika": "スイカ",
    "weak_chance": "弱チャンス目",
    "strong_chance": "強チャンス目",
    "strong_cherry": "強チェリー",
    "miss": "ハズレ",
}


@dataclass
class SamConfig:
    total_games: int
    base_success_rate: float
    rare_success_bonus: float
    sync_up_normal: float
    sync_up_rare: float
    game_add_rate: float
    game_add_count: int


def _init_state() -> None:
    defaults = {
        "running": False,
        "finished": False,
        "success": False,
        "remain_games": DEFAULT_CZ_GAMES,
        "sync_rate": 0.0,
        "phase": "STANDBY",
        "log": [],
        "trial_count": 0,
        "success_count": 0,
        "reel_stop_positions": [0, 0, 0],
        "last_role": "miss",
        "spin_in_progress": False,
        "visible_reels": 0,
        "pending_role": "miss",
        "episode_stage": 1,
        "hack_pending": False,
        "hack_active": False,
        "hack_pattern": "",
        "rough_success": False,
        "last_role_label": "ハズレ",
        "bet_ready": False,
        "hack_notice": "",
        "hack_notice_level": "normal",
        "consume_game_on_result": False,
        "grace_spin_available": False,
        "in_grace_spin": False,
        "celebration_type": "",
        "celebration_id": 0,
        "celebration_seen_id": 0,
        "rough_flash_reel": "",
        "rough_flash_now": False,
        "hack_callout": "",
        "final_judge_pending": False,
        "final_judge_rate": 0.0,
        "final_judge_success": False,
        "final_judge_push_red": False,
        "hack_pattern_rate": 0.0,
        "zero_game_spin_done": False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _append_log(message: str) -> None:
    st.session_state.log.append(message)
    if len(st.session_state.log) > 100:
        st.session_state.log = st.session_state.log[-100:]


def _phase_from_sync(sync_rate: float) -> str:
    if sync_rate >= 80:
        return "DIVE"
    if sync_rate >= 50:
        return "HACK"
    if sync_rate >= 25:
        return "TRACE"
    return "STANDBY"


def _phase_bonus(phase: str) -> float:
    return {
        "STANDBY": 0.00,
        "TRACE": 0.03,
        "HACK": 0.06,
        "DIVE": 0.10,
    }.get(phase, 0.0)


def _role_draw() -> str:
    weighted_total = sum(w for _, w in ROLE_WEIGHTS)
    miss_weight = max(0.0001, 1.0 - weighted_total)
    pool = ROLE_WEIGHTS + [("miss", miss_weight)]

    labels = [name for name, _ in pool]
    weights = [weight for _, weight in pool]

    return random.choices(labels, weights=weights, k=1)[0]


def _is_rare_role(role: str) -> bool:
    return role in {
        "weak_cherry",
        "suika",
        "weak_chance",
        "strong_chance",
        "strong_cherry",
    }


def _is_hack_lottery_target(role: str) -> bool:
    return role in {
        "replay",
        "common_bell",
        "weak_cherry",
        "suika",
        "weak_chance",
        "strong_chance",
        "strong_cherry",
    }


def _hack_trigger_rate(role: str) -> float:
    if role in {"weak_cherry", "suika", "weak_chance", "strong_chance", "strong_cherry"}:
        return 1.0
    if role in {"common_bell", "replay"}:
        return 0.4
    return 0.0


def _final_judge_rate(stage: int) -> float:
    table = {1: 0.20, 2: 0.50, 3: 0.80, 4: 1.0}
    return table.get(stage, 0.20)


def _pick_hack_pattern() -> tuple[str, float]:
    patterns = [
        ("中リールに白7を狙え", 0.674),
        ("右リールに白7を狙え", 0.655),
        ("中リールにBARを狙え", 0.405),
        ("右リールにBARを狙え", 0.405),
    ]

    pick = random.choice(patterns)
    return pick[0], pick[1]


def _forced_symbol_from_pattern(pattern: str) -> tuple[int, str]:
    if "中リール" in pattern and "白7" in pattern:
        return 1, "white7"

    if "右リール" in pattern and "白7" in pattern:
        return 2, "white7"

    if "中リール" in pattern and "BAR" in pattern:
        return 1, "bar"

    return 2, "bar"


def _apply_roughme_layout(stops: list[int], pattern: str, success: bool) -> tuple[list[int], bool, str]:
    if not success:
        return stops, False, ""

    def find_center_target(reel_idx: int, target: str):
        strip = REEL_STRIPS[reel_idx]
        for i in range(len(strip)):
            if strip[i] == target:
                return i
        return None

    def find_center_with_blank_sides(reel_idx: int, target: str):
        strip = REEL_STRIPS[reel_idx]
        candidates = []

        for i in range(len(strip)):
            if (
                strip[i] == target
                and strip[(i - 1) % len(strip)] == "blank"
                and strip[(i + 1) % len(strip)] == "blank"
            ):
                candidates.append(i)

        if candidates:
            return random.choice(candidates)

        return None

    def find_sand_target(reel_idx: int, target: str):
        strip = REEL_STRIPS[reel_idx]
        candidates = []

        for i in range(len(strip)):
            if strip[(i - 1) % len(strip)] == target and strip[(i + 1) % len(strip)] == target:
                candidates.append(i)

        if candidates:
            return random.choice(candidates)

        return None

    if "中リール" in pattern:
        target = "white7" if "白7" in pattern else "bar"
        c = find_sand_target(1, target)

        if c is not None:
            stops[1] = c
            return stops, True, "center"

        return stops, False, ""

    if "右リール" in pattern:
        target = "white7" if "白7" in pattern else "bar"
        r = find_center_with_blank_sides(2, target)

        if r is None:
            r = find_center_target(2, target)

        if r is not None:
            stops[2] = r
            return stops, True, "right"

        return stops, False, ""

    return stops, False, ""


def _clear_game_success(message: str) -> None:
    st.session_state.success = True
    st.session_state.success_count += 1
    st.session_state.finished = True
    st.session_state.running = False
    st.session_state.grace_spin_available = False
    st.session_state.in_grace_spin = False
    st.session_state.rough_flash_reel = ""
    st.session_state.final_judge_pending = False
    st.session_state.final_judge_rate = 0.0
    st.session_state.final_judge_success = False
    st.session_state.final_judge_push_red = False
    st.session_state.celebration_type = "at"
    st.session_state.celebration_id += 1

    _append_log(message)


def _resolve_hack_and_episode() -> None:
    if not st.session_state.hack_active:
        return

    if st.session_state.rough_success:
        st.session_state.episode_stage = min(4, st.session_state.episode_stage + 1)
        st.session_state.remain_games = DEFAULT_CZ_GAMES
        st.session_state.zero_game_spin_done = False
        _append_log(f"ラフ目停止成功: EP{st.session_state.episode_stage}へ進行 / 11G再セット")
        st.session_state.hack_notice = "ラフ目停止成功 - EP進行!"
        st.session_state.hack_notice_level = "strong"
        st.session_state.celebration_type = "rough"
        st.session_state.celebration_id += 1
        if st.session_state.episode_stage >= 4:
            _clear_game_success(">>> EP4到達 - S.A.C.モード突入")
            return
    else:
        _append_log("ラフ目停止失敗: EP進行なし")
        st.session_state.hack_notice = "ラフ目停止失敗"
        st.session_state.hack_notice_level = "weak"

    st.session_state.hack_active = False
    st.session_state.hack_pattern = ""
    st.session_state.rough_success = False


def _on_game_start(config: SamConfig) -> None:
    st.session_state.celebration_type = ""
    st.session_state.rough_flash_reel = ""
    st.session_state.rough_flash_now = False
    st.session_state.hack_callout = ""
    st.session_state.hack_pattern_rate = 0.0

    st.session_state.in_grace_spin = (
        st.session_state.grace_spin_available and st.session_state.remain_games <= 0
    )

    if st.session_state.in_grace_spin:
        st.session_state.grace_spin_available = False
        st.session_state.hack_active = False
        st.session_state.hack_pending = False
        st.session_state.hack_pattern = ""
        st.session_state.rough_success = False
        st.session_state.consume_game_on_result = False
        _append_log("0G後ラストチャンス1G")
    else:
        st.session_state.hack_active = st.session_state.hack_pending
        st.session_state.hack_pending = False
        st.session_state.hack_pattern = ""
        st.session_state.rough_success = False
        st.session_state.consume_game_on_result = not st.session_state.hack_active
        if st.session_state.hack_active:
            _append_log("回胴HACKチャレンジG: ゲーム数消化なし")

    role = _role_draw()
    st.session_state.pending_role = role
    st.session_state.last_role = role
    st.session_state.last_role_label = ROLE_LABEL.get(role, role)

    forced = None
    if st.session_state.hack_active:
        pattern, success_rate = _pick_hack_pattern()
        st.session_state.hack_pattern = pattern
        st.session_state.hack_pattern_rate = success_rate
        st.session_state.rough_success = random.random() < success_rate
        forced = _forced_symbol_from_pattern(pattern)
        _append_log(f"回胴HACK発生: {pattern}")
        st.session_state.hack_notice = f"HACK発生: {pattern}"
        st.session_state.hack_notice_level = "strong"
        st.session_state.hack_callout = f"!!! {pattern} !!!"
    else:
        st.session_state.hack_notice = "通常ゲーム"
        st.session_state.hack_notice_level = "normal"

    target_reel, target_symbol = (
        _forced_symbol_from_pattern(st.session_state.hack_pattern)
        if st.session_state.hack_active
        else (None, None)
    )
    if st.session_state.hack_active and not st.session_state.rough_success:
        stops = _pick_reel_stops_by_role(
            "miss",
            forced=None,
            avoid_symbols_in_window={"white7", "bar"},
            avoid_symbols_by_reel={target_reel: {target_symbol}} if target_reel is not None else None,
        )
    else:
        stops = _pick_reel_stops_by_role(role, forced)
    if st.session_state.hack_active:
        stops, achieved, flash_reel = _apply_roughme_layout(
            stops,
            st.session_state.hack_pattern,
            st.session_state.rough_success,
        )
        st.session_state.rough_success = achieved
        st.session_state.rough_flash_reel = flash_reel
        if not achieved:
            st.session_state.rough_flash_reel = ""

    st.session_state.reel_stop_positions = stops
    st.session_state.visible_reels = 0
    st.session_state.spin_in_progress = True

    hack_rate = _hack_trigger_rate(role)
    if (
        (not st.session_state.hack_active)
        and (not st.session_state.in_grace_spin)
        and _is_hack_lottery_target(role)
        and random.random() < hack_rate
    ):
        st.session_state.hack_pending = True
        _append_log("次ゲームで回胴HACK抽選クリア")

    if role in {"bell_a", "bell_b", "common_bell", "replay"}:
        st.session_state.sync_rate = min(100.0, st.session_state.sync_rate + config.sync_up_normal)
    elif _is_rare_role(role):
        st.session_state.sync_rate = min(100.0, st.session_state.sync_rate + config.sync_up_rare)
    st.session_state.phase = _phase_from_sync(st.session_state.sync_rate)

    _append_log(f"成立役: {ROLE_LABEL.get(role, role)}")


def _sync_color(sync_rate: float) -> str:
    if sync_rate >= 80:
        return "#ff4d6d"
    if sync_rate >= 50:
        return "#ffb703"
    if sync_rate >= 25:
        return "#8ecae6"
    return "#5d6d7e"


def _reel_marks() -> tuple[str, str, str]:
    centers = []

    for reel_index, stop in enumerate(st.session_state.reel_stop_positions):
        strip = REEL_STRIPS[reel_index]
        centers.append(strip[stop % len(strip)])

    return tuple(centers)


def _phase_badge(phase: str) -> str:
    colors = {
        "STANDBY": "#5d6d7e",
        "TRACE": "#219ebc",
        "HACK": "#fb8500",
        "DIVE": "#ff006e",
    }

    color = colors.get(phase, "#5d6d7e")

    return (
        f"<span style='padding:6px 12px;border-radius:999px;"
        f"background:{color};color:white;font-weight:700;'>{phase}</span>"
    )


def _lamp(active: bool, color: str, label: str) -> str:
    glow = f"0 0 14px {color}" if active else "none"
    opacity = "1" if active else "0.35"

    return (
        "<div style='display:flex;align-items:center;gap:8px;'>"
        f"<span style='display:inline-block;width:12px;height:12px;border-radius:50%;"
        f"background:{color};box-shadow:{glow};opacity:{opacity};'></span>"
        f"<span style='font-size:0.78rem;color:#a9c8ef;letter-spacing:1px;'>{label}</span>"
        "</div>"
    )


def _pick_reel_stops_by_role(
    role: str,
    forced=None,
    avoid_symbols_in_window=None,
    avoid_symbols_by_reel=None,
) -> list[int]:
    def s(reel_idx: int, stop: int, offset: int = 0) -> str:
        strip = REEL_STRIPS[reel_idx]
        return strip[(stop + offset) % len(strip)]

    def is_roughme(stops: list[int]) -> bool:
        _, c, r = stops

        mid_sand_white7 = s(1, c, -1) == "white7" and s(1, c, 1) == "white7"
        mid_sand_bar = s(1, c, -1) == "bar" and s(1, c, 1) == "bar"
        right_mid = s(2, r) in {"white7", "bar"}

        return mid_sand_white7 or mid_sand_bar or right_mid

    def has_nonwinning_diag_bell_or_replay(stops: list[int]) -> bool:
        l, c, r = stops

        diag_down = (s(0, l, -1), s(1, c, 0), s(2, r, 1))
        diag_up = (s(0, l, 1), s(1, c, 0), s(2, r, -1))
        diag_lines = [diag_down, diag_up]

        for line in diag_lines:
            if all(sym == "bell" for sym in line) or all(sym == "replay" for sym in line):
                return True

        return False

    def valid(stops: list[int]) -> bool:
        l, c, r = stops

        left_top_is_suika = s(0, l, -1) == "suika"
        left_bottom_is_cherry = s(0, l, 1) == "cherry"
        left_rare_trigger = left_top_is_suika or left_bottom_is_cherry

        if forced is not None and s(forced[0], stops[forced[0]], 0) != forced[1]:
            return False

        if avoid_symbols_in_window:
            blocked = set(avoid_symbols_in_window)

            for reel_idx, stop in enumerate(stops):
                for off in (-1, 0, 1):
                    if s(reel_idx, stop, off) in blocked:
                        return False

        if avoid_symbols_by_reel:
            for reel_idx, blocked_symbols in avoid_symbols_by_reel.items():
                blocked = set(blocked_symbols)

                for off in (-1, 0, 1):
                    if s(reel_idx, stops[reel_idx], off) in blocked:
                        return False

        if forced is None and is_roughme(stops):
            return False

        if role not in {"weak_cherry", "strong_cherry", "suika", "weak_chance", "strong_chance"} and left_rare_trigger:
            return False

        if role not in {"replay", "bell_a", "bell_b", "common_bell"} and has_nonwinning_diag_bell_or_replay(stops):
            return False

        if role == "replay":
            return s(0, l) == "replay" and s(1, c) == "replay" and s(2, r) == "replay"

        if role in {"bell_a", "bell_b", "common_bell"}:
            return s(0, l) == "bell" and s(1, c) == "bell" and s(2, r) == "bell"

        if role == "weak_cherry":
            return s(0, l, 1) == "cherry" and s(2, r) == "replay"

        if role == "strong_cherry":
            return s(0, l, 1) == "cherry" and s(2, r) in {"red7", "white7", "blue", "bar"}

        if role == "suika":
            return s(0, l, -1) == "suika" and s(1, c, 0) == "suika" and s(2, r, 1) == "suika"

        if role == "weak_chance":
            return s(0, l, -1) == "bell" and s(1, c, 0) == "bell" and s(2, r, -1) == "bell"

        if role == "strong_chance":
            return (
                s(0, l) == "replay"
                and s(1, c) == "replay"
                and s(2, r) in {"red7", "white7", "blue", "bar"}
                and left_rare_trigger
            )

        return s(0, l) in {"blank", "replay", "bell"} and s(2, r) in {"blank", "replay", "bell"}

    for _ in range(1200):
        stops = [
            random.randrange(len(REEL_STRIPS[0])),
            random.randrange(len(REEL_STRIPS[1])),
            random.randrange(len(REEL_STRIPS[2])),
        ]

        if valid(stops):
            return stops

    return [0, 0, 0]


def _symbol_image_uri(symbol: str) -> str:
    path = SYMBOL_IMAGE_FILES.get(symbol)

    if path is None or not path.exists():
        return ""

    encoded = base64.b64encode(path.read_bytes()).decode("ascii")

    return f"data:image/png;base64,{encoded}"


def _symbol_chip(symbol: str, is_center: bool = False) -> str:
    data = SYMBOL_STYLE[symbol]
    img_uri = _symbol_image_uri(symbol)

    border = "2px solid #9fe2ff" if is_center else "1px solid rgba(202, 228, 255, 0.35)"
    glow = "0 0 14px rgba(96, 205, 255, 0.55)" if is_center else "none"

    body = (
        f"<img src='{img_uri}' style='width:100%;height:100%;object-fit:contain;'/>"
        if img_uri
        else f"<span>{data['label']}</span>"
    )

    return (
        "<div style='border-radius:8px;padding:2px;text-align:center;height:54px;"
        f"font-weight:800;letter-spacing:0.6px;border:{border};box-shadow:{glow};"
        f"background:{data['bg']};color:{data['fg']};display:flex;align-items:center;justify-content:center;'>{body}</div>"
    )


def _render_reel_grid() -> str:
    stops = st.session_state.reel_stop_positions
    visible_reels = st.session_state.visible_reels
    columns = []

    for reel_idx, strip in enumerate(REEL_STRIPS):
        if reel_idx < visible_reels:
            sidx = stops[reel_idx] % len(strip)
            top = strip[(sidx - 1) % len(strip)]
            mid = strip[sidx]
            bottom = strip[(sidx + 1) % len(strip)]

            col = (
                "<div style='display:grid;gap:4px;'>"
                f"{_symbol_chip(top)}"
                f"{_symbol_chip(mid, True)}"
                f"{_symbol_chip(bottom)}"
                "</div>"
            )
        else:
            col = (
                "<div style='display:grid;gap:4px;'>"
                "<div style='border-radius:8px;padding:8px 4px;text-align:center;background:#2b3445;color:#7f8da6;'>???</div>"
                "<div style='border-radius:8px;padding:8px 4px;text-align:center;background:#3a4458;color:#90a2c2;border:2px solid #6c8dc0;'>STOP</div>"
                "<div style='border-radius:8px;padding:8px 4px;text-align:center;background:#2b3445;color:#7f8da6;'>???</div>"
                "</div>"
            )

        columns.append(f"<td style='padding:2px 6px;vertical-align:top;'>{col}</td>")

    return (
        "<div style='border:1px solid #40679e;border-radius:12px;padding:8px;background:rgba(9,18,35,0.82);'>"
        "<table style='width:100%;border-collapse:collapse;'><tr>"
        + "".join(columns)
        + "</tr></table></div>"
    )


def start_chance_zone(config: SamConfig) -> None:
    st.session_state.running = True
    st.session_state.finished = False
    st.session_state.success = False
    st.session_state.remain_games = config.total_games
    st.session_state.sync_rate = 0.0
    st.session_state.phase = "STANDBY"
    st.session_state.log = []
    st.session_state.trial_count += 1
    st.session_state.episode_stage = 1
    st.session_state.hack_pending = False
    st.session_state.hack_active = False
    st.session_state.hack_pattern = ""
    st.session_state.rough_success = False
    st.session_state.reel_stop_positions = _pick_reel_stops_by_role("miss")
    st.session_state.last_role = "miss"
    st.session_state.last_role_label = ROLE_LABEL["miss"]
    st.session_state.spin_in_progress = False
    st.session_state.visible_reels = 0
    st.session_state.bet_ready = False
    st.session_state.grace_spin_available = False
    st.session_state.in_grace_spin = False
    st.session_state.final_judge_pending = False
    st.session_state.final_judge_rate = 0.0
    st.session_state.final_judge_success = False
    st.session_state.final_judge_push_red = False
    st.session_state.zero_game_spin_done = False

    _append_log("S.A.M.開始 - 公安9課、作戦開始")


def press_max_bet() -> None:
    if (
        not st.session_state.running
        or st.session_state.finished
        or st.session_state.spin_in_progress
        or st.session_state.final_judge_pending
    ):
        return

    st.session_state.bet_ready = True
    _append_log("MAX BET")
    st.rerun()


def pull_lever(config: SamConfig) -> None:
    if (
        not st.session_state.running
        or st.session_state.finished
        or st.session_state.spin_in_progress
        or not st.session_state.bet_ready
        or st.session_state.final_judge_pending
    ):
        return

    _on_game_start(config)
    _append_log("レバーON")
    st.rerun()


def stop_reel(config: SamConfig, reel_index: int) -> None:
    if not st.session_state.spin_in_progress or st.session_state.finished:
        return

    if st.session_state.visible_reels != reel_index:
        return

    reel_key = ["left", "center", "right"][reel_index]

    if (
        st.session_state.hack_active
        and st.session_state.rough_success
        and st.session_state.rough_flash_reel == reel_key
    ):
        st.session_state.rough_flash_now = True

    reel_names = ["左", "中", "右"]
    _append_log(f"{reel_names[reel_index]}リール停止")

    st.session_state.visible_reels += 1

    if st.session_state.visible_reels >= 3:
        st.session_state.spin_in_progress = False
        st.session_state.bet_ready = False

        if st.session_state.consume_game_on_result and st.session_state.remain_games > 0:
            st.session_state.remain_games -= 1

        st.session_state.consume_game_on_result = False

        _resolve_hack_and_episode()

        if st.session_state.running:
            if st.session_state.in_grace_spin and st.session_state.remain_games <= 0:
                if _is_rare_role(st.session_state.last_role):
                    _clear_game_success(">>> ラストチャンス成功 - レア役成立でS.A.C.モード突入")
                else:
                    st.session_state.finished = True
                    st.session_state.running = False
                    _append_log(">>> ラストチャンス失敗 - 作戦終了")

                st.session_state.in_grace_spin = False

            elif st.session_state.remain_games <= 0:
                if not st.session_state.zero_game_spin_done:
                    st.session_state.zero_game_spin_done = True
                    _append_log(">>> 0G到達 - 運命の1Gへ")
                else:
                    st.session_state.final_judge_pending = True
                    st.session_state.final_judge_rate = _final_judge_rate(st.session_state.episode_stage)
                    st.session_state.final_judge_success = random.random() < st.session_state.final_judge_rate
                    st.session_state.final_judge_push_red = (
                        st.session_state.final_judge_success and random.random() < 0.20
                    )
                    _append_log(
                        f">>> 最終ジャッジ発生: 期待度 {st.session_state.final_judge_rate * 100:.1f}% / 押せ!!!"
                    )

    st.rerun()


def _expected_action() -> str:
    if not st.session_state.running or st.session_state.finished:
        return "none"

    if st.session_state.final_judge_pending:
        return "none"

    if st.session_state.spin_in_progress:
        if st.session_state.visible_reels == 0:
            return "stop_left"
        if st.session_state.visible_reels == 1:
            return "stop_center"
        if st.session_state.visible_reels == 2:
            return "stop_right"

    if st.session_state.bet_ready:
        return "lever"

    return "max_bet"


def execute_expected_action(config: SamConfig) -> None:
    action = _expected_action()

    if action == "max_bet":
        press_max_bet()
    elif action == "lever":
        pull_lever(config)
    elif action == "stop_left":
        stop_reel(config, 0)
    elif action == "stop_center":
        stop_reel(config, 1)
    elif action == "stop_right":
        stop_reel(config, 2)


def resolve_final_judge_button() -> None:
    if not st.session_state.final_judge_pending or not st.session_state.running:
        return

    st.session_state.final_judge_pending = False

    if st.session_state.final_judge_success:
        _clear_game_success(">>> 最終ジャッジ成功 - S.A.C.モード突入")
    else:
        st.session_state.grace_spin_available = True
        _append_log(">>> 最終ジャッジ失敗 - ラストチャンスへ")

    st.session_state.final_judge_rate = 0.0
    st.session_state.final_judge_success = False
    st.session_state.final_judge_push_red = False

    st.rerun()