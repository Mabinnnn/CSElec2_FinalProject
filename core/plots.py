"""Matplotlib drawing functions. Each takes a Figure and returns a plain-language explanation string.

They use matplotlib's Figure object directly (no pyplot), so they work in the GUI and in tests.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import CICT_BLUE, GOLD, MAROON, MAROON_DARK, MAX_SCATTER_POINTS, SEAL_GRAY
from .data_loader import column_kind
from .errors import PlotError

import matplotlib as _mpl
from matplotlib.colors import LinearSegmentedColormap as _LSC

_mpl.rcParams.update({"axes.edgecolor": "#b3a8a8", "axes.titlecolor": MAROON, "axes.titleweight": "bold",
                      "axes.grid": True, "grid.color": "#ece6e6", "grid.linestyle": "-", "axes.axisbelow": True,
                      "axes.spines.top": False, "axes.spines.right": False,
                      "axes.prop_cycle": _mpl.cycler(color=[MAROON, GOLD, CICT_BLUE, "#2A9D8F", SEAL_GRAY])})

# SorSU colour maps: sequential (white -> maroon), diverging (CICT blue <- white -> maroon) and a gold -> maroon ramp.
CMAP_SEQ = _LSC.from_list("sorsu_seq", ["#fbf3f3", MAROON])
CMAP_DIV = _LSC.from_list("sorsu_div", [CICT_BLUE, "#f7f4f4", MAROON])
CMAP_HUE = _LSC.from_list("sorsu_hue", ["#e8c547", MAROON])

# Categorical palette: SorSU maroon and gold first, CICT blue third, then colours that stay distinguishable from them.
PALETTE = [MAROON, GOLD, CICT_BLUE, "#2A9D8F", SEAL_GRAY, "#E07B39", "#8E6C8A", "#9D755D", "#BAB0AC", MAROON_DARK]


def _ax(fig):
    fig.clear()
    return fig.add_subplot(111)


def _need_numeric(df, col, label="column"):
    if col not in df.columns:
        raise PlotError("Choose a column.")
    if column_kind(df[col]) != "numeric":
        raise PlotError(f"'{col}' is not numeric. Pick a numeric {label} for this chart.")
    s = pd.to_numeric(df[col], errors="coerce").dropna()
    if s.empty:
        raise PlotError(f"'{col}' has no values to plot.")
    return s


# ================================================================ exploration charts
def histogram(fig, df, col, bins=30):
    s = _need_numeric(df, col)
    ax = _ax(fig)
    ax.hist(s, bins=bins, color=PALETTE[0], edgecolor="white")
    ax.axvline(s.mean(), color=PALETTE[3], ls="--", lw=2, label=f"Mean = {s.mean():.4g}")
    ax.axvline(s.median(), color=PALETTE[2], ls=":", lw=2, label=f"Median = {s.median():.4g}")
    ax.set(title=f"Distribution of {col}", xlabel=col, ylabel="Number of rows")
    ax.legend()
    sk = s.skew()
    shape = ("roughly symmetric" if abs(sk) < 0.5 else
             f"skewed to the {'right (a few very large values)' if sk > 0 else 'left (a few very small values)'}")
    tip = " A log transform (Preparation → Feature engineering) can reduce strong skew." if abs(sk) > 1 else ""
    return (f"Each bar counts the rows whose {col} falls in a value range. The distribution is {shape}; mean "
            f"{s.mean():.4g}, median {s.median():.4g}, range {s.min():.4g} to {s.max():.4g}. "
            f"{len(df) - len(s):,} missing value(s) are not shown.{tip}")


def boxplot(fig, df, col, group=None):
    s = _need_numeric(df, col, "value column")
    ax = _ax(fig)
    if group and group in df.columns:
        sub = df[[col, group]].dropna()
        order = sub[group].astype(str).value_counts().index[:12]
        data = [pd.to_numeric(sub.loc[sub[group].astype(str) == g, col]) for g in order]
        ax.boxplot(data, patch_artist=True, boxprops=dict(facecolor="#EBCFCF"), medianprops=dict(color=PALETTE[3], lw=2))
        ax.set_xticks(range(1, len(order) + 1))
        ax.set_xticklabels(order, rotation=30 if len(order) > 4 else 0, ha="right" if len(order) > 4 else "center")
        ax.set(title=f"{col} by {group}", xlabel=group, ylabel=col)
        note = f"Each box covers the middle 50% of {col} for one {group} group; the line inside is its median. "
        if sub[group].nunique() > 12:
            note += "Only the 12 largest groups are shown. "
    else:
        ax.boxplot([s], patch_artist=True, boxprops=dict(facecolor="#EBCFCF"), medianprops=dict(color=PALETTE[3], lw=2))
        ax.set_xticks([1])
        ax.set_xticklabels([col])
        ax.set(title=f"Spread of {col}", ylabel=col)
        q1, q3 = s.quantile([.25, .75])
        out = int(((s < q1 - 1.5 * (q3 - q1)) | (s > q3 + 1.5 * (q3 - q1))).sum())
        note = (f"The box covers the middle 50% of values ({q1:.4g} to {q3:.4g}); the line is the median {s.median():.4g}. "
                f"{out:,} point(s) beyond the whiskers are possible outliers. ")
    return note + "Boxes that sit far apart indicate that the group affects the value."


def scatter(fig, df, x, y, hue=None):
    _need_numeric(df, x, "X column")
    _need_numeric(df, y, "Y column")
    cols = [x, y] + ([hue] if hue and hue in df.columns else [])
    sub = df[cols].copy()
    sub[x] = pd.to_numeric(sub[x], errors="coerce")
    sub[y] = pd.to_numeric(sub[y], errors="coerce")
    sub = sub.dropna()
    if len(sub) < 2:
        raise PlotError("Fewer than two complete rows – nothing to plot.")
    note_s = ""
    if len(sub) > MAX_SCATTER_POINTS:
        sub = sub.sample(MAX_SCATTER_POINTS, random_state=42)
        note_s = f" Only a random sample of {MAX_SCATTER_POINTS:,} points is drawn for speed."
    ax = _ax(fig)
    if hue and hue in sub.columns:
        if column_kind(df[hue]) == "numeric" and df[hue].nunique() > 12:
            sc = ax.scatter(sub[x], sub[y], c=sub[hue], cmap=CMAP_HUE, s=18, alpha=.8)
            fig.colorbar(sc, ax=ax, label=hue)
        else:
            for i, (g, part) in enumerate(sub.groupby(sub[hue].astype(str))):
                if i >= 12:
                    break
                ax.scatter(part[x], part[y], s=18, alpha=.75, color=PALETTE[i % 10], label=str(g))
            ax.legend(title=hue, fontsize=8)
    else:
        ax.scatter(sub[x], sub[y], s=18, alpha=.7, color=PALETTE[0], label="Rows")
    r = sub[x].corr(sub[y])
    if sub[x].nunique() > 1:
        m, b = np.polyfit(sub[x], sub[y], 1)
        xs = np.array([sub[x].min(), sub[x].max()])
        ax.plot(xs, m * xs + b, color="black", ls="--", lw=1.5, label=f"Trend line (r = {r:.2f})")
        if not hue:
            ax.legend()
    ax.set(title=f"{y} versus {x}", xlabel=x, ylabel=y)
    strength = "very weak" if abs(r) < .2 else "weak" if abs(r) < .4 else "moderate" if abs(r) < .7 else "strong"
    direction = "positive (both rise together)" if r > 0 else "negative (one falls as the other rises)"
    return (f"Each dot is one row. The correlation r = {r:.2f} is a {strength} {direction} straight-line relationship. "
            f"Correlation does not prove that one column causes the other.{note_s}")


def bar_counts(fig, df, col, top_n=15):
    if col not in df.columns:
        raise PlotError("Choose a column.")
    vc = df[col].dropna().astype(str).value_counts()
    if vc.empty:
        raise PlotError(f"'{col}' has no values.")
    shown = vc.head(top_n)
    ax = _ax(fig)
    bars = ax.barh(shown.index[::-1], shown.values[::-1], color=PALETTE[0])
    ax.bar_label(bars, padding=3, fontsize=8)
    ax.set(title=f"Most common values of {col}", xlabel="Number of rows", ylabel=col)
    more = f" {len(vc) - top_n} less common value(s) are not shown." if len(vc) > top_n else ""
    return (f"Each bar counts the rows with that value of {col}. '{vc.index[0]}' is the most common "
            f"({100 * vc.iloc[0] / vc.sum():.1f}% of non-missing rows).{more} {df[col].isna().sum():,} missing value(s) are excluded.")


def correlation_heatmap(fig, df):
    num = [c for c in df.columns if column_kind(df[c]) == "numeric"][:30]
    if len(num) < 2:
        raise PlotError("Need at least two numeric columns for a correlation heatmap.")
    corr = df[num].corr()
    ax = _ax(fig)
    im = ax.imshow(corr.values, cmap=CMAP_DIV, vmin=-1, vmax=1)
    ax.grid(False)  # grid lines would cut through the cells
    fig.colorbar(im, ax=ax, label="Pearson correlation (r)")
    ax.set_xticks(range(len(num)))
    ax.set_yticks(range(len(num)))
    ax.set_xticklabels(num, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(num, fontsize=8)
    if len(num) <= 12:
        for i in range(len(num)):
            for j in range(len(num)):
                v = corr.values[i, j]
                if pd.notna(v):
                    ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8, color="white" if abs(v) > .6 else "black")
    ax.set_title("Correlation between numeric columns")
    iu = np.triu_indices(len(num), 1)
    pairs = [(abs(corr.values[a, b]), num[a], num[b], corr.values[a, b]) for a, b in zip(*iu) if pd.notna(corr.values[a, b])]
    top = max(pairs) if pairs else None
    t = f" The strongest pair is {top[1]} and {top[2]} (r = {top[3]:.2f})." if top else ""
    return ("Red cells mean two columns rise together, blue cells mean one rises as the other falls, pale cells mean little "
            "linear relationship. Very high values between predictors suggest redundant information." + t)


def missing_bar(fig, df):
    pct = (df.isna().mean() * 100)
    pct = pct[pct > 0].sort_values()
    if pct.empty:
        raise PlotError("This dataset has no missing values.")
    ax = _ax(fig)
    bars = ax.barh(pct.index, pct.values, color=PALETTE[3])
    ax.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=8)
    ax.set(title="Missing values per column", xlabel="Percent of rows missing", ylabel="Column")
    ax.set_xlim(0, min(100, pct.max() * 1.2 + 1))
    return (f"{len(pct)} column(s) have gaps. '{pct.index[-1]}' has the most ({pct.iloc[-1]:.1f}%). Fill the gaps in the model "
            "preprocessing settings, drop sparse columns, or drop rows (Preparation tab).")


# ================================================================ supervised results
def actual_vs_predicted(fig, res):
    ax = _ax(fig)
    ax.scatter(res.y_test, res.y_pred, s=22, alpha=.7, color=PALETTE[0], label="Test rows")
    lo, hi = min(res.y_test.min(), res.y_pred.min()), max(res.y_test.max(), res.y_pred.max())
    ax.plot([lo, hi], [lo, hi], color=PALETTE[3], ls="--", lw=2, label="Perfect prediction")
    ax.set(title=f"Actual vs predicted – {res.algorithm}", xlabel=f"Actual {res.target}", ylabel=f"Predicted {res.target}")
    ax.legend()
    m = res.metrics
    return (f"Each dot is a test row the model never saw. Dots on the dashed line were predicted perfectly; the further a dot is "
            f"from it, the larger the error. R² = {m['R²']:.2f}, so the model accounts for about {max(m['R²'], 0):.0%} of the variation. "
            f"A curved or fan-shaped cloud means the model misses a pattern.")


def residual_plot(fig, res):
    resid = res.y_test - res.y_pred
    fig.clear()
    a1, a2 = fig.subplots(1, 2)
    a1.scatter(res.y_pred, resid, s=20, alpha=.7, color=PALETTE[0], label="Test rows")
    a1.axhline(0, color=PALETTE[3], ls="--", lw=2, label="Zero error")
    a1.set(title="Residuals vs predicted", xlabel=f"Predicted {res.target}", ylabel="Residual (actual − predicted)")
    a1.legend(fontsize=8)
    a2.hist(resid, bins=25, color=PALETTE[1], edgecolor="white")
    a2.axvline(0, color="black", ls="--")
    a2.set(title="Distribution of residuals", xlabel="Residual (actual − predicted)", ylabel="Number of test rows")
    bias = "tends to under-predict" if resid.mean() > 0 else "tends to over-predict"
    return (f"A residual is the prediction error. A healthy model scatters evenly around zero with no pattern. Funnels or curves "
            f"signal missing structure. The average residual is {resid.mean():.4g} (the model {bias} slightly); typical error "
            f"size (MAE) is {res.metrics['MAE']:.4g}.")


def importance_plot(fig, res, top=15):
    imp = res.importance
    if imp is None or imp.empty:
        raise PlotError("Feature importance is not available for this run.")
    d = imp.head(top).iloc[::-1]
    ax = _ax(fig)
    ax.barh(d["Feature"], d["Importance"], xerr=d["Std"], color=PALETTE[2], error_kw=dict(ecolor="#555", lw=1))
    metric = "R²" if res.task == "regression" else "accuracy"
    ax.set(title=f"Which predictors matter most ({res.algorithm})", xlabel=f"Drop in test {metric} when the column is shuffled",
           ylabel="Predictor")
    best = imp.iloc[0]
    return (f"Permutation importance: each predictor's values are shuffled in the test set and the loss in {metric} is measured. "
            f"Longer bars mean the model relies on that predictor more; '{best['Feature']}' matters most here. Bars near zero "
            "(or negative) add nothing. Importance describes the model, not cause and effect.")


def confusion_matrix_plot(fig, res, percent=False):
    cm = res.confusion.astype(float)
    if percent:
        cm = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1) * 100
    k = len(res.classes)
    ax = _ax(fig)
    im = ax.imshow(cm, cmap=CMAP_SEQ)
    ax.grid(False)
    fig.colorbar(im, ax=ax, label="% of actual class" if percent else "Number of test rows")
    ax.set_xticks(range(k))
    ax.set_yticks(range(k))
    ax.set_xticklabels(res.classes, rotation=45 if k > 4 else 0, ha="right" if k > 4 else "center")
    ax.set_yticklabels(res.classes)
    fs = 10 if k <= 6 else 7
    for i in range(k):
        for j in range(k):
            ax.text(j, i, f"{cm[i, j]:.0f}{'%' if percent else ''}", ha="center", va="center", fontsize=fs,
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set(title=f"Confusion matrix – {res.algorithm}", xlabel="Predicted class", ylabel="Actual class")
    acc = res.metrics["Accuracy"]
    return (f"Rows are the true classes and columns are the model's predictions, so the diagonal holds the correct answers. "
            f"Overall accuracy is {acc:.1%} (always guessing '{res.baseline['class']}' would score {res.baseline['Accuracy']:.1%}). "
            "Large off-diagonal numbers show which classes get confused.")


def class_metrics_plot(fig, res):
    d, k = res.per_class, len(res.per_class)
    ax = _ax(fig)
    x = np.arange(k)
    for i, m in enumerate(["Precision", "Recall", "F1"]):
        ax.bar(x + (i - 1) * .27, d[m], .27, label=m, color=PALETTE[i])
    ax.set_xticks(x)
    ax.set_xticklabels(d["Class"], rotation=45 if k > 4 else 0, ha="right" if k > 4 else "center")
    ax.set(title="Per-class scores on the test set", xlabel="Class", ylabel="Score (0 to 1)", ylim=(0, 1.05))
    ax.legend()
    return ("Precision = of the rows predicted as this class, how many really are. Recall = of the rows that really are this class, "
            "how many were found. F1 balances both. A class with low recall is being missed; this is common for rare classes.")


# ================================================================ clustering
def cluster_scatter(fig, res):
    ax = _ax(fig)
    labels = res.labels
    for i, c in enumerate(sorted(set(labels.tolist()) - {-1})):
        m = labels == c
        ax.scatter(res.xy[m, 0], res.xy[m, 1], s=24, alpha=.75, color=PALETTE[i % 10], label=f"Cluster {c} ({m.sum()})")
        ax.scatter(*res.xy[m].mean(axis=0), marker="X", s=140, color=PALETTE[i % 10], edgecolor="black", zorder=5)
    if (labels == -1).any():
        m = labels == -1
        ax.scatter(res.xy[m, 0], res.xy[m, 1], s=24, color="#999", marker="x", label=f"Noise ({m.sum()})")
    ax.set(title=f"Clusters found by {res.algorithm}", xlabel=res.axis_labels[0], ylabel=res.axis_labels[1])
    ax.legend(fontsize=8)
    return res.plot_note + " Each colour is one group; the large X marks a group's centre."


def cluster_sizes(fig, res):
    ax = _ax(fig)
    c = res.counts
    cols = [PALETTE[i % 10] if n != "Noise" else "#999" for i, n in enumerate(c["Cluster"])]
    bars = ax.bar(c["Cluster"], c["Rows"], color=cols)
    ax.bar_label(bars, labels=[f"{r}\n({s}%)" for r, s in zip(c["Rows"], c["Share %"])], fontsize=8)
    ax.set(title="Rows per cluster", xlabel="Cluster", ylabel="Number of rows")
    ax.margins(y=.15)
    return ("Bar heights show how many rows each group holds. Very small groups can be outliers; one huge group can mean "
            "the settings are too coarse.")


def k_scan_plot(fig, scan):
    fig.clear()
    ax = fig.add_subplot(111)
    ax2 = ax.twinx()
    l1 = ax.plot(scan["k"], scan["Inertia"], "o-", color=PALETTE[0], label="Inertia (lower = tighter groups)")
    l2 = ax2.plot(scan["k"], scan["Silhouette"], "s--", color=PALETTE[1], label="Silhouette (higher = better separated)")
    ax.set(title="Choosing the number of clusters (K-Means)", xlabel="Number of clusters (k)", ylabel="Inertia")
    ax2.set_ylabel("Silhouette score")
    ax.set_xticks(scan["k"])
    ax.legend(l1 + l2, [l.get_label() for l in l1 + l2], fontsize=8, loc="upper center")
    best = scan.loc[scan["Silhouette"].idxmax()]
    return (f"Look for the 'elbow' where inertia stops falling quickly, and for a high silhouette. The silhouette peaks at "
            f"k = {int(best['k'])} ({best['Silhouette']:.2f}). Treat this as a hint, not a rule: choose the k that makes sense for your data.")
