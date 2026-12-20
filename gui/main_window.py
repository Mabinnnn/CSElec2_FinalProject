"""Main window: header with both logos, shared top bar (dataset + random seed), tabs, menu and status bar."""
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QColor, QFont, QIcon, QKeySequence, QPainter, QPixmap
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QProgressBar, QSpinBox,
                             QTabWidget, QVBoxLayout, QWidget)

from core.config import APP_TITLE, AUTHORS, COURSE, MAROON
from core.paths import assets_dir
from .cluster_tab import ClusterTab
from .data_tab import DataTab
from .explore_tab import ExploreTab
from .help_tab import HelpTab
from .prep_tab import PrepTab
from .state import AppState
from .supervised_tab import SupervisedTab
from .theme import STYLE, apply_palette

LOGO_HEIGHT = 64
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".svg"}


def find_logo(prefix: str):
    d = assets_dir()
    if d.exists():
        for p in sorted(d.iterdir()):
            if p.suffix.lower() in IMG_EXT and prefix in p.stem.lower():
                pm = QPixmap(str(p))
                if not pm.isNull():
                    return pm.scaled(LOGO_HEIGHT - 10, LOGO_HEIGHT - 10, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation), True
    return None, False


def placeholder_logo(label: str) -> QPixmap:
    size = LOGO_HEIGHT - 10
    pm = QPixmap(size, size)
    pm.fill(QColor("white"))
    p = QPainter(pm)
    p.setPen(QColor(MAROON))
    p.setFont(QFont("Arial", 9, QFont.Weight.Bold))
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, f"{label}\nlogo\nmissing")
    p.end()
    return pm


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_TITLE} – {COURSE}")
        self.resize(1280, 820)
        self.setStyleSheet(STYLE)
        self.state = AppState()
        self.missing_logos = []
        self.setAcceptDrops(True)  # drop a CSV anywhere on the window to open it

        central = QWidget()
        v = QVBoxLayout(central)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._header())
        v.addWidget(self._topbar())

        self.tabs = QTabWidget()
        self.data_tab = DataTab(self.state)
        self.help_tab = HelpTab()
        for w, n in ((self.data_tab, "1 · Data"), (PrepTab(self.state), "2 · Preparation"), (ExploreTab(self.state), "3 · Explore"),
                     (SupervisedTab(self.state, "regression"), "4 · Regression"),
                     (SupervisedTab(self.state, "classification"), "5 · Classification"),
                     (ClusterTab(self.state), "6 · Clustering"), (self.help_tab, "Help / Manual")):
            self.tabs.addTab(w, n)
        v.addWidget(self.tabs, 1)
        self.setCentralWidget(central)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(200)
        self.progress.setVisible(False)
        self.statusBar().addPermanentWidget(self.progress)
        self.statusBar().showMessage("Ready. Open a CSV file in the Data tab to begin.")
        self.state.busy_changed.connect(self._busy)
        self.state.status.connect(lambda m: self.statusBar().showMessage(m, 15000))
        self.state.dataset_loaded.connect(self._loaded)
        self._menu()
        if self.missing_logos:
            self.statusBar().showMessage("Logo file(s) not found in assets/: " + ", ".join(self.missing_logos)
                                         + " – add the approved logo images (see README).", 20000)

    # ------------------------------------------------------------------ pieces
    def _header(self):
        wrap = QWidget()
        wv = QVBoxLayout(wrap)
        wv.setContentsMargins(0, 0, 0, 0)
        wv.setSpacing(0)
        f = QFrame()
        f.setObjectName("header")
        h = QHBoxLayout(f)
        h.setContentsMargins(18, 7, 18, 7)

        def holder(prefix, name):
            pm, ok = find_logo(prefix)
            if not ok:
                self.missing_logos.append(name)
                pm = placeholder_logo(name)
            box = QFrame()
            box.setObjectName("logoHolder")
            box.setFixedSize(LOGO_HEIGHT, LOGO_HEIGHT)
            bl = QHBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            lab = QLabel()
            lab.setPixmap(pm)
            lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lab.setToolTip(f"{name} logo")
            lab.setObjectName(f"logo_{prefix}")
            bl.addWidget(lab)
            return box

        h.addWidget(holder("sorsu", "SorSU"))
        h.addStretch(1)
        mid = QVBoxLayout()
        t = QLabel(APP_TITLE)
        t.setObjectName("title")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s = QLabel(f"{COURSE}  \u2022  Sorsogon State University, College of Information and Communications Technology")
        s.setObjectName("subtitle")
        s.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mid.addWidget(t)
        mid.addWidget(s)
        h.addLayout(mid)
        h.addStretch(1)
        h.addWidget(holder("cict", "CICT"))
        wv.addWidget(f)
        bar = QFrame()
        bar.setObjectName("goldbar")
        wv.addWidget(bar)
        return wrap

    def _topbar(self):
        f = QFrame()
        f.setObjectName("topbar")
        h = QHBoxLayout(f)
        h.setContentsMargins(12, 4, 12, 4)
        self.ds_label = QLabel("No dataset loaded")
        h.addWidget(self.ds_label)
        h.addStretch(1)
        h.addWidget(QLabel("Random seed"))
        self.seed = QSpinBox()
        self.seed.setRange(0, 999999)
        self.seed.setValue(self.state.seed)
        self.seed.setToolTip("Controls the train/test split and every random algorithm. Same seed = same results.")
        self.seed.valueChanged.connect(self._seed)
        h.addWidget(self.seed)
        return f

    def _menu(self):
        mb = self.menuBar()
        fm = mb.addMenu("&File")
        a = QAction("&Open CSV…", self, shortcut=QKeySequence.StandardKey.Open, triggered=lambda: (self.tabs.setCurrentIndex(0), self.data_tab.open_dialog()))
        fm.addAction(a)
        fm.addAction(QAction("E&xit", self, shortcut=QKeySequence.StandardKey.Quit, triggered=self.close))
        hm = mb.addMenu("&Help")
        hm.addAction(QAction("User &manual", self, shortcut=QKeySequence.StandardKey.HelpContents,
                             triggered=lambda: self.tabs.setCurrentWidget(self.help_tab)))
        hm.addAction(QAction("&About", self, triggered=self._about))

    # ------------------------------------------------------------------ drag and drop
    @staticmethod
    def _dropped_csv(event):
        for u in event.mimeData().urls():
            p = u.toLocalFile()
            if p and p.lower().endswith((".csv", ".tsv", ".txt")):
                return p
        return None

    def dragEnterEvent(self, event):
        if self._dropped_csv(event):
            event.acceptProposedAction()
            self.setProperty("dragging", True)
            self.style().unpolish(self)
            self.style().polish(self)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setProperty("dragging", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event):
        self.dragLeaveEvent(event)
        path = self._dropped_csv(event)
        if path:
            event.acceptProposedAction()
            self.tabs.setCurrentIndex(0)
            self.data_tab.load_path(path)

    # ------------------------------------------------------------------ slots
    def _seed(self, v):
        self.state.seed = v
        self.state.settings_changed.emit()
        for t in (self.tabs.widget(i) for i in range(self.tabs.count())):
            if hasattr(t, "seed_lbl"):
                t.seed_lbl.setText(f"Random seed: <b>{v}</b> (shared; change it in the bar at the top)")

    def _loaded(self):
        s = self.state
        self.ds_label.setText(f"<b>{s.name}</b> &nbsp;·&nbsp; {len(s.df):,} rows × {s.df.shape[1]} columns")
        self.statusBar().showMessage(f"Loaded {s.name}.", 8000)

    def _busy(self, on, msg):
        self.progress.setVisible(on)
        if on:
            self.statusBar().showMessage(msg)

    def _about(self):
        QMessageBox.about(self, "About", f"<b>{APP_TITLE}</b><br>{COURSE}<br>Sorsogon State University – CICT<br><br>"
                                         f"Built with Python, PyQt6, pandas, scikit-learn and matplotlib.<br>{AUTHORS}")

    def closeEvent(self, ev):
        for i in range(self.tabs.count()):
            th = getattr(self.tabs.widget(i), "_thread", None)
            if th is not None and th.isRunning():
                th.wait(5000)
        super().closeEvent(ev)


