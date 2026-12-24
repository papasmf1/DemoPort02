"""Scenario definitions, proxies, universe and global settings for the portfolio backtest.

Weights are percentages of the total initial capital. "CASH" is uninvested money
that earns CASH_RETURN (0% by default, i.e. no interest).
"""

INITIAL_CAPITAL_KRW = 120_000_000  # 1.2억 원 = 2000만×4 + 1000만×3 + 현금 1000만 (FX not modelled)
CASH_RETURN = 0.0                  # annual return on cash
END_DATE = "2026-12-22"            # last trading day available in data/

# Investment horizons (years back from END_DATE).
HORIZONS_YEARS = [1, 2, 5, 10, 20, 30]

# Pre-inception proxies: data ticker -> (source, until).
#   source: another data ticker, "BOND:<duration>" (synthetic bond from the 10y yield, ^TNX),
#           "LEV2:<ticker>" (2x daily leverage of a ticker), or "GC" (gold futures).
#   Returns come from the source before `until` (the instrument's inception) and from the
#   instrument itself afterwards. until=None: the source is used for the whole period.
PROXIES = {
    # equity
    "JPEQ": ("SPY", None),              # no yfinance price data for JPEQ at all
    "QQQ": ("IXIC", "1999-03-10"),      # Nasdaq Composite before QQQ launched
    "QQQM": ("QQQ", "2020-10-13"),
    "QLD": ("LEV2:QQQ", "2006-06-21"),  # synthetic 2x QQQ before QLD launched
    "DIA": ("SPY", "1998-01-20"),
    "IWM": ("SPY", "2000-05-26"),
    "VOO": ("SPY", "2010-09-09"),
    "VTI": ("SPY", "2001-06-15"),
    "VIG": ("SPY", "2006-05-02"),
    "DGRO": ("VIG", "2014-06-12"),
    "SCHD": ("VYM", "2011-10-20"),
    "VYM": ("SPY", "2006-11-16"),
    "SPYG": ("SPY", "2000-10-02"),
    "VUG": ("SPYG", "2004-01-30"),
    "XLK": ("SPY", "1998-12-22"), "XLF": ("SPY", "1998-12-22"), "XLE": ("SPY", "1998-12-22"),
    "XLV": ("SPY", "1998-12-22"), "XLY": ("SPY", "1998-12-22"), "XLP": ("SPY", "1998-12-22"),
    "XLI": ("SPY", "1998-12-22"), "XLU": ("SPY", "1998-12-22"), "XLB": ("SPY", "1998-12-22"),
    "EFA": ("SPY", "2001-08-27"),
    "EEM": ("EFA", "2003-04-14"),
    "VNQ": ("SPY", "2004-09-29"),
    "ARKX": ("QQQ", "2021-03-30"),      # SpaceX (private) stand-in
    "BOTZ": ("QQQ", "2016-09-13"),      # Anthropic (private) stand-in
    "NVDA": ("IXIC", "1999-01-22"),
    "AMZN": ("IXIC", "1997-05-15"),
    "GOOGL": ("IXIC", "2004-08-19"),
    "META": ("IXIC", "2012-05-18"),
    "TSLA": ("QQQ", "2010-06-29"),      # pre-IPO history is NOT real: QQQ stand-in before 2010
    "BRK-B": ("SPY", "1996-05-09"),
    # bonds, cash-like, gold
    "AGG": ("BOND:5", "2003-09-29"),
    "BND": ("AGG", "2007-04-10"),
    "TLT": ("BOND:17", "2002-07-30"),
    "IEF": ("BOND:7.5", "2002-07-30"),
    "SHY": ("BOND:1.9", "2002-07-30"),
    "TIP": ("BOND:6", "2003-12-05"),
    "LQD": ("BOND:8", "2002-07-30"),
    "VGIT": ("IEF", "2009-11-23"),
    "BIL": ("SHY", "2007-05-30"),
    "SGOV": ("BIL", "2020-06-01"),
    "GLD": ("GC", "2004-11-18"),
    "IAU": ("GC", "2005-01-28"),
}

# Display names (data tickers -> label).
DISPLAY_NAMES = {
    "QQQ": "QQQ 나스닥100", "SCHD": "SCHD 배당성장", "QLD": "QLD 나스닥100 2배",
    "JPEQ": "JPEQ 미국 대형주 분산 (SPY 대리)", "TSLA": "테슬라 TSLA",
    "ARKX": "스페이스X (비상장, ARKX 대리)", "BOTZ": "엔트로픽 (비상장, BOTZ 대리)",
    "CASH": "현금", "SPY": "SPY S&P500", "VTI": "VTI 미국 전체", "BND": "BND 미국 종합채권",
    "GLD": "GLD 금", "IAU": "IAU 금", "SHY": "SHY 단기국채 1-3년", "BIL": "BIL 초단기 국채",
    "TLT": "TLT 장기국채 20년+", "IEF": "IEF 중기국채 7-10년", "TIP": "TIP 물가연동채",
    "LQD": "LQD 투자등급 회사채", "VIG": "VIG 배당성장", "VYM": "VYM 고배당",
    "IWM": "IWM 소형주", "VUG": "VUG 성장주", "DIA": "DIA 다우30", "XLK": "XLK 기술주",
    "NVDA": "엔비디아", "AGG": "AGG 미국 종합채권",
}

# Holdings offered in the custom-portfolio editor (data ticker -> label).
UNIVERSE = {t: DISPLAY_NAMES.get(t, t) for t in [
    "SPY", "VOO", "VTI", "QQQ", "QQQM", "DIA", "IWM", "VIG", "DGRO", "SCHD", "VYM", "SPYG", "VUG",
    "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "EFA", "EEM", "VNQ", "QLD",
    "ARKX", "BOTZ", "TSLA", "NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "META",
    "BND", "AGG", "TLT", "IEF", "SHY", "TIP", "LQD", "VGIT", "BIL", "SGOV", "GLD", "IAU",
]}

