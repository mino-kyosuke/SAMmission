"""共有スタイル（app.py / ルール画面で使用）"""

SAM_APP_CSS = """
    <style>
    .stApp {
        background: radial-gradient(circle at top, #1b1e25 0%, #0f1116 60%, #08090c 100%);
        color: #f2f7ff;
    }
    .cabinet {
        border: 2px solid #9ea7b3;
        border-radius: 22px;
        padding: 18px;
        background: linear-gradient(180deg, #d8dce2 0%, #aab1bc 25%, #20242c 26%, #12151c 100%);
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45), inset 0 0 30px rgba(255, 255, 255, 0.08);
        margin-bottom: 10px;
    }
    .hud-title {
        font-size: 1.2rem;
        font-weight: 800;
        letter-spacing: 1.8px;
        color: #0f172a;
        margin-bottom: 8px;
        text-transform: uppercase;
        text-shadow: 0 1px 0 rgba(255, 255, 255, 0.35);
    }
    .machine-panel {
        border: 1px solid #5b6270;
        border-radius: 14px;
        padding: 14px;
        background: linear-gradient(180deg, rgba(8, 14, 26, 0.96), rgba(8, 10, 18, 0.96));
        box-shadow: inset 0 0 18px rgba(90, 189, 255, 0.18);
        margin-bottom: 12px;
        position: relative;
        overflow: hidden;
    }
    .scanner {
        height: 6px;
        border-radius: 999px;
        margin: 8px 0 12px;
        background: linear-gradient(90deg, transparent 0%, rgba(116, 208, 255, 0.9) 30%, rgba(255, 78, 141, 0.9) 70%, transparent 100%);
        animation: scan 2.8s linear infinite;
    }
    @keyframes scan {
        0% { transform: translateX(-20%); opacity: 0.4; }
        50% { transform: translateX(10%); opacity: 1; }
        100% { transform: translateX(35%); opacity: 0.4; }
    }
    .log-box {
        border: 1px solid #34588d;
        border-radius: 12px;
        padding: 10px 14px;
        background: rgba(7, 15, 30, 0.85);
        max-height: 340px;
        overflow-y: auto;
    }
    .machine-ref {
        border: 1px solid #616975;
        border-radius: 12px;
        padding: 6px;
        background: #0f1218;
        margin-bottom: 10px;
    }
    .button-strip {
        margin-top: 8px;
        border: 1px solid #6a7280;
        border-radius: 999px;
        background: linear-gradient(180deg, #2e3440, #141821);
        padding: 8px 12px;
        display: flex;
        justify-content: center;
        gap: 14px;
    }
    .button-lamp {
        width: 18px;
        height: 18px;
        border-radius: 50%;
        background: #ff4d4f;
        box-shadow: 0 0 12px rgba(255, 77, 79, 0.75);
    }
    .celebrate-banner {
        margin: 10px 0;
        padding: 12px 14px;
        border-radius: 10px;
        font-weight: 900;
        text-align: center;
        letter-spacing: 1px;
        color: #fff;
        background: linear-gradient(90deg, #ff006e, #ffbe0b, #3a86ff);
        background-size: 200% 100%;
        animation: blink 0.6s steps(2, start) infinite, slide 1.8s linear infinite;
        box-shadow: 0 0 24px rgba(255, 0, 110, 0.7);
    }
    .se-burst {
        margin: 4px 0 10px;
        text-align: center;
        font-size: 1.25rem;
        font-weight: 900;
        color: #ffd166;
        text-shadow: 0 0 14px rgba(255, 209, 102, 0.9), 0 0 24px rgba(255, 64, 129, 0.8);
        animation: sePulse 0.45s ease-in-out infinite alternate;
    }
    .hack-callout {
        margin: 6px 0 12px;
        padding: 10px 12px;
        text-align: center;
        font-size: 1.55rem;
        font-weight: 900;
        color: #fff;
        border-radius: 12px;
        background: linear-gradient(90deg, #ff006e, #fb5607, #ffbe0b);
        box-shadow: 0 0 22px rgba(255, 0, 110, 0.85);
        animation: hackHot 0.5s steps(2, start) infinite;
    }
    @keyframes hackHot {
        from { transform: scale(1.0); opacity: 0.86; }
        to { transform: scale(1.03); opacity: 1; }
    }
    .flash-overlay {
        position: absolute;
        inset: 0;
        pointer-events: none;
        background: radial-gradient(circle at center, rgba(255,255,255,0.95) 0%, rgba(255,255,255,0.45) 35%, rgba(255,255,255,0.0) 80%);
        mix-blend-mode: screen;
        animation: flashPulse 0.35s ease-out;
    }
    .judge-overlay {
        position: absolute;
        inset: 0;
        background: rgba(0, 0, 0, 0.72);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 8;
        pointer-events: auto;
    }
    .judge-card {
        width: min(520px, 88%);
        border-radius: 14px;
        padding: 16px 14px;
        border: 1px solid #9aa4b6;
        background: linear-gradient(180deg, #141a24, #0b0f17);
        box-shadow: 0 0 20px rgba(255, 255, 255, 0.15);
        text-align: center;
    }
    .push-text {
        font-size: 2.2rem;
        font-weight: 900;
        letter-spacing: 2px;
        color: #ffffff;
        text-shadow: 0 0 14px rgba(255, 255, 255, 0.6);
        animation: pushPulse 0.45s ease-in-out infinite alternate;
        margin-bottom: 10px;
    }
    .push-text.red {
        color: #ff3b3b;
        text-shadow: 0 0 16px rgba(255, 59, 59, 0.95), 0 0 28px rgba(255, 59, 59, 0.75);
    }
    @keyframes pushPulse {
        from { transform: scale(1.0); opacity: 0.80; }
        to { transform: scale(1.06); opacity: 1.0; }
    }
    @keyframes flashPulse {
        0% { opacity: 0; }
        20% { opacity: 1; }
        100% { opacity: 0; }
    }
    @keyframes blink {
        to { opacity: 0.55; }
    }
    @keyframes slide {
        from { background-position: 0% 0%; }
        to { background-position: 100% 0%; }
    }
    @keyframes sePulse {
        from { transform: scale(1.0); opacity: 0.75; }
        to { transform: scale(1.06); opacity: 1.0; }
    }
    </style>
"""
