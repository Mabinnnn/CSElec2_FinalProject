"""Run slow analyses in a background thread so the window stays responsive."""
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QMessageBox

from core.errors import ValidationError


class TaskThread(QThread):
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn):
        super().__init__()
        self._fn = fn

    def run(self):
        try:
            self.succeeded.emit(self._fn())
        except ValidationError as exc:
            self.failed.emit("\n".join("• " + e for e in exc.errors))
        except MemoryError:
            self.failed.emit("The computer ran out of memory. Try fewer rows or features.")
        except Exception as exc:  # noqa: BLE001 - never crash the GUI
            self.failed.emit(f"Unexpected problem: {type(exc).__name__}: {exc}")


class TaskMixin:
    """Mixin for QWidget tabs: `self.run_task(fn, on_ok, on_err, 'message')`."""
    _thread = None

    def run_task(self, state, fn, on_ok, on_err=None, message="Working…"):
        if self._thread is not None and self._thread.isRunning():
            return
        self._ok = on_ok
        self._err = on_err
        self._state_ref = state
        th = TaskThread(fn)
        th.succeeded.connect(self._task_ok)
        th.failed.connect(self._task_failed)
        th.finished.connect(self._task_done)
        self._thread = th
        state.busy_changed.emit(True, message)
        th.start()

    def _task_ok(self, result):
        try:
            self._ok(result)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Could not show results", f"{type(exc).__name__}: {exc}")

    def _task_failed(self, msg):
        if self._err:
            self._err(msg)
        QMessageBox.warning(self, "Cannot run this analysis", msg)

    def _task_done(self):
        self._state_ref.busy_changed.emit(False, "")
