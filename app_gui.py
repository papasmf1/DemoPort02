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
    QApplication, QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPushButton, QSizePolicy, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from portfolio import charts  # noqa: E402
from portfolio.config import END_DATE, HORIZONS_YEARS, INITIAL_CAPITAL_KRW, REBALANCE_OPTIONS, SCENARIOS, UNIVERSE  # noqa: E402
from portfolio.engine import horizon_start, run_scenarios  # noqa: E402

PCT_KEYS = {"총수익률", "CAGR", "연간 변동성", "최대낙폭(MDD)", "최고 연도", "최악 연도"}
CUSTOM_CHOICE = "직접 입력"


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


class CustomPortfolioDialog(QDialog):
    """Build a portfolio from any holding in the universe (or cash) with weights in %."""

    def __init__(self, parent=None, existing=None):
        super().__init__(parent)
        self.setWindowTitle("사용자 정의 포트폴리오")
        self.resize(560, 420)
        layout = QVBoxLayout(self)

        form = QGridLayout()
        self.name_edit = QLineEdit(existing["name"] if existing else "내 포트폴리오")
        self.rebal_combo = QComboBox()
        for key, label in REBALANCE_OPTIONS.items():
            self.rebal_combo.addItem(label, key)
        if existing:
            self.rebal_combo.setCurrentIndex(list(REBALANCE_OPTIONS).index(existing["rebalance"]))
        form.addWidget(QLabel("이름"), 0, 0)
        form.addWidget(self.name_edit, 0, 1)
        form.addWidget(QLabel("리밸런싱"), 1, 0)
        form.addWidget(self.rebal_combo, 1, 1)
        layout.addLayout(form)

        self.sum_label = QLabel()
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["종목", "비중 (%)", "설명"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        if existing:
            for t, w in existing["weights"].items():
                self._add_row(t, w)
        else:
            for t, w in [("VTI", 60), ("BND", 40)]:
                self._add_row(t, w)

        row_btns = QHBoxLayout()
        add_btn = QPushButton("+ 종목 추가")
        del_btn = QPushButton("선택 종목 삭제")
        add_btn.clicked.connect(lambda: self._add_row("VTI", 0))
        del_btn.clicked.connect(self._delete_row)
        row_btns.addWidget(add_btn)
        row_btns.addWidget(del_btn)
        layout.addLayout(row_btns)

        layout.addWidget(self.sum_label)
        self.table.itemChanged.connect(self._update_sum)
        self._update_sum()

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _add_row(self, ticker, weight):
        self.table.blockSignals(True)
        r = self.table.rowCount()
        self.table.insertRow(r)
        combo = QComboBox()
        combo.addItem("현금 (CASH)", "CASH")
        for t, label in UNIVERSE.items():
            combo.addItem(f"{t}  {label}", t)
        idx = combo.findData(ticker)
        combo.setCurrentIndex(max(idx, 0))
        self.table.setCellWidget(r, 0, combo)
        spin = QDoubleSpinBox()
        spin.setRange(0, 100)
        spin.setDecimals(2)
        spin.setValue(weight)
        spin.valueChanged.connect(self._update_sum)
        self.table.setCellWidget(r, 1, spin)
        self.table.setItem(r, 2, QTableWidgetItem(""))
        self.table.blockSignals(False)
        self._update_sum()

    def _delete_row(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        if not rows and self.table.rowCount():
            rows = [self.table.rowCount() - 1]
        for r in rows:
            self.table.removeRow(r)
        self._update_sum()

    def weights(self):
        out = {}
        for r in range(self.table.rowCount()):
            t = self.table.cellWidget(r, 0).currentData()
            w = self.table.cellWidget(r, 1).value()
            if w > 0:
                out[t] = out.get(t, 0) + w
        return out

    def _update_sum(self, *_):
        total = sum(self.table.cellWidget(r, 1).value() for r in range(self.table.rowCount()))
        ok = abs(total - 100) < 0.01
        self.sum_label.setText(f"비중 합계: {total:.2f}%  {'✔' if ok else '← 합계가 100%여야 합니다'}")
        self.sum_label.setStyleSheet("color: #2a7; font-weight: bold;" if ok else "color: #c33; font-weight: bold;")

    def _accept(self):
        total = sum(self.table.cellWidget(r, 1).value() for r in range(self.table.rowCount()))
        if abs(total - 100) >= 0.01:
            QMessageBox.warning(self, "입력 오류", f"비중 합계가 100%가 아닙니다 (현재 {total:.2f}%).")
            return
        if not self.weights():
            QMessageBox.warning(self, "입력 오류", "종목을 하나 이상 넣으세요.")
            return
        self.accept()

    def result_scenario(self):
        return {
            "id": "U1", "name": self.name_edit.text().strip() or "사용자 정의",
            "group": "사용자 정의", "rebalance": self.rebal_combo.currentData(),
            "description": "사용자 정의 포트폴리오", "weights": self.weights(),
        }


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("포트폴리오 백테스트 (PyQt6)")
        self.resize(1400, 900)
        self.results = {}
        self.custom = None  # user-defined scenario dict
        self.check_boxes = {}

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.addWidget(self._build_side_panel(), 0)
        root.addWidget(self._build_tabs(), 1)

        self.statusBar().showMessage("투자기간과 시나리오를 고르고 '실행'을 누르세요.")
        self.run_backtest()

    # ----- layout -------------------------------------------------------
    def _build_side_panel(self):
        panel = QWidget()
        panel.setFixedWidth(360)
        layout = QVBoxLayout(panel)

        cond = QGroupBox("투자 기간 · 초기 자산")
        grid = QGridLayout(cond)
        self.horizon_combo = QComboBox()
        for y in HORIZONS_YEARS:
            self.horizon_combo.addItem(f"{y}년", y)
        self.horizon_combo.addItem(CUSTOM_CHOICE, None)
        self.horizon_combo.setCurrentIndex(HORIZONS_YEARS.index(10))
        self.horizon_combo.currentIndexChanged.connect(self._on_horizon_changed)
        self.start_edit = QDateEdit(QDate.fromString(horizon_start(10), "yyyy-MM-dd"))
        self.end_edit = QDateEdit(QDate.fromString(END_DATE, "yyyy-MM-dd"))
        for e in (self.start_edit, self.end_edit):
            e.setCalendarPopup(True)
            e.setDisplayFormat("yyyy-MM-dd")
        self.capital_edit = QDoubleSpinBox()
        self.capital_edit.setRange(0.01, 10000)
        self.capital_edit.setDecimals(2)
        self.capital_edit.setSuffix(" 억원")
        self.capital_edit.setValue(INITIAL_CAPITAL_KRW / 1e8)
        grid.addWidget(QLabel("투자 기간"), 0, 0)
        grid.addWidget(self.horizon_combo, 0, 1)
        grid.addWidget(QLabel("시작일"), 1, 0)
        grid.addWidget(self.start_edit, 1, 1)
        grid.addWidget(QLabel("종료일"), 2, 0)
        grid.addWidget(self.end_edit, 2, 1)
        grid.addWidget(QLabel("초기 자산"), 3, 0)
        grid.addWidget(self.capital_edit, 3, 1)
        layout.addWidget(cond)
        self._on_horizon_changed()

        box = QGroupBox("시나리오")
        self.box_layout = QVBoxLayout(box)
        self.check_layout = QVBoxLayout()
        self.box_layout.addLayout(self.check_layout)
        for sc in SCENARIOS:
            self._add_check(sc)
        btns = QHBoxLayout()
        all_btn = QPushButton("전체 선택")
        none_btn = QPushButton("전체 해제")
        all_btn.clicked.connect(lambda: self._set_all(True))
        none_btn.clicked.connect(lambda: self._set_all(False))
        btns.addWidget(all_btn)
        btns.addWidget(none_btn)
        self.box_layout.addLayout(btns)
        custom_btn = QPushButton("사용자 정의 포트폴리오 만들기…")
        custom_btn.clicked.connect(self._open_custom)
        self.box_layout.addWidget(custom_btn)
        layout.addWidget(box)

        run_btn = QPushButton("▶ 백테스트 실행")
        run_btn.setMinimumHeight(40)
        run_btn.clicked.connect(self.run_backtest)
        layout.addWidget(run_btn)

        note = QLabel(
            "※ 시나리오가 필요한 종목 데이터를 갖추지 못한 기간은 '데이터 상태' 탭에 사유와 함께 제외됩니다.\n"
            "※ 2000년 이전 자료는 지수·국채 금리 등 대리 지표를 쓰므로 근사치입니다.\n"
            "※ 스페이스X·엔트로픽(비상장)은 ARKX·BOTZ, JPEQ는 SPY로 대리했습니다. TSLA는 상장 전 QQQ 대리.\n"
            "※ 환율, 세금, 수수료는 반영하지 않습니다. 과거 데이터 시뮬레이션이며 미래 수익을 보장하지 않습니다."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #555;")
        layout.addWidget(note)
        layout.addStretch(1)
        return panel

    def _add_check(self, sc):
        cb = QCheckBox(f"{sc['id']}  {sc['name']}")
        cb.setChecked(True)
        cb.setToolTip(sc["description"])
        self.check_boxes[sc["id"]] = (cb, sc)
        self.check_layout.addWidget(cb)

    def _on_horizon_changed(self):
        years = self.horizon_combo.currentData()
        custom = years is None
        self.start_edit.setEnabled(custom)
        self.end_edit.setEnabled(custom)
        if not custom:
            self.start_edit.setDate(QDate.fromString(horizon_start(years), "yyyy-MM-dd"))
            self.end_edit.setDate(QDate.fromString(END_DATE, "yyyy-MM-dd"))

    def _build_tabs(self):
        self.tabs = QTabWidget()
        self.summary_table = QTableWidget()
        self.annual_table = QTableWidget()
        self.weights_table = QTableWidget()
        self.status_table = QTableWidget()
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
        self.tabs.addTab(self.status_table, "데이터 상태")
        for t in (self.summary_table, self.annual_table, self.weights_table, self.status_table):
            t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        return self.tabs

    # ----- behaviour ----------------------------------------------------
    def _set_all(self, value):
        for cb, _ in self.check_boxes.values():
            cb.setChecked(value)

    def _open_custom(self):
        dlg = CustomPortfolioDialog(self, existing=self.custom)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        self.custom = dlg.result_scenario()
        if "U1" in self.check_boxes:
            cb, _ = self.check_boxes.pop("U1")
            cb.deleteLater()
        self._add_check_custom()
        self.statusBar().showMessage(f"사용자 정의 포트폴리오 '{self.custom['name']}' 추가됨 (실행하면 계산)")

    def _add_check_custom(self):
        cb = QCheckBox(f"U1  {self.custom['name']}  (사용자 정의)")
        cb.setChecked(True)
        cb.setToolTip(", ".join(f"{t} {w:.1f}%" for t, w in self.custom["weights"].items()))
        self.check_boxes["U1"] = (cb, self.custom)
        self.check_layout.addWidget(cb)

    def selected_scenarios(self):
        return [sc for cb, sc in self.check_boxes.values() if cb.isChecked()]

    def run_backtest(self):
        scenarios = self.selected_scenarios()
        if not scenarios:
            QMessageBox.information(self, "알림", "시나리오를 하나 이상 선택하세요.")
            return
        years = self.horizon_combo.currentData()
        if years is None:
            start = self.start_edit.date().toString("yyyy-MM-dd")
            end = self.end_edit.date().toString("yyyy-MM-dd")
            if start >= end:
                QMessageBox.warning(self, "입력 오류", "시작일이 종료일보다 빨라야 합니다.")
                return
        else:
            start, end = horizon_start(years), END_DATE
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
        ok = sum(1 for r in self.results.values() if r.status == "ok")
        skipped = len(self.results) - ok
        self.statusBar().showMessage(
            f"완료: {start} ~ {end} · 계산 {ok}개" + (f" · 제외 {skipped}개 (데이터 상태 탭 참고)" if skipped else "")
        )

    def _refresh(self):
        ok = {k: v for k, v in self.results.items() if v.status == "ok"}
        self._fill_status()
        if ok:
            keys = list(next(iter(ok.values())).metrics.keys())
            self._fill(self.summary_table, keys, [r.id + " " + r.name for r in ok.values()],
                       lambda k, col: fmt(k, ok[col].metrics[k]), key_header="지표")
            years = sorted(set().union(*[set(r.annual.index) for r in ok.values()]))
            self._fill(self.annual_table, [str(y) for y in years], [r.id + " " + r.name for r in ok.values()],
                       lambda y, col: "" if int(y) not in ok[col].annual.index else f"{ok[col].annual[int(y)] * 100:,.2f}%",
                       key_header="연도")
        else:
            self.summary_table.clear()
            self.summary_table.setRowCount(0)
            self.summary_table.setColumnCount(0)
        self._fill_weights()
        self.equity_tab.redraw(lambda ax: charts.plot_equity(ok, ax=ax))
        self.dd_tab.redraw(lambda ax: charts.plot_drawdown(ok, ax=ax))
        self.rr_tab.redraw(lambda ax: charts.plot_risk_return(ok, ax=ax))
        self.bar_tab.redraw(lambda ax: charts.plot_annual_bars(ok, ax=ax))

    def _fill(self, table, row_labels, col_labels, cell_fn, key_header):
        table.clear()
        table.setRowCount(len(row_labels))
        table.setColumnCount(len(col_labels) + 1)
        table.setHorizontalHeaderLabels([key_header] + col_labels)
        for r, rk in enumerate(row_labels):
            table.setItem(r, 0, QTableWidgetItem(rk))
            for c, col in enumerate(col_labels):
                rid = col.split(" ", 1)[0]  # column labels are "ID name"
                item = QTableWidgetItem(cell_fn(rk, rid))
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(r, c + 1, item)
        table.resizeColumnsToContents()

    def _fill_status(self):
        rows = list(self.results.values())
        table = self.status_table
        table.clear()
        table.setRowCount(len(rows))
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(["ID", "시나리오", "상태", "대리(프록시) 사용 종목"])
        for r, res in enumerate(rows):
            table.setItem(r, 0, QTableWidgetItem(res.id))
            table.setItem(r, 1, QTableWidgetItem(res.name))
            table.setItem(r, 2, QTableWidgetItem("계산됨" if res.status == "ok" else res.status))
            table.setItem(r, 3, QTableWidgetItem(", ".join(res.proxies) if res.proxies else "없음"))
        table.resizeColumnsToContents()

    def _fill_weights(self):
        sc_list = self.selected_scenarios() or [sc for _, sc in self.check_boxes.values()]
        tickers = sorted({k for sc in sc_list for k in sc["weights"]})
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
