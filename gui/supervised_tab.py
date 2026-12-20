"""Regression and Classification tab (one class, parameterised by task)."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                             QSpinBox, QSplitter, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from core import models, plots, report
from core.data_loader import column_kind, identifier_candidates
from core.features import validate_supervised
from .widgets import ColumnChecklist, ParamForm, PlotPanel, banner, pinned_panel, validation_html
from .worker import TaskMixin

INTRO = {
    "regression": "Predict a <b>number</b> (e.g. a price) from other columns. Choose a numeric target, the columns to learn "
                  "from, and an algorithm. The data is split into training and test rows first; scores are measured on the "
                  "unseen test rows.",
    "classification": "Predict a <b>category</b> (e.g. Yes/No) from other columns. Choose a categorical target, the predictors "
                      "and an algorithm. Rows are split into training and test sets (keeping class proportions) before any "
                      "preprocessing is learned.",
}


class SupervisedTab(QWidget, TaskMixin):
    def __init__(self, state, task):
        super().__init__()
        self.state, self.task = state, task
        self.registry = models.REGRESSORS if task == "regression" else models.CLASSIFIERS
        self.result = None
        outer = QVBoxLayout(self)
        self.banner = banner()
        outer.addWidget(self.banner)
        split = QSplitter(Qt.Orientation.Horizontal)
        outer.addWidget(split, 1)

        panel = QWidget()
        pl = QVBoxLayout(panel)
        intro = QLabel(INTRO[task])
        intro.setWordWrap(True)
        pl.addWidget(intro)

        g = QGroupBox("1. Target (what to predict)")
        gl = QVBoxLayout(g)
        self.target = QComboBox()
        gl.addWidget(self.target)
        pl.addWidget(g)

        g = QGroupBox("2. Predictors (columns to learn from)")
        gl = QVBoxLayout(g)
        self.preds = ColumnChecklist()
        gl.addWidget(self.preds)
        row = QHBoxLayout()
        for t, on in (("Tick all", True), ("Untick all", False)):
            b = QPushButton(t)
            b.clicked.connect(lambda _c, o=on: self.preds.set_all(o))
            row.addWidget(b)
        gl.addLayout(row)
        pl.addWidget(g)

        g = QGroupBox("3. Algorithm")
        gl = QVBoxLayout(g)
        self.algo = QComboBox()
        self.algo.addItems(list(self.registry))
        self.algo_doc = QLabel()
        self.algo_doc.setWordWrap(True)
        self.algo_doc.setObjectName("muted")
        self.params = ParamForm()
        gl.addWidget(self.algo)
        gl.addWidget(self.algo_doc)
        gl.addWidget(self.params)
        pl.addWidget(g)

        g = QGroupBox("4. Train / test split")
        f = QFormLayout(g)
        self.test = QSpinBox()
        self.test.setRange(10, 50)
        self.test.setSingleStep(5)
        self.test.setValue(20)
        self.test.setSuffix(" %")
        self.seed_lbl = QLabel()
        f.addRow("Share of rows held out for testing:", self.test)
        f.addRow(self.seed_lbl)
        pl.addWidget(g)

        pl.addStretch(1)
        self.valid = QLabel()
        self.valid.setWordWrap(True)
        self.valid.setTextFormat(Qt.TextFormat.RichText)
        self.run_btn = QPushButton(f"Run {task}")
        self.run_btn.setObjectName("primary")
        self.run_btn.clicked.connect(self.run)
        split.addWidget(pinned_panel(panel, self.valid, self.run_btn))  # footer stays visible while the settings scroll

        self.tabs = QTabWidget()
        self.summary = QTextBrowser()
        self.tabs.addTab(self.summary, "Results summary")
        if task == "regression":
            names = ["Actual vs predicted", "Residuals", "Feature importance"]
        else:
            names = ["Confusion matrix", "Per-class scores", "Feature importance"]
        self.panels = [PlotPanel() for _ in names]
        for p, n in zip(self.panels, names):
            self.tabs.addTab(p, n)
        if task == "classification":
            self.pct = QCheckBox("Show confusion matrix as % of each actual class")
            self.panels[0].layout().insertWidget(0, self.pct)
            self.pct.toggled.connect(lambda _b: self._draw_plots())
        split.addWidget(self.tabs)
        split.setStretchFactor(1, 1)

        self.algo.currentTextChanged.connect(self._algo_changed)
        self.target.currentTextChanged.connect(self._target_changed)
        self.preds.selection_changed.connect(self.check)
        self.test.valueChanged.connect(lambda _v: self.check())
        state.data_changed.connect(self.reload)
        state.settings_changed.connect(self.check)
        self._algo_changed(self.algo.currentText())
        self.reload()

    # ----------------------------------------------------------------- setup
    def _algo_changed(self, name):
        spec = self.registry[name]
        self.algo_doc.setText(spec.description)
        self.params.set_params(spec.params)

    def reload(self):
        df = self.state.df
        self.banner.setVisible(df is None)
        self.run_btn.setEnabled(df is not None)
        self.seed_lbl.setText(f"Random seed: <b>{self.state.seed}</b> (shared; change it in the bar at the top)")
        self.result = None
        for p in self.panels:
            p.clear()
        if df is None:
            return
        self.summary.setHtml("<p>Choose the settings on the left and press <b>Run</b>. "
                             "(The dataset changed or was just loaded, so earlier results were cleared.)</p>")
        prev = self.target.currentText()
        self.target.blockSignals(True)
        self.target.clear()
        self.target.addItems(list(df.columns))
        self.target.setCurrentText(prev if prev in df.columns else self._suggest_target(df))
        self.target.blockSignals(False)
        self._default_predictors()

    def _suggest_target(self, df):
        for c in reversed(list(df.columns)):
            k = column_kind(df[c])
            if self.task == "regression" and k == "numeric" and df[c].nunique() > 10:
                return c
            if self.task == "classification" and k in ("categorical", "boolean") and 2 <= df[c].nunique() <= 20:
                return c
        return df.columns[-1]

    def _default_predictors(self):
        df, t = self.state.df, self.target.currentText()
        ids = identifier_candidates(df)
        keep = [c for c in df.columns if c != t and c not in ids and column_kind(df[c]) in ("numeric", "categorical", "boolean")]
        self.preds.set_columns(list(df.columns), keep)

    def _target_changed(self, _t):
        if self.state.has_data:
            self._default_predictors()

    def check(self):
        df = self.state.df
        if df is None:
            return None
        v = validate_supervised(df, self.target.currentText(), self.preds.checked(), self.task,
                                self.test.value() / 100, self.state.prep.missing_rows)
        self.valid.setText(validation_html(v))
        self.run_btn.setEnabled(v.ok)
        return v

    # ----------------------------------------------------------------- run
    def run(self):
        v = self.check()
        if v is None or not v.ok:
            return
        df, task, target = self.state.df, self.task, self.target.currentText()
        preds, algo, params = self.preds.checked(), self.algo.currentText(), self.params.values()
        test, seed, prep = self.test.value() / 100, self.state.seed, self.state.prep
        self.seed_lbl.setText(f"Random seed: <b>{seed}</b> (shared; change it in the bar at the top)")
        self.run_btn.setEnabled(False)
        self.run_task(self.state, lambda: models.run_supervised(df, task, target, preds, algo, params, prep, test, seed),
                      self._done, lambda _m: self.run_btn.setEnabled(True), f"Training {algo}…")

    def _done(self, res):
        self.result = res
        self.run_btn.setEnabled(True)
        self.summary.setHtml(report.supervised_html(res))
        self._draw_plots()
        self.tabs.setCurrentIndex(0)
        self.state.status.emit(f"{self.task.title()} finished: {res.algorithm}, {res.n_train:,} training / {res.n_test:,} test rows.")

    def _draw_plots(self):
        r = self.result
        if r is None:
            return
        if self.task == "regression":
            fns = [plots.actual_vs_predicted, plots.residual_plot, plots.importance_plot]
            for p, fn in zip(self.panels, fns):
                p.render(fn, r)
        else:
            self.panels[0].render(plots.confusion_matrix_plot, r, self.pct.isChecked())
            self.panels[1].render(plots.class_metrics_plot, r)
            self.panels[2].render(plots.importance_plot, r)
