"""Shared application state (dataset, seed, preprocessing settings) with change signals."""
from __future__ import annotations

import pandas as pd
from PyQt6.QtCore import QObject, pyqtSignal

from core.config import DEFAULT_SEED
from core.preprocessing import PrepSettings


class AppState(QObject):
    dataset_loaded = pyqtSignal()
    data_changed = pyqtSignal()
    settings_changed = pyqtSignal()
    busy_changed = pyqtSignal(bool, str)
    status = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.original: pd.DataFrame | None = None
        self.df: pd.DataFrame | None = None
        self.name = ""
        self.seed = DEFAULT_SEED
        self.prep = PrepSettings()
        self.history: list[pd.DataFrame] = []
        self.log: list[str] = []

    @property
    def has_data(self) -> bool:
        return self.df is not None

    def load(self, df: pd.DataFrame, name: str):
        self.original, self.df, self.name = df, df, name
        self.history.clear()
        self.log = [f"Loaded '{name}' ({len(df):,} rows × {df.shape[1]} columns)."]
        self.dataset_loaded.emit()
        self.data_changed.emit()

    def apply(self, new_df: pd.DataFrame, message: str):
        self.history.append(self.df)
        self.history = self.history[-8:]
        self.df = new_df
        self.log.append(message)
        self.data_changed.emit()

    def undo(self) -> bool:
        if not self.history:
            return False
        self.df = self.history.pop()
        self.log.append("Undid the last step.")
        self.data_changed.emit()
        return True

    def reset(self):
        if self.original is not None:
            self.df, self.history = self.original, []
            self.log.append("Reset to the originally loaded data.")
            self.data_changed.emit()
