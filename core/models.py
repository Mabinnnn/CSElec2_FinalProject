"""Algorithm registry and the end-to-end regression / classification / clustering runners.

Leakage control: for supervised tasks the data is split FIRST. Imputer, scaler and encoder live inside a
scikit-learn Pipeline together with the model, so `pipeline.fit(X_train, y_train)` learns every
transformation from the training rows only; the test rows are merely transformed.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix, davies_bouldin_score,
                             f1_score, mean_absolute_error, mean_squared_error, precision_recall_fscore_support,
                             precision_score, r2_score, recall_score, silhouette_score)
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from .features import check_split, validate_clustering, validate_supervised
from .errors import ValidationError
from .preprocessing import PrepSettings, SCALERS, build_preprocessor, make_imputer, normalize_X, split_columns


# ----------------------------------------------------------------------------- registry
@dataclass(frozen=True)
class Param:
    key: str
    label: str
    kind: str                       # int | float | choice
    default: Any
    min: float | None = None
    max: float | None = None
    step: float | None = None
    choices: tuple = ()
    help: str = ""


@dataclass(frozen=True)
class AlgoSpec:
    name: str
    factory: Callable[[dict, int], Any]
    params: tuple
    scale_sensitive: bool
    description: str


_DEPTH = Param("max_depth", "Max depth (0 = no limit)", "int", 0, 0, 50, 1, help="Deeper trees fit more detail but overfit more.")
_TREES = Param("n_estimators", "Number of trees", "int", 100, 10, 500, 10)
_K = Param("n_neighbors", "Neighbours (k)", "int", 5, 1, 50, 1, help="How many similar rows vote on each prediction.")
_CW = Param("class_weight", "Class weight", "choice", "none", choices=("none", "balanced"),
            help="'balanced' gives rare classes more importance.")
_cw = lambda p: None if p["class_weight"] == "none" else "balanced"  # noqa: E731
_d = lambda p: p["max_depth"] or None  # noqa: E731

REGRESSORS = {s.name: s for s in [
    AlgoSpec("Linear Regression", lambda p, s: LinearRegression(), (), True,
             "Fits a straight-line (flat plane) relationship. Simple and easy to interpret."),
    AlgoSpec("Ridge Regression", lambda p, s: Ridge(alpha=p["alpha"], random_state=s),
             (Param("alpha", "Regularisation (alpha)", "float", 1.0, 0.0001, 1000, 0.5,
                    help="Larger = simpler model, less overfitting."),), True,
             "Linear regression with a penalty on large coefficients; steadier when predictors are correlated."),
    AlgoSpec("Random Forest", lambda p, s: RandomForestRegressor(n_estimators=p["n_estimators"], max_depth=_d(p), random_state=s),
             (_TREES, _DEPTH), False, "Averages many decision trees. Captures curved and interacting effects."),
    AlgoSpec("Decision Tree", lambda p, s: DecisionTreeRegressor(max_depth=_d(p), random_state=s),
             (_DEPTH,), False, "One tree of yes/no splits. Easy to explain but unstable."),
    AlgoSpec("K-Nearest Neighbors", lambda p, s: KNeighborsRegressor(n_neighbors=p["n_neighbors"]),
             (_K,), True, "Predicts the average of the k most similar rows. Needs scaled features."),
]}
CLASSIFIERS = {s.name: s for s in [
    AlgoSpec("Logistic Regression", lambda p, s: LogisticRegression(C=p["C"], max_iter=p["max_iter"], class_weight=_cw(p), random_state=s),
             (Param("C", "Inverse regularisation (C)", "float", 1.0, 0.001, 1000, 0.5, help="Smaller C = stronger regularisation."),
              Param("max_iter", "Max iterations", "int", 1000, 100, 10000, 100), _CW), True,
             "Estimates class probabilities with a linear boundary. A strong, interpretable baseline."),
    AlgoSpec("Random Forest", lambda p, s: RandomForestClassifier(n_estimators=p["n_estimators"], max_depth=_d(p), class_weight=_cw(p), random_state=s),
             (_TREES, _DEPTH, _CW), False, "Many decision trees vote. Handles non-linear patterns."),
    AlgoSpec("Decision Tree", lambda p, s: DecisionTreeClassifier(max_depth=_d(p), class_weight=_cw(p), random_state=s),
             (_DEPTH, _CW), False, "One tree of yes/no questions. Easy to explain."),
    AlgoSpec("K-Nearest Neighbors", lambda p, s: KNeighborsClassifier(n_neighbors=p["n_neighbors"], weights=p["weights"]),
             (_K, Param("weights", "Vote weighting", "choice", "uniform", choices=("uniform", "distance"))), True,
             "Classifies a row like its k most similar training rows. Needs scaled features."),
]}
CLUSTERERS = {s.name: s for s in [
    AlgoSpec("K-Means", lambda p, s: KMeans(n_clusters=p["n_clusters"], n_init=10, random_state=s),
             (Param("n_clusters", "Number of clusters (k)", "int", 3, 2, 20, 1),), True,
             "Splits rows into k groups around centres. Finds round, similar-sized groups."),
    AlgoSpec("Agglomerative (hierarchical)", lambda p, s: AgglomerativeClustering(n_clusters=p["n_clusters"], linkage=p["linkage"]),
             (Param("n_clusters", "Number of clusters", "int", 3, 2, 20, 1),
              Param("linkage", "Linkage", "choice", "ward", choices=("ward", "complete", "average", "single"))), True,
             "Repeatedly merges the closest groups. Slower on large data."),
    AlgoSpec("DBSCAN (density-based)", lambda p, s: DBSCAN(eps=p["eps"], min_samples=p["min_samples"]),
             (Param("eps", "Neighbourhood radius (eps)", "float", 0.5, 0.01, 10, 0.05, help="In scaled units."),
              Param("min_samples", "Min points per core", "int", 5, 2, 100, 1)), True,
             "Finds dense regions and labels sparse points as noise. No need to choose k."),
]}


def default_params(spec: AlgoSpec) -> dict:
    return {p.key: p.default for p in spec.params}


def _natural(v):
    try:
        return (0, float(v))
    except ValueError:
        return (1, str(v))


# ----------------------------------------------------------------------------- supervised
@dataclass
class SupervisedResult:
    task: str
    algorithm: str
    params: dict
    algo_description: str
    seed: int
    test_size: float
    target: str
    predictors: list
    n_input_rows: int
    n_used: int
    n_train: int
    n_test: int
    metrics: dict
    train_metrics: dict
    baseline: dict
    prep_notes: list
    warnings: list
    y_test: np.ndarray
    y_pred: np.ndarray
    importance: pd.DataFrame | None = None
    classes: list = field(default_factory=list)
    confusion: np.ndarray | None = None
    per_class: pd.DataFrame | None = None
    class_counts: pd.DataFrame | None = None


def run_supervised(df, task, target, predictors, algo_name, params, settings: PrepSettings,
                   test_size=0.2, seed=42) -> SupervisedResult:
    v = validate_supervised(df, target, predictors, task, test_size, settings.missing_rows)
    if not v.ok:
        raise ValidationError(v.errors, v.warnings)
    notes, warns = [], list(v.warnings)
    registry = REGRESSORS if task == "regression" else CLASSIFIERS
    spec = registry[algo_name]
    params = {**default_params(spec), **(params or {})}

    data = df[list(predictors) + [target]].copy()
    n_in = len(data)
    miss_t = data[target].isna()
    if miss_t.any():
        data = data[~miss_t]
        notes.append(f"{int(miss_t.sum()):,} row(s) set aside because the target '{target}' is missing.")
    if settings.missing_rows == "drop_rows":
        before = len(data)
        data = data.dropna(subset=list(predictors))
        if before - len(data):
            notes.append(f"{before - len(data):,} row(s) dropped because a predictor value is missing (your chosen policy).")
    n_used = len(data)

    y = data[target]
    if task == "regression":
        y = pd.to_numeric(y).astype(float)
    else:
        y = y.astype(str)
        counts = y.value_counts()
        if counts.min() < 2 or len(counts) < 2:
            raise ValidationError("After removing rows, a class has fewer than 2 examples (or only one class remains). "
                                  "Use imputation instead of dropping rows, or choose another target.")
    probs = check_split(n_used, test_size, y.nunique() if task == "classification" else None)
    if probs:
        raise ValidationError(probs)
    X = normalize_X(data[list(predictors)])

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=test_size, random_state=seed,
                                              stratify=y if task == "classification" else None)
    num_cols, cat_cols = split_columns(X)
    use_scale = spec.scale_sensitive
    pre = build_preprocessor(num_cols, cat_cols, settings, scale=use_scale)
    est = spec.factory(params, seed)
    if "n_neighbors" in params and params["n_neighbors"] > len(X_tr):
        raise ValidationError(f"k = {params['n_neighbors']} is larger than the number of training rows ({len(X_tr)}).")
    pipe = Pipeline([("prep", pre), ("model", est)])

    miss_tr, miss_te = int(X_tr.isna().sum().sum()), int(X_te.isna().sum().sum())
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            pipe.fit(X_tr, y_tr)
        except ValueError as exc:
            raise ValidationError(f"The model could not be fitted: {exc}")
    for w in caught:
        if "converge" in str(w.message).lower():
            warns.append("The solver did not fully converge; raise 'Max iterations' or scale the data.")
            break
    y_pred, y_tr_pred = pipe.predict(X_te), pipe.predict(X_tr)

    # ---- preprocessing report
    n_feat = len(pre.get_feature_names_out())
    if settings.missing_rows == "impute":
        if miss_tr + miss_te:
            parts = []
            if num_cols:
                parts.append(f"numeric → {settings.num_impute.replace('zero', 'constant 0')}")
            if cat_cols:
                parts.append("categorical → " + ("most frequent" if settings.cat_impute == "most_frequent" else "label 'Missing'"))
            notes.append(f"Imputed {miss_tr:,} missing value(s) in training rows and {miss_te:,} in test rows "
                         f"({'; '.join(parts)}). Fill values were learned from the training rows only.")
        else:
            notes.append("No missing values in the selected predictors – imputation had nothing to do.")
    if num_cols:
        if use_scale and settings.scaling != "none":
            notes.append(f"Scaled {len(num_cols)} numeric column(s) with {settings.scaling} scaling, fitted on training rows only.")
        elif not use_scale and settings.scaling != "none":
            notes.append(f"Scaling skipped: {algo_name} is not sensitive to feature scale.")
    if cat_cols:
        kind = "one-hot encoded" if settings.encoding == "onehot" else "ordinal-encoded"
        notes.append(f"{len(cat_cols)} categorical column(s) {kind} (categories learned from training rows; "
                     "unseen test categories are ignored).")
    notes.append(f"The model sees {n_feat} input feature(s) after preprocessing.")

    # ---- importance (permutation, on original predictor columns, test set)
    importance = None
    try:
        idx = np.arange(len(X_te))
        if len(idx) > 2000:
            idx = np.random.RandomState(seed).choice(idx, 2000, replace=False)
        pi = permutation_importance(pipe, X_te.iloc[idx], y_te.iloc[idx], n_repeats=5, random_state=seed,
                                    scoring="r2" if task == "regression" else "accuracy")
        importance = pd.DataFrame({"Feature": X_te.columns, "Importance": pi.importances_mean,
                                   "Std": pi.importances_std}).sort_values("Importance", ascending=False).reset_index(drop=True)
    except Exception:  # noqa: BLE001
        warns.append("Feature importance could not be computed for this run.")

    res = SupervisedResult(task, algo_name, params, spec.description, seed, test_size, target, list(predictors),
                           n_in, n_used, len(X_tr), len(X_te), {}, {}, {}, notes, warns,
                           y_te.to_numpy(), np.asarray(y_pred), importance)
    if task == "regression":
        rm = lambda a, b: float(np.sqrt(mean_squared_error(a, b)))  # noqa: E731
        res.metrics = {"MAE": mean_absolute_error(y_te, y_pred), "RMSE": rm(y_te, y_pred), "R²": r2_score(y_te, y_pred)}
        res.train_metrics = {"MAE": mean_absolute_error(y_tr, y_tr_pred), "RMSE": rm(y_tr, y_tr_pred), "R²": r2_score(y_tr, y_tr_pred)}
        res.baseline = {"MAE": mean_absolute_error(y_te, np.full(len(y_te), y_tr.mean()))}
        if res.train_metrics["R²"] - res.metrics["R²"] > 0.2:
            warns.append("The model scores much better on training rows than on test rows (overfitting). "
                         "Try a simpler model or fewer predictors.")
    else:
        classes = sorted(y.unique(), key=_natural)
        res.classes = classes
        res.confusion = confusion_matrix(y_te, y_pred, labels=classes)
        p, r, f, s = precision_recall_fscore_support(y_te, y_pred, labels=classes, zero_division=0)
        res.per_class = pd.DataFrame({"Class": classes, "Precision": p, "Recall": r, "F1": f, "Test rows": s})
        res.class_counts = pd.DataFrame({"Class": classes, "Training rows": [int((y_tr == c).sum()) for c in classes],
                                         "Test rows": [int((y_te == c).sum()) for c in classes]})
        mk = lambda a, b: {  # noqa: E731
            "Accuracy": accuracy_score(a, b), "Balanced accuracy": balanced_accuracy_score(a, b),
            "Precision (macro)": precision_score(a, b, average="macro", zero_division=0),
            "Recall (macro)": recall_score(a, b, average="macro", zero_division=0),
            "F1 (macro)": f1_score(a, b, average="macro", zero_division=0)}
        res.metrics, res.train_metrics = mk(y_te, y_pred), mk(y_tr, y_tr_pred)
        maj = y_tr.value_counts().idxmax()
        res.baseline = {"Accuracy": float((y_te == maj).mean()), "class": maj}
        if res.train_metrics["Accuracy"] - res.metrics["Accuracy"] > 0.15:
            warns.append("Training accuracy is much higher than test accuracy (overfitting). Try a simpler model.")
        if res.metrics["Accuracy"] <= res.baseline["Accuracy"] + 0.01:
            warns.append(f"Accuracy is no better than always guessing '{maj}'. The predictors may not be informative.")
    return res


# ----------------------------------------------------------------------------- clustering
@dataclass
class ClusterResult:
    algorithm: str
    params: dict
    algo_description: str
    seed: int
    features: list
    n_input_rows: int
    n_used: int
    notes: list
    warnings: list
    labels: np.ndarray
    names: list
    counts: pd.DataFrame
    n_clusters: int
    n_noise: int
    silhouette: float | None
    silhouette_note: str
    davies_bouldin: float | None
    inertia: float | None
    profile: pd.DataFrame
    xy: np.ndarray
    axis_labels: tuple
    plot_note: str
    assignments: pd.DataFrame


def _prepare_cluster_data(df, features, settings: PrepSettings):
    v = validate_clustering(df, features, settings.missing_rows)
    if not v.ok:
        raise ValidationError(v.errors, v.warnings)
    notes, warns = [], list(v.warnings)
    data = df[list(features)].apply(pd.to_numeric, errors="coerce").astype(float)
    n_in = len(data)
    if settings.missing_rows == "drop_rows":
        data = data.dropna()
        if n_in - len(data):
            notes.append(f"{n_in - len(data):,} row(s) dropped because a selected feature is missing (your chosen policy).")
    miss = int(data.isna().sum().sum())
    imp = make_imputer(settings.num_impute, True)
    X_imp = imp.fit_transform(data)
    if miss:
        notes.append(f"Filled {miss:,} missing value(s) ({settings.num_impute.replace('zero', 'constant 0')}).")
    if settings.scaling != "none":
        Z = SCALERS[settings.scaling]().fit_transform(X_imp)
        notes.append(f"Features scaled ({settings.scaling}) so that no single feature dominates the distances.")
    else:
        Z = X_imp
        warns.append("Scaling is off: columns with large numbers will dominate the distances.")
    notes.append("No train/test split: clustering has no target, so every selected row is used and nothing is 'tested'.")
    return data, X_imp, Z, notes, warns, n_in


def run_clustering(df, features, algo_name, params, settings: PrepSettings, seed=42) -> ClusterResult:
    data, X_imp, Z, notes, warns, n_in = _prepare_cluster_data(df, features, settings)
    spec = CLUSTERERS[algo_name]
    params = {**default_params(spec), **(params or {})}
    n = len(data)
    if "n_clusters" in params and params["n_clusters"] >= n:
        raise ValidationError(f"{params['n_clusters']} clusters requested but only {n} rows are available.")
    if algo_name.startswith("Agglomerative") and n > 15000:
        raise ValidationError(f"Hierarchical clustering on {n:,} rows needs too much memory. Use K-Means or DBSCAN.")
    if algo_name.startswith("Agglomerative") and n > 5000:
        warns.append("Hierarchical clustering on many rows can be slow.")
    est = spec.factory(params, seed)
    try:
        labels = est.fit_predict(Z)
    except ValueError as exc:
        raise ValidationError(f"Clustering failed: {exc}")
    labels = np.asarray(labels)
    uniq = sorted(set(labels.tolist()) - {-1})
    n_noise = int((labels == -1).sum())
    names = [f"Cluster {c}" for c in uniq] + (["Noise"] if n_noise else [])
    sizes = [int((labels == c).sum()) for c in uniq] + ([n_noise] if n_noise else [])
    counts = pd.DataFrame({"Cluster": names, "Rows": sizes, "Share %": [round(100 * s / n, 1) for s in sizes]})

    valid = labels != -1
    sil = db = None
    k = len(uniq)
    if k < 2:
        sil_note = "Not defined: fewer than 2 clusters were found, so there is nothing to compare."
    elif valid.sum() <= k:
        sil_note = "Not defined: too few non-noise points."
    else:
        ss = min(5000, int(valid.sum())) if valid.sum() > 5000 else None
        sil = float(silhouette_score(Z[valid], labels[valid], sample_size=ss, random_state=seed))
        db = float(davies_bouldin_score(Z[valid], labels[valid]))
        sil_note = "Computed on non-noise points only." if n_noise else ""
    if n_noise:
        warns.append(f"DBSCAN marked {n_noise:,} row(s) as noise ({100 * n_noise / n:.1f}%). Raise eps or lower min points for fewer.")
    if algo_name.startswith("DBSCAN") and k == 0:
        warns.append("DBSCAN found no dense regions: every row is noise. Increase eps.")

    shown = np.array([f"Cluster {l}" if l != -1 else "Noise" for l in labels])
    prof = data.assign(_c=shown).groupby("_c").mean().reindex(names)
    prof.index.name = "Cluster"
    if len(features) == 2:
        xy = X_imp
        axis = (features[0], features[1])
        pnote = f"The plot shows your two selected features directly ({features[0]} on x, {features[1]} on y)."
    else:
        pca = PCA(n_components=2, random_state=seed)
        xy = pca.fit_transform(Z)
        ev = pca.explained_variance_ratio_
        axis = (f"Principal component 1 ({ev[0]:.0%} of variance)", f"Principal component 2 ({ev[1]:.0%} of variance)")
        pnote = (f"You selected {len(features)} features, which cannot be drawn on a flat plot. PCA combines them into two "
                 f"new axes that keep as much of the spread as possible; together they hold {ev.sum():.0%} of it. "
                 "Groups that overlap here may still be separate in the full feature space.")
    assign = data.copy()
    assign["Cluster"] = shown
    return ClusterResult(algo_name, params, spec.description, seed, list(features), n_in, n, notes, warns, labels, names,
                         counts, k, n_noise, sil, sil_note, db, float(est.inertia_) if hasattr(est, "inertia_") else None,
                         prof, np.asarray(xy), axis, pnote, assign)


def scan_k(df, features, settings: PrepSettings, seed=42, k_max=10) -> pd.DataFrame:
    """K-Means inertia and silhouette for k = 2..k_max (helps choose k)."""
    _, _, Z, _, _, _ = _prepare_cluster_data(df, features, settings)
    k_max = min(k_max, len(Z) - 1)
    if k_max < 2:
        raise ValidationError("Not enough rows to compare different numbers of clusters.")
    rows = []
    for k in range(2, k_max + 1):
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(Z)
        ss = 5000 if len(Z) > 5000 else None
        rows.append({"k": k, "Inertia": km.inertia_,
                     "Silhouette": silhouette_score(Z, km.labels_, sample_size=ss, random_state=seed)})
    return pd.DataFrame(rows)
