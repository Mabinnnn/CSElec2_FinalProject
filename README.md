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

## 7. AI-use statement

Tools used: Claude (Anthropic), GitHub Copilot, ChatGPT, and Codex

Parts of the project the tools assisted with:

- **Code generation/scaffolding:** Initial PyQt6 GUI layout, tab structure, file picker, and preview table.
- **Data preparation:** Drafting functions for missing-value handling, duplicate removal, scaling, and encoding, including train/test-split-first ordering to avoid data leakage.
- **Machine-learning modules:** Boilerplate for Linear Regression, Logistic Regression, Random Forest, and K-Means using scikit-learn; metric and plot code.
- **Debugging:** Diagnosing CSV encoding, column-type inference, and plot-rendering errors.
- **Documentation:** Helping draft the README, in-app manual text, and report outline.

**Parts done without AI assistance:** Choice of datasets, selection of algorithms and settings, feature-engineering options, testing on sample data, interpretation of results, and writing the report analysis.

**Review and testing:** All AI-generated code was read, run, and tested by the team. We tested the app on the supplied regression, classification, and clustering datasets and on a new CSV. We checked that splitting occurs before fitting any imputer, scaler, or encoder and fixed errors found during testing.

**Individual contributions:**
- Marvin Larosa (Development): Built the application, including the GUI (with SorSU and CICT logos), CSV import and inspection, data preparation, feature engineering, regression, classification and clustering modules, exploratory charts, input validation, and testing.
- Kim Dominguez (Documentation): Wrote the in-app manual, README, project report, AI-use statement, and sample-dataset descriptions, and compiled the final submission package.

**Limitations:** AI-generated suggestions may contain errors, so all generated code was reviewed and tested. Results may still be affected by small sample sizes and class imbalance; scores come from a single train/test split; clustering has no ground truth and uses numeric features only; and results show patterns in the data, not causation.
