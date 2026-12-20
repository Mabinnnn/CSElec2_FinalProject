"""Reusable widgets: pandas table model, matplotlib canvas, parameter forms, column checklists."""
from __future__ import annotations

import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QLabel, QListWidget, QListWidgetItem, QScrollArea,
                             QSizePolicy, QSpinBox, QTableView, QVBoxLayout, QWidget, QHeaderView, QAbstractItemView)

from core.config import PREVIEW_ROWS
from core.errors import PlotError


def make_compact(root: QWidget, wrap_all_forms: bool = False) -> None:
    """Let a settings panel shrink below the natural width of its widest control.

    Widths differ per OS/font, so rather than guessing pixel sizes we remove the things that force a large minimum width:
    combo boxes that size themselves to their longest item, form rows that refuse to wrap, and long unwrapped labels.
    Combo boxes still stretch to fill spare room; they just no longer *demand* it. With ``wrap_all_forms`` every form
    row puts its caption above its field, which gives the narrowest possible panel (Qt's "wrap long rows" mode does not
    reduce the minimum width, only the look when space is tight).
    """
    for combo in root.findChildren(QComboBox):
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(6)
        combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    for form in root.findChildren(QFormLayout):
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows if wrap_all_forms
                              else QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
    for label in root.findChildren(QLabel):
        if label.pixmap().isNull():  # leave logo/image labels alone; this includes labels whose text is filled in later
            label.setWordWrap(True)
            # A wrapped QLabel otherwise reports a surprisingly wide minimum (Qt aims for a roughly square text block),
            # which is what stretched the panels. "Ignored" lets the layout pick the width; height still follows the text.
            label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Minimum)


class PandasModel(QAbstractTableModel):
    def __init__(self, df: pd.DataFrame | None = None, max_rows: int = PREVIEW_ROWS):
        super().__init__()
        self._max = max_rows
        self._df = pd.DataFrame()
        self.set_frame(df)

    def set_frame(self, df):
        self.beginResetModel()
        self._df = df.head(self._max) if df is not None else pd.DataFrame()
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self._df)

    def columnCount(self, parent=QModelIndex()):
        return self._df.shape[1]

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        v = self._df.iat[index.row(), index.column()]
        missing = not isinstance(v, (list, tuple)) and pd.isna(v)
        if role == Qt.ItemDataRole.DisplayRole:
            if missing:
                return "NaN"
            if isinstance(v, pd.Timestamp):
                return v.strftime("%Y-%m-%d") if v == v.normalize() else v.strftime("%Y-%m-%d %H:%M")
            return f"{v:.6g}" if isinstance(v, float) else str(v)
        if role == Qt.ItemDataRole.ForegroundRole and missing:
            return QColor("#B00020")
        if role == Qt.ItemDataRole.TextAlignmentRole and isinstance(v, (int, float)):
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        return str(self._df.columns[section]) if orientation == Qt.Orientation.Horizontal else str(section + 1)


def make_table(df=None, max_rows=PREVIEW_ROWS) -> tuple[QTableView, PandasModel]:
    view = QTableView()
    model = PandasModel(df, max_rows)
    view.setModel(model)
    view.setAlternatingRowColors(True)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
    view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    view.horizontalHeader().setDefaultSectionSize(120)
    view.horizontalHeader().setStretchLastSection(True)  # header bar spans the full width instead of stopping mid-table
    return view, model


class MplCanvas(QWidget):
    """A matplotlib figure with its navigation toolbar (zoom, pan, save image)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(6, 4), dpi=100, layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumSize(320, 240)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(NavigationToolbar2QT(self.canvas, self))
        lay.addWidget(self.canvas, 1)
        self.show_message("Nothing to show yet.")

    def show_message(self, text, color="#555555"):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.axis("off")
        ax.text(0.5, 0.5, text, ha="center", va="center", wrap=True, color=color, fontsize=11, transform=ax.transAxes)
        self.canvas.draw_idle()

    def render(self, draw_fn, *args, **kwargs) -> str:
        try:
            text = draw_fn(self.figure, *args, **kwargs)
        except PlotError as exc:
            self.show_message(str(exc))
            return str(exc)
        except Exception as exc:  # noqa: BLE001
            msg = f"This chart could not be drawn:\n{type(exc).__name__}: {exc}"
            self.show_message(msg, "#B00020")
            return msg
        self.canvas.draw_idle()
        return text or ""


class PlotPanel(QWidget):
    """Canvas plus a plain-language explanation underneath."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.canvas = MplCanvas()
        self.explain = QLabel()
        self.explain.setWordWrap(True)
        self.explain.setObjectName("explain")
        self.explain.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.canvas, 1)
        lay.addWidget(self.explain)

    def render(self, draw_fn, *args, **kwargs):
        self.explain.setText("<b>How to read this:</b> " + self.canvas.render(draw_fn, *args, **kwargs))

    def clear(self, text="Run the analysis to see this chart."):
        self.canvas.show_message(text)
        self.explain.setText("")


