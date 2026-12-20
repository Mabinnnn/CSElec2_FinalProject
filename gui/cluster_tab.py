"""Clustering tab (unsupervised: no target)."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QGroupBox, QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea,
                             QSplitter, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from core import models, plots, report
from core.data_loader import column_kind, identifier_candidates
from core.features import validate_clustering
from .widgets import ColumnChecklist, ParamForm, PlotPanel, banner, make_table, pinned_panel, validation_html
from .worker import TaskMixin


class ClusterTab(QWidget, TaskMixin):
    def __init__(self, state):
        super().__init__()
        self.state = state
        self.result = None
        outer = QVBoxLayout(self)
        self.banner = banner()
        outer.addWidget(self.banner)
        split = QSplitter(Qt.Orientation.Horizontal)
        outer.addWidget(split, 1)

        panel = QWidget()
        pl = QVBoxLayout(panel)
        intro = QLabel("Group similar rows <b>without a target</b>. Pick the numeric features that describe similarity and an "
                       "algorithm. There is no train/test split because nothing is being predicted.")
        intro.setWordWrap(True)
        pl.addWidget(intro)

        g = QGroupBox("1. Numeric features")
        gl = QVBoxLayout(g)
        self.feats = ColumnChecklist()
        gl.addWidget(self.feats)
        row = QHBoxLayout()
        for t, on in (("Tick all", True), ("Untick all", False)):
            b = QPushButton(t)
            b.clicked.connect(lambda _c, o=on: self.feats.set_all(o))
            row.addWidget(b)
        gl.addLayout(row)
        pl.addWidget(g)

        g = QGroupBox("2. Algorithm")
        gl = QVBoxLayout(g)
        self.algo = QComboBox()
        self.algo.addItems(list(models.CLUSTERERS))
        self.doc = QLabel()
        self.doc.setWordWrap(True)
        self.doc.setObjectName("muted")
        self.params = ParamForm()
        gl.addWidget(self.algo)
        gl.addWidget(self.doc)
        gl.addWidget(self.params)
        self.scan_btn = QPushButton("Suggest k (scan)")
        self.scan_btn.setToolTip("Tries several values of k and plots the elbow (inertia) and silhouette score to help you choose.")
        self.scan_btn.clicked.connect(self.scan)
        gl.addWidget(self.scan_btn)
        pl.addWidget(g)

        self.seed_lbl = QLabel()
        pl.addWidget(self.seed_lbl)
        pl.addStretch(1)
        self.valid = QLabel()
        self.valid.setWordWrap(True)
        self.valid.setTextFormat(Qt.TextFormat.RichText)
        self.run_btn = QPushButton("Run clustering")
        self.run_btn.setObjectName("primary")
        self.run_btn.clicked.connect(self.run)
        self.export_btn = QPushButton("Export cluster assignments (CSV)…")
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self.export)
        split.addWidget(pinned_panel(panel, self.valid, self.run_btn, self.export_btn))  # footer stays visible

        self.tabs = QTabWidget()
        self.summary = QTextBrowser()
        self.p_scatter, self.p_sizes, self.p_scan = PlotPanel(), PlotPanel(), PlotPanel()
        self.assign_view, self.assign_model = make_table()
        for w, n in ((self.summary, "Results summary"), (self.p_scatter, "Cluster plot"), (self.p_sizes, "Cluster sizes"),
                     (self.p_scan, "Choosing k"), (self.assign_view, "Assignments (first 200 rows)")):
            self.tabs.addTab(w, n)
        split.addWidget(self.tabs)
        split.setStretchFactor(1, 1)

        self.algo.currentTextChanged.connect(self._algo_changed)
        self.feats.selection_changed.connect(self.check)
        state.data_changed.connect(self.reload)
        state.settings_changed.connect(self.check)
        self._algo_changed(self.algo.currentText())
        self.reload()

    def _algo_changed(self, name):
        spec = models.CLUSTERERS[name]
        self.doc.setText(spec.description)
        self.params.set_params(spec.params)
        self.scan_btn.setVisible(name == "K-Means")

    def reload(self):
        df = self.state.df
        self.banner.setVisible(df is None)
        self.run_btn.setEnabled(df is not None)
        self.scan_btn.setEnabled(df is not None)
        self.export_btn.setEnabled(False)
        self.result = None
        self.seed_lbl.setText(f"Random seed: <b>{self.state.seed}</b> (shared; change it in the bar at the top)")
        for p in (self.p_scatter, self.p_sizes, self.p_scan):
            p.clear()
        self.assign_model.set_frame(None)
        if df is None:
            return
        self.summary.setHtml("<p>Choose features and press <b>Run clustering</b>. "
                             "(The dataset changed or was just loaded, so earlier results were cleared.)</p>")
        nums = [c for c in df.columns if column_kind(df[c]) == "numeric"]
        ids = identifier_candidates(df)
        self.feats.set_columns(nums, [c for c in nums if c not in ids])

    def check(self):
        if not self.state.has_data:
            return None
        v = validate_clustering(self.state.df, self.feats.checked(), self.state.prep.missing_rows)
        self.valid.setText(validation_html(v))
        self.run_btn.setEnabled(v.ok)
        self.scan_btn.setEnabled(v.ok)
        return v

    def run(self):
        v = self.check()
        if v is None or not v.ok:
            return
        df, feats, algo, params = self.state.df, self.feats.checked(), self.algo.currentText(), self.params.values()
        seed, prep = self.state.seed, self.state.prep
        self.seed_lbl.setText(f"Random seed: <b>{seed}</b> (shared; change it in the bar at the top)")
        self.run_btn.setEnabled(False)
        self.run_task(self.state, lambda: models.run_clustering(df, feats, algo, params, prep, seed), self._done,
                      lambda _m: self.run_btn.setEnabled(True), f"Clustering with {algo}…")

    def _done(self, res):
        self.result = res
        self.run_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        self.summary.setHtml(report.cluster_html(res))
        self.p_scatter.render(plots.cluster_scatter, res)
        self.p_sizes.render(plots.cluster_sizes, res)
        self.assign_model.set_frame(res.assignments)
        self.tabs.setCurrentIndex(0)
        self.state.status.emit(f"Clustering finished: {res.n_clusters} cluster(s) from {res.n_used:,} rows.")

    def scan(self):
        v = self.check()
        if v is None or not v.ok:
            return
        df, feats, seed, prep = self.state.df, self.feats.checked(), self.state.seed, self.state.prep
        self.run_task(self.state, lambda: models.scan_k(df, feats, prep, seed),
                      lambda s: (self.p_scan.render(plots.k_scan_plot, s), self.tabs.setCurrentWidget(self.p_scan)),
                      None, "Comparing different numbers of clusters…")

    def export(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save cluster assignments", "cluster_assignments.csv", "CSV files (*.csv)")
        if path:
            try:
                self.result.assignments.to_csv(path, index=True, index_label="row")
            except OSError as exc:
                QMessageBox.warning(self, "Could not save", str(exc))
