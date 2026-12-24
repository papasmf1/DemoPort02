"""Scenario definitions, proxies and global settings for the portfolio backtest.

Weights are percentages of the total initial capital. "CASH" is uninvested money
that earns CASH_RETURN (0% by default, i.e. no interest).
"""

INITIAL_CAPITAL_KRW = 120_000_000  # 1.2억 원 = 2000만×4 + 1000만×3 + 현금 1000만 (FX not modelled)
CASH_RETURN = 0.0                  # annual return on cash
START_DATE = "2010-06-29"          # TSLA inception: first date where every user-portfolio holding has data
END_DATE = "2026-12-22"            # last trading day available in data/

# Holdings that have no price history (or history starts later than START_DATE).
# Each entry: ticker -> (proxy ticker, date before which the proxy's returns are used).
# Proxy returns are chained so the series stays continuous.
PROXIES = {
    "JPEQ": ("SPY", None),        # yfinance has no price data for JPEQ; SPY used for the whole period
    "ARKX": ("QQQ", "2021-03-30"),  # space ETF; SpaceX is private, so ARKX is the stand-in
    "BOTZ": ("QQQ", "2016-09-13"),  # AI/robotics ETF; Anthropic is private, so BOTZ is the stand-in
    "SCHD": ("VYM", "2011-10-20"),  # SCHD inception 2011-10-20; VYM (similar dividend ETF) before that
}

# Labels shown to the user for proxied holdings.
DISPLAY_NAMES = {
    "QQQ": "QQQ (나스닥100)",
    "SCHD": "SCHD (배당 성장)",
    "QLD": "QLD (나스닥100 2배)",
    "JPEQ": "JPEQ (미국 대형주 분산, SPY 대리)",
    "TSLA": "테슬라 (TSLA)",
    "SPACEX": "스페이스X (비상장, ARKX 대리)",
    "ANTHROPIC": "엔트로픽 (비상장, BOTZ 대리)",
    "CASH": "현금",
    "SPY": "SPY (S&P500)",
}

# Ticker actually used for each holding in data lookups.
HOLDING_TICKERS = {
    "SPACEX": "ARKX",
    "ANTHROPIC": "BOTZ",
}

SCENARIOS = [
    {
        "id": "S00",
        "name": "사용자 포트폴리오",
        "group": "사용자",
        "rebalance": "none",
        "description": "QQQ·SCHD·QLD·JPEQ 각 2000만원, 테슬라·스페이스X·엔트로픽 각 1000만원, 현금 1000만원 (총 1.2억원). 매수 후 보유(리밸런싱 없음).",
        "weights": {"QQQ": 2000/12000*100, "SCHD": 2000/12000*100, "QLD": 2000/12000*100, "JPEQ": 2000/12000*100,
                    "TSLA": 1000/12000*100, "SPACEX": 1000/12000*100, "ANTHROPIC": 1000/12000*100, "CASH": 1000/12000*100},
    },
    {
        "id": "C1", "name": "보수 A: 채권 중심 + 금", "group": "보수", "rebalance": "annual",
        "description": "채권 50%, 미국 전체 주식 30%, 금 10%, 현금 10%. 연 1회 리밸런싱.",
        "weights": {"BND": 50, "VTI": 30, "GLD": 10, "CASH": 10},
    },
    {
        "id": "C2", "name": "보수 B: 배당 + 중기 국채", "group": "보수", "rebalance": "annual",
        "description": "SCHD 30%, 중기 국채(IEF) 30%, 채권(BND) 30%, 금 10%. 연 1회 리밸런싱.",
        "weights": {"SCHD": 30, "IEF": 30, "BND": 30, "GLD": 10},
    },
    {
        "id": "C3", "name": "보수 C: 배당 + 장기 국채 + 현금", "group": "보수", "rebalance": "annual",
        "description": "VYM 25%, 채권(BND) 45%, 장기 국채(TLT) 10%, 현금 20%. 연 1회 리밸런싱.",
        "weights": {"VYM": 25, "BND": 45, "TLT": 10, "CASH": 20},
    },
    {
        "id": "M1", "name": "중도 A: 전체시장 + 채권", "group": "중도", "rebalance": "annual",
        "description": "미국 전체 주식(VTI) 50%, 채권(BND) 30%, 금 10%, 배당(SCHD) 10%. 연 1회 리밸런싱.",
        "weights": {"VTI": 50, "BND": 30, "GLD": 10, "SCHD": 10},
    },
    {
        "id": "M2", "name": "중도 B: 대형주 + 나스닥 + 채권", "group": "중도", "rebalance": "annual",
        "description": "SPY 30%, QQQ 30%, 채권(BND) 25%, 금 15%. 연 1회 리밸런싱.",
        "weights": {"SPY": 30, "QQQ": 30, "BND": 25, "GLD": 15},
    },
    {
        "id": "M3", "name": "중도 C: 전체시장 + 배당 + 나스닥", "group": "중도", "rebalance": "annual",
        "description": "VTI 40%, QQQ 20%, SCHD 20%, 채권(BND) 20%. 연 1회 리밸런싱.",
        "weights": {"VTI": 40, "QQQ": 20, "SCHD": 20, "BND": 20},
    },
    {
        "id": "A1", "name": "공격 A: 나스닥 2배 중심", "group": "공격", "rebalance": "annual",
        "description": "QQQ 40%, QLD(2배) 30%, SPY 30%. 연 1회 리밸런싱.",
        "weights": {"QQQ": 40, "QLD": 30, "SPY": 30},
    },
    {
        "id": "A2", "name": "공격 B: 테슬라·엔비디아 포함", "group": "공격", "rebalance": "annual",
        "description": "QQQ 30%, QLD 30%, 테슬라 20%, 엔비디아 20%. 연 1회 리밸런싱.",
        "weights": {"QQQ": 30, "QLD": 30, "TSLA": 20, "NVDA": 20},
    },
    {
        "id": "A3", "name": "공격 C: 테마 집중 (기술·AI·우주)", "group": "공격", "rebalance": "annual",
        "description": "QLD 25%, 기술주(XLK) 25%, 우주(ARKX) 25%, AI·로봇(BOTZ) 25%. 연 1회 리밸런싱.",
        "weights": {"QLD": 25, "XLK": 25, "ARKX": 25, "BOTZ": 25},
    },
]

BENCHMARK = "SPY"
REBALANCE_OPTIONS = {"none": "리밸런싱 없음", "annual": "연 1회", "quarterly": "분기별", "monthly": "매월"}
