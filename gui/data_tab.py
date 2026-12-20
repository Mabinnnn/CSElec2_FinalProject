"""Data tab: import a CSV, preview it and inspect types and missing values."""
from pathlib import Path

import pandas as pd
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit, QPushButton,
                             QStackedWidget, QTabWidget, QVBoxLayout, QWidget)

from core.data_loader import dataset_summary, describe_columns, load_csv, missing_summary
from core.errors import DataLoadError
from core.paths import sample_dir
from .widgets import make_table

# (label, hover help, is it a "something to look at" figure?)
KPIS = [("Rows", "Number of records in the dataset.", False),
        ("Columns", "Number of columns (variables).", False),
        ("Numeric columns", "Columns that can be used as a number (regression target, clustering features).", False),
        ("Missing values", "Empty cells across the whole dataset. Handle them in the Preparation tab.", True),
        ("Columns with gaps", "Columns that have at least one empty cell.", True),
        ("Duplicate rows", "Rows that are exact copies of an earlier row.", True),
        ("Memory (MB)", "Approximate size of the data in memory.", False)]

TASK_NAMES = {"regression": "Regression – predict a number", "classification": "Classification – predict a category",
              "clustering": "Clustering – find groups"}


class DataTab(QWidget):
    def __init__(self, state):
        super().__init__()
        self.state = state
        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        row = QHBoxLayout()
        self.open_btn = QPushButton("Open CSV file…")
        self.open_btn.setObjectName("primary")
        self.open_btn.clicked.connect(self.open_dialog)
        self.sample_box = QComboBox()
        self.sample_box.setMinimumWidth(280)
        self.sample_btn = QPushButton("Load sample")
        self.sample_btn.clicked.connect(self.load_sample)
        self.file_label = QLabel("No file loaded yet. You can also drag a CSV file onto this window.")
        self.file_label.setObjectName("muted")
        row.addWidget(self.open_btn)
        row.addSpacing(16)
        row.addWidget(QLabel("or bundled sample:"))
        row.addWidget(self.sample_box)
        row.addWidget(self.sample_btn)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(self.file_label)
        self._fill_samples()

        # Overview as stat cards; the ones that point at data problems turn gold when they are not zero.
        cards = QHBoxLayout()
        cards.setSpacing(10)
        self.stats, self._cards = {}, {}
        for key, tip, watch in KPIS:
            card = QFrame()
            card.setObjectName("kpi")
            card.setToolTip(tip)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(12, 8, 12, 8)
            cl.setSpacing(0)
            lab = QLabel(key)
            lab.setObjectName("kpiLabel")
            v = QLabel("–")
            v.setObjectName("stat")
            cl.addWidget(lab)
            cl.addWidget(v)
            cards.addWidget(card, 1)
            self.stats[key], self._cards[key] = v, (card, watch)
        lay.addLayout(cards)

        self.msgs = QPlainTextEdit()
        self.msgs.setReadOnly(True)
        self.msgs.setAcceptDrops(False)
        self.msgs.setMaximumHeight(64)
        self.msgs.setVisible(False)  # only shown once there is something to say about a file
        self.msgs.setPlaceholderText("Messages about the file (detected delimiter, converted dates, problems) appear here.")
        lay.addWidget(self.msgs)

        tabs = QTabWidget()
        self.prev_view, self.prev_model = make_table()
        self.col_view, self.col_model = make_table(max_rows=10000)
        self.miss_view, self.miss_model = make_table(max_rows=10000)
        tabs.addTab(self.prev_view, "Preview (first 200 rows)")
        tabs.addTab(self.col_view, "Columns && inferred types")  # '&&' because a single '&' is a keyboard-shortcut marker in Qt
        tabs.addTab(self.miss_view, "Missing-value summary")

        # Until a dataset is loaded, show a welcome panel instead of an empty table.
        self.stack = QStackedWidget()
        self.stack.addWidget(self._welcome())
        self.stack.addWidget(tabs)
        lay.addWidget(self.stack, 1)
        state.data_changed.connect(self.refresh)

    def _welcome(self) -> QWidget:
        outer = QWidget()
        ol = QHBoxLayout(outer)
        panel = QFrame()
        panel.setObjectName("welcome")
        panel.setMaximumWidth(640)
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(36, 28, 36, 28)
        pl.setSpacing(10)
        title = QLabel("Start with a dataset")
        title.setObjectName("welcomeTitle")
        intro = QLabel("Open a CSV file, <b>drag one onto this window</b>, or try a bundled sample. Then work through the tabs "
                       "from left to right: <b>Preparation</b> to clean the data, <b>Explore</b> to look at it, and one of the "
                       "three analyses.")
        intro.setWordWrap(True)
        pl.addWidget(title)
        pl.addWidget(intro)
        pl.addSpacing(6)
        order = list(TASK_NAMES)  # same order as the analysis tabs: regression, classification, clustering
        samples = sorted(sample_dir().glob("*.csv") if sample_dir().exists() else [],
                         key=lambda p: (order.index(p.stem.partition("_")[0]) if p.stem.partition("_")[0] in order else 99, p.name))
        if samples:
            cap = QLabel("Bundled samples (all synthetic)")
            cap.setObjectName("muted")
            pl.addWidget(cap)
        for p in samples:
            kind, _, rest = p.stem.partition("_")
            b = QPushButton(f"{rest.replace('_', ' ').capitalize()}\n{TASK_NAMES.get(kind, kind.capitalize())}")
            b.setObjectName("sample")
            b.setMinimumHeight(54)
            b.setToolTip(p.name)
            b.clicked.connect(lambda _c, path=str(p): self.load_path(path))
            pl.addWidget(b)
        ol.addStretch(1)
        ol.addWidget(panel, 10)
        ol.addStretch(1)
        outer_wrap = QWidget()
        wl = QVBoxLayout(outer_wrap)
        wl.addStretch(1)
        wl.addWidget(outer)
        wl.addStretch(2)
        return outer_wrap

    def _fill_samples(self):
        self.sample_box.clear()
        d = sample_dir()
        for p in sorted(d.glob("*.csv")) if d.exists() else []:
            self.sample_box.addItem(p.name, str(p))
        self.sample_btn.setEnabled(self.sample_box.count() > 0)

    def open_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open a CSV file", "", "CSV files (*.csv *.tsv *.txt);;All files (*)")
        if path:
            self.load_path(path)

    def load_sample(self):
        p = self.sample_box.currentData()
        if p:
            self.load_path(p)

    def load_path(self, path):
        try:
            res = load_csv(path)
        except DataLoadError as exc:
            QMessageBox.warning(self, "Cannot open this file", str(exc))
            self.msgs.setPlainText(f"Could not open {Path(path).name}:\n{exc}")
            self.msgs.setVisible(True)
            return
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Cannot open this file", f"Unexpected problem: {exc}")
            return
        self.msgs.setPlainText("\n".join(res.messages))
        self.msgs.setVisible(True)
        self.file_label.setText(f"File: {res.path}")
        self.state.load(res.df, Path(path).name)

    def refresh(self):
        df = self.state.df
        if df is None:
            return
        s = dataset_summary(df)
        vals = {"Rows": f"{s['rows']:,}", "Columns": s["columns"], "Numeric columns": s["numeric_columns"],
                "Missing values": f"{s['missing_values']:,}", "Columns with gaps": s["columns_with_missing"],
                "Duplicate rows": f"{s['duplicate_rows']:,}", "Memory (MB)": f"{s['memory_mb']:.2f}"}
        raw = {"Missing values": s["missing_values"], "Columns with gaps": s["columns_with_missing"],
               "Duplicate rows": s["duplicate_rows"]}
        for k, v in vals.items():
            self.stats[k].setText(str(v))
            card, watch = self._cards[k]
            card.setProperty("warn", bool(watch and raw.get(k, 0) > 0))
            card.style().unpolish(card)
            card.style().polish(card)
        self.prev_model.set_frame(df)
        self.col_model.set_frame(describe_columns(df))
        miss = missing_summary(df)
        self.miss_model.set_frame(miss if len(miss) else pd.DataFrame({"Result": ["No missing values in this dataset."]}))
        self.stack.setCurrentIndex(1)
