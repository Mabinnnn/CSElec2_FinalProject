"""Preparation tab: cleaning, feature engineering and leakage-free model preprocessing settings."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                             QFrame, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSplitter, QVBoxLayout, QWidget)

from core import features, preprocessing as pp
from core.data_loader import column_kind
from core.errors import ValidationError
from .widgets import ColumnChecklist, banner, make_compact, make_table


def _btn(text, slot, primary=False):
    b = QPushButton(text)
    b.clicked.connect(slot)
    if primary:
        b.setObjectName("primary")
    return b


def _note(text):
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setObjectName("muted")
    return lab


class PrepTab(QWidget):
    def __init__(self, state):
        super().__init__()
        self.state = state
        outer = QVBoxLayout(self)
        self.banner = banner()
        outer.addWidget(self.banner)
        split = QSplitter(Qt.Orientation.Horizontal)
        outer.addWidget(split, 1)

        panel = QWidget()
        pl = QVBoxLayout(panel)
        pl.addWidget(self._clean_box())
        pl.addWidget(self._fe_box())
        pl.addWidget(self._model_box())
        pl.addStretch(1)
        make_compact(panel, wrap_all_forms=True)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(panel)
        scroll.setMinimumWidth(440)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        # Only appears if the window is squeezed narrower than the controls can fit; never hides controls.
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        split.addWidget(scroll)

        right = QWidget()
        rl = QVBoxLayout(right)
        top = QHBoxLayout()
        top.addWidget(QLabel("<b>Working dataset</b> (first 200 rows)"))
        top.addStretch(1)
        top.addWidget(_btn("Undo last step", self.undo))
        top.addWidget(_btn("Reset to original data", self.reset))
        rl.addLayout(top)
        self.view, self.model = make_table()
        rl.addWidget(self.view, 3)
        rl.addWidget(QLabel("<b>Log of what was done</b> (rows / values affected)"))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        rl.addWidget(self.log, 2)
        split.addWidget(right)
        split.setStretchFactor(1, 1)
        split.setSizes([560, 720])  # settings pane starts roomy; the table/log pane takes the rest
        state.data_changed.connect(self.refresh)
        self.refresh()

    # ------------------------------------------------------------------ builders
    def _clean_box(self):
        g = QGroupBox("1. Cleaning")
        v = QVBoxLayout(g)
        v.addWidget(_note("Applied immediately. These steps work row by row and learn nothing from the data, so doing them before the "
                          "train/test split cannot leak information. Every step is logged and can be undone."))
        row = QHBoxLayout()
        self.tokens = QLineEdit("?, N/A, NA, null, -, --")
        row.addWidget(self.tokens)
        row.addWidget(_btn("Replace", self.do_placeholders))
        v.addWidget(QLabel("Placeholder text that really means 'missing':"))
        v.addLayout(row)

        self.dup_label = QLabel()
        row = QHBoxLayout()
        row.addWidget(self.dup_label, 1)
        row.addWidget(_btn("Remove duplicates", self.do_duplicates))
        v.addLayout(row)

        # Each control group is a caption line followed by short rows, so no row needs more than a couple of widgets
        # side by side. Wide single-row layouts were what made this panel clip on some fonts / screen sizes.
        self.miss_col = QComboBox()
        v.addWidget(QLabel("Drop rows that are missing a value in:"))
        row = QHBoxLayout()
        row.addWidget(self.miss_col, 1)
        row.addWidget(_btn("Drop rows", self.do_drop_rows))
        v.addLayout(row)

        self.sparse = QDoubleSpinBox()
        self.sparse.setRange(1, 99)
        self.sparse.setValue(50)
        self.sparse.setSuffix(" %")
        v.addWidget(QLabel("Drop columns with more than this share of missing values:"))
        row = QHBoxLayout()
        row.addWidget(self.sparse)
        row.addStretch(1)
        row.addWidget(_btn("Drop columns", self.do_sparse))
        v.addLayout(row)

        v.addWidget(QLabel("Drop chosen columns (e.g. identifiers):"))
        self.drop_list = ColumnChecklist()
        self.drop_list.setMaximumHeight(120)
        v.addWidget(self.drop_list)
        v.addWidget(_btn("Drop ticked columns", self.do_drop_cols))

        self.conv_col, self.conv_to = QComboBox(), QComboBox()
        self.conv_to.addItems(["Number", "Date-time", "Text / category"])
        v.addWidget(QLabel("Convert a column to another type:"))
        v.addWidget(self.conv_col)
        row = QHBoxLayout()
        row.addWidget(QLabel("to"))
        row.addWidget(self.conv_to, 1)
        row.addWidget(_btn("Convert", self.do_convert))
        v.addLayout(row)

        self.txt_col, self.lower = QComboBox(), QCheckBox("lower-case")
        self.lower.setChecked(True)
        v.addWidget(QLabel("Tidy text (trim spaces, fix case) in:"))
        v.addWidget(self.txt_col)
        row = QHBoxLayout()
        row.addWidget(self.lower)
        row.addStretch(1)
        row.addWidget(_btn("Tidy", self.do_text))
        v.addLayout(row)
        return g

    def _fe_box(self):
        g = QGroupBox("2. Feature engineering")
        f = QFormLayout(g)
        self.fe_kind = QComboBox()
        self.fe_kind.addItems(list(features.FEATURE_TYPES))
        self.fe_a, self.fe_b = QComboBox(), QComboBox()
        self.fe_opt, self.fe_ref = QComboBox(), QLineEdit("2024-01-01")
        self.fe_opt.addItems(features.DATE_PARTS)
        self.fe_name = QLineEdit()
        self.fe_name.setPlaceholderText("(automatic name)")
        self.fe_doc = _note("")
        self.lbl_a, self.lbl_b, self.lbl_opt, self.lbl_ref = QLabel("Column:"), QLabel("Column B:"), QLabel("Date part:"), QLabel("Reference date:")
        f.addRow(_note("Creates a new column from existing ones."))
        f.addRow("Feature type:", self.fe_kind)
        f.addRow(self.fe_doc)
        f.addRow(self.lbl_a, self.fe_a)
        f.addRow(self.lbl_b, self.fe_b)
        f.addRow(self.lbl_opt, self.fe_opt)
        f.addRow(self.lbl_ref, self.fe_ref)
        f.addRow("New column name:", self.fe_name)
        f.addRow(_btn("Create feature", self.do_feature, True))
        self.fe_kind.currentIndexChanged.connect(self._fe_update)
        return g

    def _model_box(self):
        g = QGroupBox("3. Model preprocessing")
        f = QFormLayout(g)
        f.addRow(_note("Fitted on TRAINING rows only. Used inside every Regression, Classification and Clustering run. For supervised tasks the data is split "
                       "first and these steps learn only from the training part, then are applied to the test part – so test "
                       "rows never influence them. Steps apply only to columns that need them (e.g. scaling only to numbers)."))
        self.c_missing = self._combo(pp.MISSING_ROWS_OPTIONS, "missing_rows")
        self.c_num = self._combo(pp.NUM_IMPUTE_OPTIONS, "num_impute")
        self.c_cat = self._combo(pp.CAT_IMPUTE_OPTIONS, "cat_impute")
        self.c_scale = self._combo(pp.SCALING_OPTIONS, "scaling")
        self.c_enc = self._combo(pp.ENCODING_OPTIONS, "encoding")
        f.addRow("Missing values:", self.c_missing)
        f.addRow("Fill numeric gaps with:", self.c_num)
        f.addRow("Fill category gaps with:", self.c_cat)
        f.addRow("Scale numeric columns:", self.c_scale)
        f.addRow("Encode categories:", self.c_enc)
        f.addRow(_note("Tree-based models (Random Forest, Decision Tree) do not need scaling, so it is skipped for them and "
                       "reported in the results."))
        return g

    def _combo(self, options, attr):
        c = QComboBox()
        c.addItems(list(options))
        cur = getattr(self.state.prep, attr)
        c.setCurrentText(next(k for k, v in options.items() if v == cur))
        c.currentTextChanged.connect(lambda t, o=options, a=attr: (setattr(self.state.prep, a, o[t]), self.state.settings_changed.emit()))
        return c

    # ------------------------------------------------------------------ refresh
    def refresh(self):
        df = self.state.df
        self.banner.setVisible(df is None)
        if df is None:
            return
        cols = list(df.columns)
        text_cols = [c for c in cols if column_kind(df[c]) in ("categorical", "text")]
        for box, items, extra in ((self.miss_col, cols, "(any column)"), (self.conv_col, cols, None), (self.txt_col, text_cols, "(all text columns)"),
                                  (self.fe_a, cols, None), (self.fe_b, cols, None)):
            keep = box.currentText()
            box.blockSignals(True)
            box.clear()
            if extra:
                box.addItem(extra)
            box.addItems(items)
            if keep in items or keep == extra:
                box.setCurrentText(keep)
            box.blockSignals(False)
        self.drop_list.set_columns(cols, ())
        self.dup_label.setText(f"Duplicate rows found: <b>{pp.count_duplicates(df):,}</b>")
        self.model.set_frame(df)
        self.log.setPlainText("\n".join(f"{i + 1}. {m}" for i, m in enumerate(self.state.log)))
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())
        self._fe_update()

    def _fe_update(self):
        k = self.fe_kind.currentText()
        self.fe_doc.setText(features.FEATURE_TYPES[k])
        date = k in ("Date part", "Days since a date")
        for w, on in ((self.fe_b, k in features.BINARY), (self.lbl_b, k in features.BINARY), (self.fe_opt, k == "Date part"),
                      (self.lbl_opt, k == "Date part"), (self.fe_ref, k == "Days since a date"), (self.lbl_ref, k == "Days since a date")):
            w.setVisible(on)
        self.lbl_a.setText("Date column:" if date else "Column A:" if k in features.BINARY else "Numeric column:")

    # ------------------------------------------------------------------ actions
    def _run(self, fn):
        if not self.state.has_data:
            return
        try:
            res = fn(self.state.df)
        except ValidationError as exc:
            QMessageBox.warning(self, "Cannot do this", "\n".join(exc.errors))
            return
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Cannot do this", f"Unexpected problem: {exc}")
            return
        if res.affected == 0 and res.df is self.state.df:
            QMessageBox.information(self, "Nothing changed", res.message)
            return
        self.state.apply(res.df, res.message)

    def do_placeholders(self):
        self._run(lambda d: pp.replace_placeholders(d, self.tokens.text().split(",")))

    def do_duplicates(self):
        self._run(pp.remove_duplicates)

    def do_drop_rows(self):
        c = self.miss_col.currentText()
        self._run(lambda d: pp.drop_missing_rows(d, None if c.startswith("(") else c))

    def do_sparse(self):
        self._run(lambda d: pp.drop_sparse_columns(d, self.sparse.value()))

    def do_drop_cols(self):
        cols = self.drop_list.checked()
        self._run(lambda d: pp.drop_columns(d, cols))

    def do_convert(self):
        to = {"Number": "numeric", "Date-time": "datetime", "Text / category": "text"}[self.conv_to.currentText()]
        col = self.conv_col.currentText()
        self._run(lambda d: pp.convert_column(d, col, to))

    def do_text(self):
        c = self.txt_col.currentText()
        self._run(lambda d: pp.normalize_text(d, None if c.startswith("(") else c, self.lower.isChecked()))

    def do_feature(self):
        k = self.fe_kind.currentText()
        opt = self.fe_opt.currentText() if k == "Date part" else self.fe_ref.text().strip() if k == "Days since a date" else None

        def op(d):
            new, msg = features.engineer_feature(d, k, self.fe_a.currentText(), self.fe_b.currentText() or None, opt, self.fe_name.text())
            return pp.OpResult(new, msg, 1)
        self._run(op)
        self.fe_name.clear()

    def undo(self):
        if not self.state.undo():
            QMessageBox.information(self, "Undo", "There is nothing to undo.")

    def reset(self):
        if self.state.has_data:
            self.state.reset()