class ParamForm(QWidget):
    """Builds input widgets from a list of core.models.Param."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.form = QFormLayout(self)
        self.form.setContentsMargins(0, 0, 0, 0)
        self.form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self._w = {}

    def set_params(self, params):
        while self.form.rowCount():
            self.form.removeRow(0)
        self._w = {}
        for p in params:
            if p.kind == "int":
                w = QSpinBox()
                w.setRange(int(p.min), int(p.max))
                w.setSingleStep(int(p.step or 1))
                w.setValue(int(p.default))
            elif p.kind == "float":
                w = QDoubleSpinBox()
                w.setDecimals(4)
                w.setRange(p.min, p.max)
                w.setSingleStep(p.step or 0.1)
                w.setValue(float(p.default))
            else:
                w = QComboBox()
                w.addItems(list(p.choices))
                w.setCurrentText(str(p.default))
            w.setToolTip(p.help or p.label)
            self._w[p.key] = w
            self.form.addRow(p.label + ":", w)
        if not params:
            self.form.addRow(QLabel("This algorithm has no settings to adjust."))
        make_compact(self)  # these widgets are rebuilt per algorithm, so re-apply the shrink-friendly settings

    def values(self) -> dict:
        out = {}
        for k, w in self._w.items():
            out[k] = w.currentText() if isinstance(w, QComboBox) else w.value()
        return out


class ColumnChecklist(QListWidget):
    selection_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.itemChanged.connect(lambda _i: self.selection_changed.emit())
        self.setMinimumHeight(140)

    def set_columns(self, cols, checked=()):
        self.blockSignals(True)
        self.clear()
        for c in cols:
            it = QListWidgetItem(str(c))
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if c in checked else Qt.CheckState.Unchecked)
            self.addItem(it)
        self.blockSignals(False)
        self.selection_changed.emit()

    def checked(self) -> list[str]:
        return [self.item(i).text() for i in range(self.count())
                if self.item(i).checkState() == Qt.CheckState.Checked]

    def set_all(self, on: bool):
        self.blockSignals(True)
        for i in range(self.count()):
            self.item(i).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
        self.blockSignals(False)
        self.selection_changed.emit()


def pinned_panel(content: QWidget, *footer_widgets: QWidget, min_width: int = 420) -> QWidget:
    """A scrolling settings panel with an always-visible footer (validation message + Run button), so the main action
    never scrolls out of sight on small screens."""
    make_compact(content)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(content)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    # Only shows when the window is squeezed narrower than the controls can fit; never hides controls.
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    footer = QFrame()
    footer.setObjectName("footer")
    fl = QVBoxLayout(footer)
    fl.setContentsMargins(12, 10, 12, 10)
    fl.setSpacing(8)
    for w in footer_widgets:
        fl.addWidget(w)
    wrap = QWidget()
    wl = QVBoxLayout(wrap)
    wl.setContentsMargins(0, 0, 0, 0)
    wl.setSpacing(0)
    wl.addWidget(scroll, 1)
    wl.addWidget(footer)
    wrap.setMinimumWidth(min_width)
    return wrap


def banner(text="No dataset loaded yet. Open the Data tab and choose a CSV file (or a bundled sample)."):
    lab = QLabel(text)
    lab.setObjectName("banner")
    lab.setWordWrap(True)
    return lab


def validation_html(v) -> str:
    if v.ok and not v.warnings:
        return "<span style='color:#1b7f3b'>✔ Setup looks valid.</span>"
    parts = [f"<span style='color:#b00020'>✖ {e}</span>" for e in v.errors]
    parts += [f"<span style='color:#b36b00'>⚠ {w}</span>" for w in v.warnings]
    if v.ok:
        parts.insert(0, "<span style='color:#1b7f3b'>✔ Ready to run (see warnings).</span>")
    return "<br>".join(parts)
