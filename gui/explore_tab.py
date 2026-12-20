"""Explore tab: exploratory charts and summary statistics that update with the dataset."""
from PyQt6.QtWidgets import (QComboBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QSplitter, QTabWidget,
                             QVBoxLayout, QWidget)
from PyQt6.QtCore import Qt

from core import plots
from core.data_loader import column_kind
from .widgets import PlotPanel, banner, make_table

CHARTS = ["Histogram", "Box plot", "Scatter plot", "Bar chart (category counts)", "Correlation heatmap", "Missing values"]
NONE = "(none)"


class ExploreTab(QWidget):
    def __init__(self, state):
        super().__init__()
        self.state = state
        outer = QVBoxLayout(self)
        self.banner = banner()
        outer.addWidget(self.banner)
        split = QSplitter(Qt.Orientation.Horizontal)
        outer.addWidget(split, 1)

        left = QWidget()
        form = QFormLayout(left)
        self.chart = QComboBox()
        self.chart.addItems(CHARTS)
        self.col_x, self.col_y, self.col_g = QComboBox(), QComboBox(), QComboBox()
        self.bins = QSpinBox()
        self.bins.setRange(5, 100)
        self.bins.setValue(30)
        self.lx, self.ly, self.lg, self.lb = QLabel(), QLabel(), QLabel(), QLabel("Number of bins:")
        form.addRow("Chart type:", self.chart)
        form.addRow(self.lx, self.col_x)
        form.addRow(self.ly, self.col_y)
        form.addRow(self.lg, self.col_g)
        form.addRow(self.lb, self.bins)
        btn = QPushButton("Redraw")
        btn.setObjectName("primary")
        btn.clicked.connect(self.draw)
        form.addRow(btn)
        hint = QLabel("Charts redraw automatically when you change a choice. Use the toolbar above a chart to zoom, "
                      "pan or save it as an image.")
        hint.setWordWrap(True)
        hint.setObjectName("muted")
        form.addRow(hint)
        left.setMaximumWidth(330)
        split.addWidget(left)

        tabs = QTabWidget()
        self.panel = PlotPanel()
        self.stats_view, self.stats_model = make_table(max_rows=500)
        tabs.addTab(self.panel, "Chart")
        tabs.addTab(self.stats_view, "Summary statistics")
        split.addWidget(tabs)
        split.setStretchFactor(1, 1)

        self._loading = False
        for w in (self.chart, self.col_x, self.col_y, self.col_g):
            w.currentIndexChanged.connect(self._on_change)
        self.bins.valueChanged.connect(lambda _v: self.draw())
        state.data_changed.connect(self.reload)
        self.reload()

    # -------------------------------------------------------------------------
    def reload(self):
        df = self.state.df
        self.banner.setVisible(df is None)
        if df is None:
            return
        self._loading = True
        self._cols = {c: column_kind(df[c]) for c in df.columns}
        self._fill()
        self._loading = False
        d = df.describe(include="all").T
        d.insert(0, "column", d.index)
        self.stats_model.set_frame(d.reset_index(drop=True))
        self.draw()

    def _fill(self):
        kind = self.chart.currentText()
        nums = [c for c, k in self._cols.items() if k == "numeric"]
        groups = [c for c, k in self._cols.items() if k in ("categorical", "boolean")
                  or (k == "numeric" and self.state.df[c].nunique() <= 12)]
        allc = list(self._cols)
        prev = (self.col_x.currentText(), self.col_y.currentText(), self.col_g.currentText())

        def put(box, items, pick, with_none=False):
            box.blockSignals(True)
            box.clear()
            if with_none:
                box.addItem(NONE)
            box.addItems(items)
            if pick in items or (with_none and pick == NONE):
                box.setCurrentText(pick)
            box.blockSignals(False)

        spec = {
            "Histogram": ("Numeric column:", nums, None, None),
            "Box plot": ("Value (numeric):", nums, None, ("Group by (optional):", groups)),
            "Scatter plot": ("X axis (numeric):", nums, ("Y axis (numeric):", nums), ("Colour by (optional):", [c for c in allc])),
            "Bar chart (category counts)": ("Column:", allc, None, None),
            "Correlation heatmap": None, "Missing values": None,
        }[kind]
        for w in (self.col_x, self.col_y, self.col_g, self.lx, self.ly, self.lg):
            w.setVisible(False)
        self.bins.setVisible(kind == "Histogram")
        self.lb.setVisible(kind == "Histogram")
        if spec:
            self.lx.setText(spec[0])
            put(self.col_x, spec[1], prev[0])
            self.col_x.setVisible(True), self.lx.setVisible(True)
            if spec[2]:
                self.ly.setText(spec[2][0])
                items = spec[2][1]
                pick = prev[1] if prev[1] in items and prev[1] != self.col_x.currentText() else (
                    next((c for c in items if c != self.col_x.currentText()), ""))
                put(self.col_y, items, pick)
                self.col_y.setVisible(True), self.ly.setVisible(True)
            if spec[3]:
                self.lg.setText(spec[3][0])
                put(self.col_g, spec[3][1], prev[2], with_none=True)
                self.col_g.setVisible(True), self.lg.setVisible(True)

    def _on_change(self, _i):
        if self._loading or not self.state.has_data:
            return
        if self.sender() is self.chart:
            self._loading = True
            self._fill()
            self._loading = False
        self.draw()

    def draw(self):
        df = self.state.df
        if df is None or self._loading:
            return
        kind = self.chart.currentText()
        x, y = self.col_x.currentText(), self.col_y.currentText()
        g = self.col_g.currentText()
        g = None if g in ("", NONE) else g
        if kind == "Histogram":
            self.panel.render(plots.histogram, df, x, self.bins.value())
        elif kind == "Box plot":
            self.panel.render(plots.boxplot, df, x, g)
        elif kind == "Scatter plot":
            self.panel.render(plots.scatter, df, x, y, g)
        elif kind.startswith("Bar"):
            self.panel.render(plots.bar_counts, df, x)
        elif kind == "Correlation heatmap":
            self.panel.render(plots.correlation_heatmap, df)
        else:
            self.panel.render(plots.missing_bar, df)
