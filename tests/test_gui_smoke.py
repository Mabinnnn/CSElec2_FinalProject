"""Drives the real window headlessly: load samples, run all three analyses, draw every chart."""
import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication, QMessageBox

from core.paths import sample_dir
from gui.main_window import MainWindow


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def wait(app, tab, timeout=60):
    t0 = time.time()
    while tab._thread is not None and tab._thread.isRunning() and time.time() - t0 < timeout:
        app.processEvents()
        time.sleep(0.01)
    for _ in range(20):
        app.processEvents()


@pytest.fixture
def win(app, monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: (_ for _ in ()).throw(AssertionError(a[1:])))
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    w = MainWindow()
    w.show()
    return w


def test_logos_present_in_header(win):
    assert win.findChild(type(win.ds_label), "logo_sorsu") is not None
    assert win.findChild(type(win.ds_label), "logo_cict") is not None


def test_full_workflow(app, win):
    t = {win.tabs.tabText(i): win.tabs.widget(i) for i in range(win.tabs.count())}
    data, prep, explore = t["1 · Data"], t["2 · Preparation"], t["3 · Explore"]
    reg, clf, clu = t["4 · Regression"], t["5 · Classification"], t["6 · Clustering"]

    data.load_path(str(sample_dir() / "regression_house_prices.csv"))
    assert win.state.has_data
    prep.do_duplicates()
    assert len(win.state.df) == 400
    prep.fe_kind.setCurrentText("Date part")
    prep.fe_a.setCurrentText("date_listed")
    prep.do_feature()
    assert "date_listed_year" in win.state.df.columns
    for chart in ["Histogram", "Box plot", "Scatter plot", "Bar chart (category counts)", "Correlation heatmap", "Missing values"]:
        explore.chart.setCurrentText(chart)
        assert explore.panel.explain.text()

    reg.target.setCurrentText("price")
    assert reg.run_btn.isEnabled()
    reg.run()
    wait(app, reg)
    assert reg.result is not None and reg.result.metrics["R²"] > 0.5

    data.load_path(str(sample_dir() / "classification_customer_churn.csv"))
    clf.target.setCurrentText("churned")
    clf.run()
    wait(app, clf)
    assert clf.result is not None and clf.result.confusion.sum() == clf.result.n_test
    clf.pct.setChecked(True)

    data.load_path(str(sample_dir() / "clustering_shopper_segments.csv"))
    clu.run()
    wait(app, clu)
    assert clu.result is not None and clu.result.n_clusters == 3
    clu.scan()
    wait(app, clu)


def test_bad_file_does_not_crash(app, win, tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: shown.append(a[2]))
    bad = tmp_path / "empty.csv"
    bad.write_text("")
    win.data_tab.load_path(str(bad))
    assert shown and not win.state.has_data


def test_settings_panels_are_not_clipped(app, win):
    """Every scrolling settings panel must be wide enough for its content (no half-visible buttons)."""
    from PyQt6.QtWidgets import QScrollArea
    from gui.theme import apply_palette
    app.setStyle("Fusion")  # the style the real app runs with; widget sizes differ between styles
    apply_palette(app)
    win.resize(1280, 820)
    checked = 0
    for i in range(win.tabs.count()):  # Qt only lays out the visible tab, so visit each one before measuring
        win.tabs.setCurrentIndex(i)
        for _ in range(10):
            app.processEvents()
        for sc in win.tabs.widget(i).findChildren(QScrollArea):
            content, visible = sc.widget().width(), sc.viewport().width()  # content wider than viewport = clipped controls
            assert content <= visible + 1, f"tab {i}: content is {content}px wide but only {visible}px visible"
            checked += 1
    assert checked >= 4


def test_welcome_screen_and_drag_drop(app, win, tmp_path):
    """Empty Data tab shows the welcome panel; dropping a CSV on the window loads it and reveals the preview."""
    from PyQt6.QtCore import QMimeData, QPointF, Qt, QUrl
    from PyQt6.QtGui import QDropEvent
    assert win.data_tab.stack.currentIndex() == 0
    f = tmp_path / "tiny.csv"
    f.write_text("a,b\n1,2\n3,4\n5,6\n")
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(f))])
    ev = QDropEvent(QPointF(10, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    win.dropEvent(ev)
    assert win.state.df is not None and list(win.state.df.columns) == ["a", "b"]
    assert win.data_tab.stack.currentIndex() == 1
    assert win.data_tab.stats["Rows"].text() == "3"
