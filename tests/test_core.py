"""Unit tests for the GUI-free logic: loading, validation, leakage, reproducibility, clustering metrics."""
import numpy as np
import pandas as pd
import pytest

from core import models
from core.data_loader import column_kind, identifier_candidates, load_csv
from core.errors import DataLoadError, ValidationError
from core.features import engineer_feature, validate_clustering, validate_supervised
from core.paths import sample_dir
from core.preprocessing import PrepSettings, remove_duplicates, replace_placeholders

S = PrepSettings()


def sample(name):
    return load_csv(sample_dir() / name).df


# ------------------------------------------------------------------ loading
def test_load_errors(tmp_path):
    with pytest.raises(DataLoadError):
        load_csv(tmp_path / "missing.csv")
    (tmp_path / "e.csv").write_text("")
    with pytest.raises(DataLoadError):
        load_csv(tmp_path / "e.csv")
    (tmp_path / "x.xlsx").write_bytes(b"PK")
    with pytest.raises(DataLoadError):
        load_csv(tmp_path / "x.xlsx")
    (tmp_path / "h.csv").write_text("a,b,c\n")
    with pytest.raises(DataLoadError):
        load_csv(tmp_path / "h.csv")
    (tmp_path / "r.csv").write_text("a,b\n1,2\n3,4,5,6\n")
    with pytest.raises(DataLoadError):
        load_csv(tmp_path / "r.csv")


def test_delimiter_and_encoding(tmp_path):
    (tmp_path / "s.csv").write_bytes("name;value\nJosé;1\nAna;2\n".encode("cp1252"))
    r = load_csv(tmp_path / "s.csv")
    assert list(r.df.columns) == ["name", "value"] and r.df.shape == (2, 2)


def test_type_inference_and_identifiers():
    df = sample("regression_house_prices.csv")
    assert column_kind(df["date_listed"]) == "datetime"
    assert column_kind(df["neighborhood"]) == "categorical"
    assert identifier_candidates(df).get("listing_id") == "strong"


# ------------------------------------------------------------------ cleaning / features
def test_cleaning_reports_counts():
    df = sample("regression_house_prices.csv")
    res = remove_duplicates(df)
    assert res.affected == 6 and len(res.df) == len(df) - 6
    d2 = pd.DataFrame({"a": ["1", "?", "3"], "b": ["x", "N/A", "z"]})
    r = replace_placeholders(d2, ["?", "N/A"])
    assert r.affected == 2 and pd.api.types.is_numeric_dtype(r.df["a"])


def test_feature_engineering():
    df = sample("regression_house_prices.csv")
    out, msg = engineer_feature(df, "Date part", "date_listed", option="month")
    assert out["date_listed_month"].between(1, 12).all()
    out, _ = engineer_feature(df, "Ratio A / B", "floor_area_m2", "bedrooms")
    assert "floor_area_m2_per_bedrooms" in out
    with pytest.raises(ValidationError):
        engineer_feature(df, "Log (log1p)", "neighborhood")
    with pytest.raises(ValidationError):
        engineer_feature(df, "Date part", "price")


# ------------------------------------------------------------------ validation
def test_validation_messages():
    df = sample("classification_customer_churn.csv")
    v = validate_supervised(df, "churned", ["churned", "plan"], "classification")
    assert any("also ticked as a predictor" in e for e in v.errors)
    v = validate_supervised(df, "tenure_months", ["plan"], "classification")
    assert any("looks continuous" in e or "categorical" in e for e in v.errors)
    v = validate_supervised(df, "churned", ["customer_id"], "classification")
    assert any("identifier" in e or "text values" in e for e in v.errors)
    v = validate_supervised(df, "churned", ["signup_date"], "classification")
    assert any("date" in e for e in v.errors)
    v = validate_supervised(df, "churned", ["plan"], "regression")
    assert any("numeric target" in e for e in v.errors)


def test_rare_class_and_bad_split():
    df = pd.DataFrame({"x": np.arange(40.0), "y": ["a"] * 38 + ["b", "c"]})
    v = validate_supervised(df, "y", ["x"], "classification")
    assert any("only 1 example" in e for e in v.errors)
    df2 = pd.DataFrame({"x": np.arange(25.0), "y": ["a", "b", "c", "d", "e"] * 5})
    v = validate_supervised(df2, "y", ["x"], "classification", test_size=0.1)
    assert any("classes" in e for e in v.errors)


def test_clustering_validation():
    df = sample("regression_house_prices.csv")
    assert not validate_clustering(df, ["neighborhood", "price"]).ok
    assert not validate_clustering(df, ["price"]).ok


