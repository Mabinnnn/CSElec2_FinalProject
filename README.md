# Desktop Data Analytics Application
CS 212 – Introduction to Computational Science · Final Project · 1st Sem AY 2026–2027

A desktop GUI (Python 3.11+, PyQt6, pandas, scikit-learn, matplotlib) that lets a non-programmer import a CSV,
inspect and prepare it, engineer features, run **regression, classification and clustering**, explore the data with charts,
and read an in-app manual – all without touching code.

## 1. Quick start
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows      (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python main.py
```
**Logos:** copy the approved images into `assets/` named so the file name *starts with* `sorsu` and `cict`
(e.g. `assets/sorsu_logo.png`, `assets/cict_logo.png`; png/jpg/svg). They appear in the window header.
Until the files exist a labelled "logo missing" circle is shown – **add the real logos before submitting.** Any filename containing `sorsu` or `cict` is picked up.

Run the tests (optional): `python -m pytest tests -q`   (GUI tests run headless).

## 2. Project layout
```
main.py                 entry point
DataAnalyticsApp.spec   PyInstaller recipe      build_windows.bat / build.sh / installer.iss   desktop-app build scripts
core/                   logic with NO GUI code (testable on its own)
  data_loader.py          CSV import, encoding/delimiter detection, type inference, identifier detection
  preprocessing.py        cleaning steps + leakage-free imputer/scaler/encoder pipeline builder
  features.py             feature engineering + validation of target/predictor choices
  models.py               algorithm registry; run_supervised / run_clustering / scan_k
  plots.py                all charts (matplotlib Figure functions that return plain-language explanations)
  report.py               HTML result summaries
gui/                    PyQt6 windows and tabs (data, preparation, explore, supervised, clustering, help)
assets/                 logos            sample_data/   synthetic demo datasets
scripts/make_sample_data.py   regenerates the demo data     tests/   pytest suite
```

## 3. Sample datasets (synthetic – no real or private records)
| File | Mode | Target | Notes |
|---|---|---|---|
| `regression_house_prices.csv` | Regression | `price` (numeric) | features: floor_area_m2, bedrooms, age_years (numeric), neighborhood, has_garage (categorical), date_listed (date → create a date part). `listing_id` = identifier. Contains missing values and 6 duplicate rows. |
| `classification_customer_churn.csv` | Classification | `churned` (Yes/No) | features: tenure_months, monthly_spend, support_calls (numeric), plan, region (categorical), signup_date (date). `customer_id` = identifier. Imbalanced (~28% Yes), some missing values. |
| `clustering_shopper_segments.csv` | Clustering | none | features: annual_income_k, spending_score, age, visits_per_month (numeric). `shopper_id` = identifier. Four built-in groups. |

## 4. How the requirements are met
| Requirement | Where |
|---|---|
| Import + inspection | Data tab: file picker, preview, counts, inferred types, missing summary, friendly errors for empty/corrupt/unsupported files |
| Cleaning / preprocessing | Preparation tab: placeholders, duplicates, drop rows/columns, type conversion, text tidy (logged with counts, undoable); imputation, scaling, encoding settings |
| Feature engineering | Preparation tab: date part, days since, log, sqrt, square, ratio, sum, difference, product |
| Target/predictor selection + validation | Regression/Classification tabs: live red/amber messages (target as predictor, identifiers, dates, free text, wrong target type …) |
| Regression | Linear, Ridge, Random Forest, Decision Tree, KNN · MAE, RMSE, R² · actual-vs-predicted, residuals, importance |
| Classification | Logistic, Random Forest, Decision Tree, KNN · accuracy, balanced acc., precision/recall/F1, baseline, confusion matrix, per-class chart; warnings for rare classes, imbalance, unusable split |
| Clustering | K-Means, Agglomerative, DBSCAN · counts, silhouette & Davies–Bouldin **only when defined**, profile table, 2-D plot (PCA with explanation for >2 features), k-scan, CSV export |
| Exploration | 6 chart types + summary statistics, all driven by the loaded data |
| In-app manual | Help / Manual tab (F1) |
| No leakage | `core/models.py::run_supervised` splits first; imputer, scaler and encoder sit inside one sklearn `Pipeline` fitted on training rows only (proved by `tests/test_core.py`) |
| Reproducibility | Seed 42 by default, editable in the top bar, printed in every result; same seed → identical results |
| Responsiveness | Analyses run in a worker thread with a progress bar |

## 5. Building the desktop application (.exe)
The program can be turned into a normal double-click desktop application that needs **no Python installed** on the user's PC.

**Windows (recommended):** double-click `build_windows.bat` (needs Python 3.11+ on the PATH). It creates a clean build
environment, installs the libraries, builds, and then runs a self-test of the finished program. Result:
`dist\DataAnalyticsApp\DataAnalyticsApp.exe` (SorSU seal icon, no console window). Share the **whole** `dist\DataAnalyticsApp`
folder (zip it) – the exe needs the files beside it.

**Optional installer:** after the build, open `installer.iss` in [Inno Setup](https://jrsoftware.org/isinfo.php) and press
Compile to get `installer_output\DataAnalyticsApp_Setup.exe` with Start-menu/desktop shortcuts and an uninstaller.

**macOS/Linux:** `./build.sh` → `dist/DataAnalyticsApp/DataAnalyticsApp` (build on the OS you are targeting; PyInstaller cannot cross-compile).

`DataAnalyticsApp.exe --self-test` loads the logos and sample data and runs one regression, one classification and one
clustering analysis, then exits (code 0 = OK). Source + `requirements.txt` remain the required, reproducible run method.

## 6. Known limitations
Small samples and class imbalance make scores unstable; results show association, not causation; clustering has no ground truth;
datasets above ~200 MB are rejected; hierarchical clustering is limited to 15,000 rows; clustering uses numeric features only.

## 7. AI-use statement (DRAFT – edit so it matches what you actually did)

Tools used: [Claude (Anthropic), version/model if known] [add others, e.g., GitHub Copilot, ChatGPT, Codex, if you used them]

Parts of the project the tools assisted with:

Code generation/scaffolding: [e.g., initial GUI layout in Tkinter/PyQt, tab structure, file-picker and preview table]
Data preparation module: [e.g., drafting functions for missing-value handling, duplicate removal, scaling, and encoding, including the train/test-split-first ordering to avoid data leakage]
Machine-learning modules: [e.g., boilerplate for Linear Regression, Logistic Regression/Random Forest, and K-Means using scikit-learn; metric and plot code]
Debugging: [e.g., diagnosing errors with encoding of CSV files, column-type inference, or plot rendering]
Documentation: [e.g., helping draft the README, in-app manual text, and report outline]

Parts done without AI assistance: [e.g., choice of datasets, selection of algorithms and settings, the feature-engineering option, testing on sample data, interpreting results, and writing the report analysis]

Review and testing: All AI-generated code was read, run, and tested by the team. [Describe briefly what you did, e.g., "We tested the app on the supplied regression, classification, and clustering datasets and on a new CSV, checked that splitting occurs before fitting any imputer, scaler, or encoder, and fixed errors found during testing."] Where generated code was modified, [e.g., "we rewrote the missing-value handler to report the number of affected values"].

Individual contributions: [If working in a group, list who did what, e.g., "Member A: GUI and import; Member B: preprocessing and regression; Member C: classification, clustering, and manual." Each member can explain the architecture, preprocessing, algorithm choices, and evaluation.]

Limitations: AI-generated suggestions may contain errors; we verified outputs against