def _self_test_analyses() -> None:
    """Tiny end-to-end run of regression, classification and clustering on the bundled sample data."""
    from core import models
    from core.data_loader import load_csv
    from core.paths import sample_dir
    from core.preprocessing import PrepSettings
    ps = PrepSettings()
    d = sample_dir()
    models.run_supervised(load_csv(d / "regression_house_prices.csv").df, "regression", "price",
                          ["floor_area_m2", "age_years", "neighborhood"], "Linear Regression", {}, ps, 0.2, 42)
    models.run_supervised(load_csv(d / "classification_customer_churn.csv").df, "classification", "churned",
                          ["tenure_months", "monthly_spend", "plan"], "Random Forest", {}, ps, 0.2, 42)
    models.run_clustering(load_csv(d / "clustering_shopper_segments.csv").df, ["annual_income_k", "spending_score"],
                          "K-Means", {"n_clusters": 3}, ps, 42)


def run():
    import sys
    if sys.platform == "win32":  # own taskbar identity/icon instead of being grouped under python.exe
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SorSU.CICT.DataAnalyticsApp")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    app.setStyle("Fusion")
    apply_palette(app)
    sorsu_pm, sorsu_ok = find_logo("sorsu")
    if sorsu_ok:
        app.setWindowIcon(QIcon(sorsu_pm))
    w = MainWindow()
    w.show()
    if "--self-test" in sys.argv:  # used by the build scripts to prove a packaged build starts and finds its assets
        from core.paths import sample_dir
        ok, why = (sorsu_ok and find_logo("cict")[1] and any(sample_dir().glob("*.csv"))
               and (assets_dir() / "ui" / "chevron_down_maroon.png").exists()), "logos, sample_data or UI icons missing"
        if ok:  # run one real analysis of each kind, which also proves scikit-learn/scipy were bundled correctly
            try:
                _self_test_analyses()
            except Exception as e:  # noqa: BLE001
                ok, why = False, f"analysis failed: {e!r}"
        print("SELF-TEST", "OK" if ok else f"FAILED ({why})")
        QTimer.singleShot(500, lambda: app.exit(0 if ok else 1))
    sys.exit(app.exec())
