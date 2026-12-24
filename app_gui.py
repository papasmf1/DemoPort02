"""PyQt6 GUI for the portfolio backtest.

Run from the project root:
    .venv/bin/python app_gui.py
"""
import os
import sys

os.environ.setdefault("QT_API", "pyqt6")

import matplotlib  # noqa: E402

matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from PyQt6.QtCore import QDate, Qt  # noqa: E402
from PyQt6.QtWidgets import (  # noqa: E402
    QApplication, QCheckBox, QDateEdit, QDoubleSpinBox, QGridLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QMainWindow, QMessageBox, QPushButton, QSizePolicy, QTableWidget,
    QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from portfolio import charts  # noqa: E402
from portfolio.config import END_DATE, INITIAL_CAPITAL_KRW, SCENARIOS, START_DATE  # noqa: E402
from portfolio.engine import run_scenarios  # noqa: E402

PCT_KEYS = {"총수익률", "CAGR", "연간 변동성", "최대낙폭(MDD)", "최고 연도", "최악 연도"}


def fmt(key, value):
    if isinstance(value, str):
        return value
    if key in PCT_KEYS:
        return f"{value * 100:,.2f}%"
    if key == "최종 자산(원)":
        return f"{value:,.0f}원"
    if key == "기간(년)":
        return f"{value:.1f}"
    if key in ("샤프지수", "칼마비율"):
        return f"{value:.2f}"
    return str(value)


class ChartTab(QWidget):
    """A matplotlib figure with the standard navigation toolbar."""

    def __init__(self, size=(10, 5.5)):
        super().__init__()
        self.figure = Figure(figsize=size)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        layout = QVBoxLayout(self)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)

    def redraw(self, draw_fn):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        draw_fn(ax)
        self.figure.tight_layout()
        self.canvas.draw_idle()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("포트폴리오 백테스트 (PyQt6)")
        self.resize(1400, 860)
        self.results = {}

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.addWidget(self._build_side_panel(), 0)
        root.addWidget(self._build_tabs(), 1)

        self.statusBar().showMessage("시나리오를 고르고 '실행'을 누르세요.")
        self.run_backtest()

    # ----- layout -------------------------------------------------------
    def _build_side_panel(self):
        panel = QWidget()
        panel.setFixedWidth(340)
        layout = QVBoxLayout(panel)

        box = QGroupBox("시나리오 (10개)")
        box_layout = QVBoxLayout(box)
        self.checks = {}
        for sc in SCENARIOS:
            cb = QCheckBox(f"{sc['id']}  {sc['name']}")
            cb.setChecked(True)
            cb.setToolTip(sc["description"])
            self.checks[sc["id"]] = cb
            box_layout.addWidget(cb)
        btns = QHBoxLayout()
        all_btn = QPushButton("전체 선택")
        none_btn = QPushButton("전체 해제")
        all_btn.clicked.connect(lambda: self._set_all(True))
        none_btn.clicked.connect(lambda: self._set_all(False))
        btns.addWidget(all_btn)
        btns.addWidget(none_btn)
        box_layout.addLayout(btns)
        layout.addWidget(box)

        cond = QGroupBox("실행 조건")
        grid = QGridLayout(cond)
        self.start_edit = QDateEdit(QDate.fromString(START_DATE, "yyyy-MM-dd"))
        self.end_edit = QDateEdit(QDate.fromString(END_DATE, "yyyy-MM-dd"))
        for e in (self.start_edit, self.end_edit):
            e.setCalendarPopup(True)
            e.setDisplayFormat("yyyy-MM-dd")
        self.capital_edit = QDoubleSpinBox()
        self.capital_edit.setRange(0.01, 10000)
        self.capital_edit.setDecimals(2)
        self.capital_edit.setSuffix(" 억원")
        self.capital_edit.setValue(INITIAL_CAPITAL_KRW / 1e8)
        grid.addWidget(QLabel("시작일"), 0, 0)
        grid.addWidget(self.start_edit, 0, 1)
        grid.addWidget(QLabel("종료일"), 1, 0)
        grid.addWidget(self.end_edit, 1, 1)
        grid.addWidget(QLabel("초기 자산"), 2, 0)
        grid.addWidget(self.capital_edit, 2, 1)
        layout.addWidget(cond)

        run_btn = QPushButton("▶ 백테스트 실행")
        run_btn.setMinimumHeight(40)
        run_btn.clicked.connect(self.run_backtest)
        layout.addWidget(run_btn)

        note = QLabel(
            "※ 데이터는 2010-06-30 이후부터 모든 보유 종목이 존재하는 구간으로 맞춰집니다.\n"
            "※ 스페이스X·엔트로픽(비상장)은 ARKX·BOTZ로 대리, JPEQ는 SPY로 대리했습니다.\n"
            "※ 환율, 세금, 수수료는 반영하지 않습니다. 과거 데이터 시뮬레이션이며 미래 수익을 보장하지 않습니다."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #555;")
        layout.addWidget(note)
        layout.addStretch(1)
        return panel

    def _build_tabs(self):
        self.tabs = QTabWidget()
        self.summary_table = QTableWidget()
        self.annual_table = QTableWidget()
        self.weights_table = QTableWidget()
        self.equity_tab = ChartTab()
        self.dd_tab = ChartTab()
        self.rr_tab = ChartTab(size=(8, 6))
        self.bar_tab = ChartTab(size=(12, 6))
        self.tabs.addTab(self.summary_table, "요약 지표")
        self.tabs.addTab(self.equity_tab, "자산 추이")
        self.tabs.addTab(self.dd_tab, "드로다운")
        self.tabs.addTab(self.rr_tab, "위험·수익")
        self.tabs.addTab(self.bar_tab, "연도별 수익률 차트")
        self.tabs.addTab(self.annual_table, "연도별 수익률 표")
        self.tabs.addTab(self.weights_table, "시나리오 구성")
        for t in (self.summary_table, self.annual_table, self.weights_table):
            t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        return self.tabs

    # ----- behaviour ----------------------------------------------------
    def _set_all(self, value):
        for cb in self.checks.values():
            cb.setChecked(value)

    def selected_scenarios(self):
        return [sc for sc in SCENARIOS if self.checks[sc["id"]].isChecked()]

    def run_backtest(self):
        scenarios = self.selected_scenarios()
        if not scenarios:
            QMessageBox.information(self, "알림", "시나리오를 하나 이상 선택하세요.")
            return
        start = self.start_edit.date().toString("yyyy-MM-dd")
        end = self.end_edit.date().toString("yyyy-MM-dd")
        if start >= end:
            QMessageBox.warning(self, "입력 오류", "시작일이 종료일보다 빨라야 합니다.")
            return
        capital = self.capital_edit.value() * 1e8
        self.statusBar().showMessage("계산 중…")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.results = run_scenarios(scenarios, capital=capital, start=start, end=end)
        except Exception as exc:  # show the error instead of crashing the GUI
            QMessageBox.critical(self, "계산 오류", str(exc))
            self.statusBar().showMessage("오류")
            return
        finally:
            QApplication.restoreOverrideCursor()
        self._refresh()
        actual = next(iter(self.results.values())).metrics["시작일"]
        self.statusBar().showMessage(f"완료: {actual} ~ {end}, 시나리오 {len(scenarios)}개 + 벤치마크 SPY")

    def _refresh(self):
        res = self.results
        # summary table: rows = metrics, columns = scenarios
        keys = list(next(iter(res.values())).metrics.keys())
        self._fill(self.summary_table, keys, [r.id + " " + r.name for r in res.values()],
                   lambda k, col: fmt(k, res[col].metrics[k]), key_header="지표")
        # annual returns table
        years = sorted(set().union(*[set(r.annual.index) for r in res.values()]))
        self._fill(self.annual_table, [str(y) for y in years], [r.id + " " + r.name for r in res.values()],
                   lambda y, col: "" if int(y) not in res[col].annual.index else f"{res[col].annual[int(y)] * 100:,.2f}%",
                   key_header="연도")
        # weights table
        rows = sorted({k for sc in SCENARIOS for k in sc["weights"]})
        self._fill_weights(rows)
        # charts
        self.equity_tab.redraw(lambda ax: charts.plot_equity(res, ax=ax))
        self.dd_tab.redraw(lambda ax: charts.plot_drawdown(res, ax=ax))
        self.rr_tab.redraw(lambda ax: charts.plot_risk_return(res, ax=ax))
        self.bar_tab.redraw(lambda ax: charts.plot_annual_bars(res, ax=ax))

    def _fill(self, table, row_labels, col_labels, cell_fn, key_header):
        table.clear()
        table.setRowCount(len(row_labels))
        table.setColumnCount(len(col_labels) + 1)
        table.setHorizontalHeaderLabels([key_header] + col_labels)
        for r, rk in enumerate(row_labels):
            table.setItem(r, 0, QTableWidgetItem(rk))
            for c, col in enumerate(col_labels):
                # column labels are "ID name"; recover the id
                rid = col.split(" ", 1)[0]
                item = QTableWidgetItem(cell_fn(rk, rid))
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(r, c + 1, item)
        table.resizeColumnsToContents()

    def _fill_weights(self, tickers):
        sc_list = [sc for sc in SCENARIOS if self.checks[sc["id"]].isChecked()] or SCENARIOS
        table = self.weights_table
        table.clear()
        table.setRowCount(len(tickers))
        table.setColumnCount(len(sc_list) + 1)
        table.setHorizontalHeaderLabels(["종목"] + [f"{sc['id']} {sc['name']}" for sc in sc_list])
        for r, t in enumerate(tickers):
            table.setItem(r, 0, QTableWidgetItem(t))
            for c, sc in enumerate(sc_list):
                w = sc["weights"].get(t)
                txt = "" if w is None else f"{w:.2f}%  ({w / 100 * INITIAL_CAPITAL_KRW / 1e4:,.0f}만원)"
                table.setItem(r, c + 1, QTableWidgetItem(txt))
        table.resizeColumnsToContents()


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