# ------------------------------------------------------------------ no leakage
def test_preprocessing_learned_from_training_rows_only(monkeypatch):
    """The scaler/imputer inside the pipeline must be fitted on the training split, not the full data."""
    captured = {}
    from sklearn.pipeline import Pipeline
    orig = Pipeline.fit

    def spy(self, X, y=None, **kw):
        if "prep" in self.named_steps:
            captured["n_fit"] = len(X)
            captured["pipe"] = self
            captured["X_fit"] = X.copy()
        return orig(self, X, y, **kw)

    monkeypatch.setattr(Pipeline, "fit", spy)
    df = sample("regression_house_prices.csv")
    r = models.run_supervised(df, "regression", "price", ["floor_area_m2", "age_years", "neighborhood"],
                              "Linear Regression", {}, S, 0.25, 7)
    assert captured["n_fit"] == r.n_train < r.n_used
    scaler = captured["pipe"].named_steps["prep"].named_transformers_["num"].named_steps["scale"]
    xs = captured["X_fit"]["floor_area_m2"]
    train_mean = xs.fillna(xs.median()).mean()      # scaler sees the imputed training column
    full = df["floor_area_m2"]
    full_mean = full.fillna(full.median()).mean()
    assert scaler.mean_[0] == pytest.approx(train_mean)
    assert scaler.mean_[0] != pytest.approx(full_mean)
    imp = captured["pipe"].named_steps["prep"].named_transformers_["num"].named_steps["impute"]
    assert imp.statistics_[0] == pytest.approx(captured["X_fit"]["floor_area_m2"].median())


def test_reproducible_with_same_seed_and_different_with_other():
    df = sample("classification_customer_churn.csv")
    cols = ["tenure_months", "monthly_spend", "support_calls", "plan"]
    a = models.run_supervised(df, "classification", "churned", cols, "Random Forest", {}, S, 0.2, 42)
    b = models.run_supervised(df, "classification", "churned", cols, "Random Forest", {}, S, 0.2, 42)
    c = models.run_supervised(df, "classification", "churned", cols, "Random Forest", {}, S, 0.2, 43)
    assert a.metrics == b.metrics and (a.y_pred == b.y_pred).all()
    assert a.metrics != c.metrics


# ------------------------------------------------------------------ results
def test_regression_and_classification_results_are_real():
    h = sample("regression_house_prices.csv")
    r = models.run_supervised(h, "regression", "price", ["floor_area_m2", "bedrooms", "neighborhood"], "Ridge Regression", {}, S)
    assert r.n_train + r.n_test == r.n_used and {"MAE", "RMSE", "R²"} <= set(r.metrics)
    c = sample("classification_customer_churn.csv")
    r = models.run_supervised(c, "classification", "churned", ["tenure_months", "plan"], "Logistic Regression", {}, S)
    assert r.confusion.sum() == r.n_test and 0 <= r.metrics["Accuracy"] <= 1


def test_missing_rows_policy_and_target_missing_reported():
    h = sample("regression_house_prices.csv")
    h.loc[:4, "price"] = np.nan
    r = models.run_supervised(h, "regression", "price", ["floor_area_m2", "age_years"], "Linear Regression", {}, S)
    assert any("target" in n for n in r.prep_notes) and r.n_used == len(h) - 5
    r2 = models.run_supervised(h, "regression", "price", ["floor_area_m2", "age_years"], "Linear Regression", {},
                               PrepSettings(missing_rows="drop_rows"))
    assert r2.n_used < r.n_used and any("dropped" in n for n in r2.prep_notes)


def test_tree_models_skip_scaling_with_note():
    h = sample("regression_house_prices.csv")
    r = models.run_supervised(h, "regression", "price", ["floor_area_m2", "bedrooms"], "Random Forest", {}, S)
    assert any("Scaling skipped" in n for n in r.prep_notes)


def test_clustering_metrics_only_when_defined():
    s = sample("clustering_shopper_segments.csv")
    km = models.run_clustering(s, ["annual_income_k", "spending_score"], "K-Means", {"n_clusters": 4}, S)
    assert km.silhouette is not None and km.counts["Rows"].sum() == km.n_used and km.xy.shape == (km.n_used, 2)
    db = models.run_clustering(s, ["annual_income_k", "spending_score"], "DBSCAN (density-based)", {"eps": 0.01}, S)
    assert db.silhouette is None and "Not defined" in db.silhouette_note
    three = models.run_clustering(s, ["annual_income_k", "spending_score", "age"], "K-Means", {}, S)
    assert "PCA" in three.plot_note
    with pytest.raises(ValidationError):
        models.run_clustering(s, ["annual_income_k", "spending_score"], "K-Means", {"n_clusters": 400}, S)


def test_plots_render_without_gui():
    import io
    from matplotlib.figure import Figure
    from core import plots
    h = sample("regression_house_prices.csv")
    for fn, args in [(plots.histogram, ("price",)), (plots.scatter, ("floor_area_m2", "price")), (plots.correlation_heatmap, ())]:
        fig = Figure()
        assert fn(fig, h, *args)
        fig.savefig(io.BytesIO())