SCENARIOS = [
    {
        "id": "S00", "name": "사용자 포트폴리오", "group": "사용자", "rebalance": "none",
        "description": "QQQ·SCHD·QLD·JPEQ 각 2000만원, 테슬라·스페이스X·엔트로픽 각 1000만원, 현금 1000만원 (총 1.2억원). 매수 후 보유(리밸런싱 없음).",
        "weights": {"QQQ": 2000/12000*100, "SCHD": 2000/12000*100, "QLD": 2000/12000*100, "JPEQ": 2000/12000*100,
                    "TSLA": 1000/12000*100, "ARKX": 1000/12000*100, "BOTZ": 1000/12000*100, "CASH": 1000/12000*100},
    },
    {"id": "C1", "name": "보수 A: 채권 중심 + 금", "group": "보수", "rebalance": "annual",
     "description": "채권 50%, 미국 전체 주식 30%, 금 10%, 현금 10%. 연 1회 리밸런싱.",
     "weights": {"BND": 50, "VTI": 30, "GLD": 10, "CASH": 10}},
    {"id": "C2", "name": "보수 B: 배당 + 중기 국채", "group": "보수", "rebalance": "annual",
     "description": "SCHD 30%, 중기 국채(IEF) 30%, 채권(BND) 30%, 금 10%. 연 1회 리밸런싱.",
     "weights": {"SCHD": 30, "IEF": 30, "BND": 30, "GLD": 10}},
    {"id": "C3", "name": "보수 C: 배당 + 장기 국채 + 현금", "group": "보수", "rebalance": "annual",
     "description": "VYM 25%, 채권(BND) 45%, 장기 국채(TLT) 10%, 현금 20%. 연 1회 리밸런싱.",
     "weights": {"VYM": 25, "BND": 45, "TLT": 10, "CASH": 20}},
    {"id": "C4", "name": "보수 D: 단기국채 + 금 + 물가채", "group": "보수", "rebalance": "annual",
     "description": "단기국채(SHY) 40%, 금(IAU) 30%, 물가연동채(TIP) 20%, 초단기 국채(BIL) 10%. 연 1회 리밸런싱.",
     "weights": {"SHY": 40, "IAU": 30, "TIP": 20, "BIL": 10}},
    {"id": "M1", "name": "중도 A: 전체시장 + 채권", "group": "중도", "rebalance": "annual",
     "description": "미국 전체 주식(VTI) 50%, 채권(BND) 30%, 금 10%, 배당(SCHD) 10%. 연 1회 리밸런싱.",
     "weights": {"VTI": 50, "BND": 30, "GLD": 10, "SCHD": 10}},
    {"id": "M2", "name": "중도 B: 대형주 + 나스닥 + 채권", "group": "중도", "rebalance": "annual",
     "description": "SPY 30%, QQQ 30%, 채권(BND) 25%, 금 15%. 연 1회 리밸런싱.",
     "weights": {"SPY": 30, "QQQ": 30, "BND": 25, "GLD": 15}},
    {"id": "M3", "name": "중도 C: 전체시장 + 배당 + 나스닥", "group": "중도", "rebalance": "annual",
     "description": "VTI 40%, QQQ 20%, SCHD 20%, 채권(BND) 20%. 연 1회 리밸런싱.",
     "weights": {"VTI": 40, "QQQ": 20, "SCHD": 20, "BND": 20}},
    {"id": "M4", "name": "중도 D: 배당성장 + 회사채 + 대형주", "group": "중도", "rebalance": "annual",
     "description": "SPY 40%, 배당성장(VIG) 30%, 투자등급 회사채(LQD) 30%. 연 1회 리밸런싱.",
     "weights": {"SPY": 40, "VIG": 30, "LQD": 30}},
    {"id": "A1", "name": "공격 A: 나스닥 2배 중심", "group": "공격", "rebalance": "annual",
     "description": "QQQ 40%, QLD(2배) 30%, SPY 30%. 연 1회 리밸런싱.",
     "weights": {"QQQ": 40, "QLD": 30, "SPY": 30}},
    {"id": "A2", "name": "공격 B: 테슬라·엔비디아 포함", "group": "공격", "rebalance": "annual",
     "description": "QQQ 30%, QLD 30%, 테슬라 20%, 엔비디아 20%. 연 1회 리밸런싱.",
     "weights": {"QQQ": 30, "QLD": 30, "TSLA": 20, "NVDA": 20}},
    {"id": "A3", "name": "공격 C: 테마 집중 (기술·AI·우주)", "group": "공격", "rebalance": "annual",
     "description": "QLD 25%, 기술주(XLK) 25%, 우주(ARKX) 25%, AI·로봇(BOTZ) 25%. 연 1회 리밸런싱.",
     "weights": {"QLD": 25, "XLK": 25, "ARKX": 25, "BOTZ": 25}},
    {"id": "A4", "name": "공격 D: 소형주·성장주 + 2배", "group": "공격", "rebalance": "annual",
     "description": "소형주(IWM) 30%, 성장주(VUG) 40%, QLD(2배) 30%. 연 1회 리밸런싱.",
     "weights": {"IWM": 30, "VUG": 40, "QLD": 30}},
]

BENCHMARK = "SPY"
REBALANCE_OPTIONS = {"none": "리밸런싱 없음", "annual": "연 1회", "quarterly": "분기별", "monthly": "매월"}
