"""matplotlib charts for backtest results (used by both the CLI and the PyQt6 GUI)."""
import matplotlib
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.font_manager as fm  # noqa: E402
import numpy as np  # noqa: E402

GROUP_COLORS = {"사용자": "#d62728", "보수": "#1f77b4", "중도": "#2ca02c", "공격": "#ff7f0e", "벤치마크": "#7f7f7f", "사용자 정의": "#9467bd"}


def set_korean_font():
    """Use a Hangul-capable font if one is installed (macOS: AppleGothic)."""
    available = {f.name for f in fm.fontManager.ttflist}
    for name in ("AppleGothic", "Apple SD Gothic Neo", "NanumGothic", "Malgun Gothic"):
        if name in available:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False


set_korean_font()


def _label(r):
    return f"{r.id} {r.name}"


def plot_equity(results, ax=None, selected=None):
    """Portfolio value over time, indexed to 100 at start (log scale)."""
    results = {k: v for k, v in results.items() if v.status == "ok"}
    fig = None
    if ax is None:
        fig, ax = plt.subplots(figsize=(11, 6))
    for rid, r in results.items():
        if selected and rid not in selected:
            continue
        idx = r.value / r.value.iloc[0] * 100
        style = {"linewidth": 2.6 if rid == "S00" else 1.2, "linestyle": "--" if rid == "BM" else "-"}
        ax.plot(idx.index, idx.values, label=_label(r), color=GROUP_COLORS.get(r.group, "#9467bd"), **style)
    ax.set_yscale("log")
    ax.set_title("시나리오별 자산 추이 (시작=100, 로그 축)")
    ax.set_ylabel("지수 (로그)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper left", ncol=2)
    if fig is not None:
        fig.tight_layout()
    return ax.figure


def plot_drawdown(results, ax=None, selected=None):
    results = {k: v for k, v in results.items() if v.status == "ok"}
    fig = None
    if ax is None:
        fig, ax = plt.subplots(figsize=(11, 5))
    for rid, r in results.items():
        if selected and rid not in selected:
            continue
        dd = r.value / r.value.cummax() - 1
        style = {"linewidth": 2.2 if rid == "S00" else 1.0, "linestyle": "--" if rid == "BM" else "-"}
        ax.plot(dd.index, dd.values * 100, label=_label(r), color=GROUP_COLORS.get(r.group, "#9467bd"), **style)
    ax.set_title("드로다운 (고점 대비 하락률, %)")
    ax.set_ylabel("%")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower left", ncol=2)
    if fig is not None:
        fig.tight_layout()
    return ax.figure


def plot_risk_return(results, ax=None):
    results = {k: v for k, v in results.items() if v.status == "ok"}
    fig = None
    if ax is None:
        fig, ax = plt.subplots(figsize=(9, 6))
    for rid, r in results.items():
        x = r.metrics["연간 변동성"] * 100
        y = r.metrics["CAGR"] * 100
        ax.scatter(x, y, s=120 if rid == "S00" else 70, color=GROUP_COLORS.get(r.group, "#9467bd"), edgecolor="black", zorder=3)
        ax.annotate(rid, (x, y), textcoords="offset points", xytext=(6, 4), fontsize=9)
    ax.set_xlabel("연간 변동성 (%)")
    ax.set_ylabel("CAGR (%)")
    ax.set_title("위험 대비 수익 (CAGR vs 변동성)")
    ax.grid(alpha=0.3)
    handles = [plt.Line2D([], [], marker="o", linestyle="", color=c, label=g) for g, c in GROUP_COLORS.items()]
    ax.legend(handles=handles, fontsize=9)
    if fig is not None:
        fig.tight_layout()
    return ax.figure


def plot_annual_bars(results, ax=None):
    """Calendar-year returns, grouped by scenario (one bar series each)."""
    results = {k: v for k, v in results.items() if v.status == "ok"}
    fig = None
    if ax is None:
        fig, ax = plt.subplots(figsize=(12, 6))
    ids = list(results)
    years = sorted(set().union(*[set(r.annual.index) for r in results.values()]))
    width = 0.8 / len(ids)
    x = np.arange(len(years))
    for i, rid in enumerate(ids):
        r = results[rid]
        vals = [r.annual.get(y, np.nan) * 100 for y in years]
        ax.bar(x + i * width - 0.4 + width / 2, vals, width=width, label=_label(r), color=GROUP_COLORS.get(r.group, "#9467bd"))
    ax.set_xticks(x)
    ax.set_xticklabels([str(y) for y in years], rotation=60, fontsize=8)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("연간 수익률 (%)")
    ax.set_title("연도별 수익률")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=7, ncol=3)
    if fig is not None:
        fig.tight_layout()
    return ax.figure


def plot_horizon_heatmap(by_horizon, ax=None):
    """CAGR per scenario (rows) and investment horizon (columns); blank = not available."""
    fig = None
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 7))
    years = sorted(by_horizon)
    ids = [k for k in by_horizon[years[-1]] if k != "BM"]
    ids = ["BM"] + ids if "BM" in by_horizon[years[-1]] else ids
    grid = np.full((len(ids), len(years)), np.nan)
    for j, y in enumerate(years):
        for i, rid in enumerate(ids):
            r = by_horizon[y].get(rid)
            if r is not None and r.status == "ok":
                grid[i, j] = r.metrics["CAGR"] * 100
    im = ax.imshow(grid, cmap="RdYlGn", aspect="auto", vmin=-10, vmax=30)
    ax.set_xticks(range(len(years)))
    ax.set_xticklabels([f"{y}년" for y in years])
    labels = []
    for rid in ids:
        name = by_horizon[years[-1]][rid].name if rid in by_horizon[years[-1]] else rid
        labels.append(f"{rid} {name}")
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels(labels, fontsize=8)
    for i in range(len(ids)):
        for j in range(len(years)):
            txt = "n/a" if np.isnan(grid[i, j]) else f"{grid[i, j]:.1f}%"
            ax.text(j, i, txt, ha="center", va="center", fontsize=8)
    ax.set_title("투자기간별 연평균 수익률 CAGR (%)")
    if fig is not None:
        fig.colorbar(im, ax=ax, shrink=0.8)
        fig.tight_layout()
    return ax.figure


def save_all(results, out_dir):
    """Write the four standard charts as PNG files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, fn in [("equity_curves.png", plot_equity), ("drawdown.png", plot_drawdown),
                     ("risk_return.png", plot_risk_return), ("annual_returns.png", plot_annual_bars)]:
        fig = fn(results)
        path = out_dir / name
        fig.savefig(path, dpi=130)
        plt.close(fig)
        paths.append(path)
    return paths
