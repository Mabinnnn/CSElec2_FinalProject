"""HTML summaries shown in the Results panes (plain-language, with settings and limitations)."""
from __future__ import annotations

import html


def _e(x):
    return html.escape(str(x))


def _table(rows, header=None):
    h = "".join(f"<th align='left' style='padding:0 14px 4px 0'>{_e(c)}</th>" for c in header) if header else ""
    body = "".join("<tr>" + "".join(f"<td style='padding:2px 14px 2px 0'>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table cellspacing='0'>{'<tr>' + h + '</tr>' if h else ''}{body}</table>"


def _list(items, color=None):
    if not items:
        return ""
    st = f" style='color:{color}'" if color else ""
    return "<ul>" + "".join(f"<li{st}>{_e(i)}</li>" for i in items) + "</ul>"


def _params(p):
    return ", ".join(f"{k} = {v}" for k, v in p.items()) or "default settings"


def supervised_html(r) -> str:
    reg = r.task == "regression"
    out = [f"<h2>{'Regression' if reg else 'Classification'} results – {_e(r.algorithm)}</h2>",
           f"<p><i>{_e(r.algo_description)}</i></p>", "<h3>Setup</h3>"]
    preds = ", ".join(r.predictors)
    out.append(_table([
        ["<b>Target</b>", _e(r.target)],
        [f"<b>Predictors ({len(r.predictors)})</b>", _e(preds)],
        ["<b>Algorithm settings</b>", _e(_params(r.params))],
        ["<b>Rows</b>", f"{r.n_input_rows:,} in dataset → {r.n_used:,} used"],
        ["<b>Training / test rows</b>", f"{r.n_train:,} / {r.n_test:,} (test = {r.test_size:.0%}"
                                        f"{', stratified by class' if not reg else ''})"],
        ["<b>Random seed</b>", f"{r.seed} (same seed + same data = same results)"],
    ]))
    out.append("<h3>Scores on the unseen test rows</h3>")
    rows = [[f"<b>{k}</b>", f"{v:,.4g}" if reg else f"{v:.1%}", f"{r.train_metrics[k]:,.4g}" if reg else f"{r.train_metrics[k]:.1%}"]
            for k, v in r.metrics.items()]
    out.append(_table(rows, ["Measure", "Test", "Training"]))
    if reg:
        m = r.metrics
        out.append(f"<p><b>In plain words:</b> predictions are off by about <b>{m['MAE']:,.4g}</b> on average (MAE; "
                   f"a model that always predicted the training average would be off by {r.baseline['MAE']:,.4g}). RMSE "
                   f"({m['RMSE']:,.4g}) punishes large mistakes more. R² = {m['R²']:.2f} means the predictors explain "
                   f"about {max(m['R²'], 0):.0%} of the variation in <i>{_e(r.target)}</i> on new data.</p>")
    else:
        m = r.metrics
        out.append(f"<p><b>In plain words:</b> the model labelled <b>{m['Accuracy']:.1%}</b> of unseen rows correctly. Always "
                   f"guessing the most common class ('{_e(r.baseline['class'])}') would give {r.baseline['Accuracy']:.1%}, so "
                   f"compare against that. Macro scores average the classes equally, so they reveal weak minority classes.</p>")
        out.append("<h3>Per-class scores</h3>" + _table(
            [[_e(a), f"{b:.2f}", f"{c:.2f}", f"{d:.2f}", int(e)] for a, b, c, d, e in r.per_class.itertuples(index=False)],
            ["Class", "Precision", "Recall", "F1", "Test rows"]))
    out.append("<h3>What was done to the data</h3>" + _list(r.prep_notes))
    if r.warnings:
        out.append("<h3 style='color:#b36b00'>Warnings</h3>" + _list(r.warnings, "#b36b00"))
    out.append("<h3>Limitations</h3><ul><li>Scores come from one random split; another seed or a small dataset can "
               "change them noticeably.</li><li>The model finds patterns, not causes: a predictor that helps prediction "
               "does not necessarily influence the target.</li><li>Results only apply to data that resembles this dataset.</li></ul>")
    return "".join(out)


def cluster_html(r) -> str:
    out = [f"<h2>Clustering results – {_e(r.algorithm)}</h2>", f"<p><i>{_e(r.algo_description)}</i></p>", "<h3>Setup</h3>",
           _table([["<b>Features</b>", _e(", ".join(r.features))],
                   ["<b>Algorithm settings</b>", _e(_params(r.params))],
                   ["<b>Rows</b>", f"{r.n_input_rows:,} in dataset → {r.n_used:,} used"],
                   ["<b>Random seed</b>", f"{r.seed}"]]),
           "<h3>Groups found</h3>",
           _table([[_e(a), f"{b:,}", f"{c}%"] for a, b, c in r.counts.itertuples(index=False)], ["Cluster", "Rows", "Share"])]
    q = []
    if r.silhouette is not None:
        s = r.silhouette
        word = "strong" if s > .7 else "reasonable" if s > .5 else "weak" if s > .25 else "very weak / overlapping"
        q.append(f"<b>Silhouette score:</b> {s:.3f} ({word} separation; ranges −1 to 1, higher is better). {_e(r.silhouette_note)}")
        q.append(f"<b>Davies–Bouldin index:</b> {r.davies_bouldin:.3f} (lower is better).")
    else:
        q.append(f"<b>Silhouette score:</b> {_e(r.silhouette_note)}")
    if r.inertia is not None:
        q.append(f"<b>Inertia:</b> {r.inertia:,.2f} (total squared distance to the cluster centres; only comparable between runs on the same data).")
    out.append("<h3>Cluster quality</h3>" + "<br>".join(q))
    out.append("<h3>Average of each feature per cluster (original units)</h3>" + r.profile.round(2).to_html(border=0, classes="p")
               .replace("<td>", "<td style='padding:2px 12px 2px 0'>").replace("<th>", "<th align='left' style='padding-right:12px'>"))
    out.append("<p>Compare these averages to describe each group in words (e.g. 'high income, high spending').</p>")
    out.append("<h3>What was done to the data</h3>" + _list(r.notes))
    if r.warnings:
        out.append("<h3 style='color:#b36b00'>Warnings</h3>" + _list(r.warnings, "#b36b00"))
    out.append("<h3>Limitations</h3><ul><li>Clustering has no 'right answer' to check against; the groups depend on the chosen "
               "features, scaling, algorithm and settings.</li><li>The groups describe similarity, not cause.</li></ul>")
    return "".join(out)
