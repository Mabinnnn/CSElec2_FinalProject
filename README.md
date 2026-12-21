# Desktop Data Analytics Application

**Course:** CS 212 - Introduction to Computational Science

**Final Project:** 1st Semester, AY 2026-2027

**Members:** Kim Dominguez and Marvin Larosa

A desktop application built with Python 3.11+, PyQt6, pandas, scikit-learn and matplotlib. It provides a complete graphical workflow for importing CSV data, inspecting and cleaning it, engineering features, exploring charts, and running regression, classification and clustering analyses without writing code.

The application uses synthetic demonstration data and contains no private records or credentials. The approved SorSU and CICT logos are displayed in the GUI header.

## 1. Quick start

### Windows

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If PowerShell script activation is blocked, use Command Prompt:

```bat
.venv\Scripts\activate.bat
python main.py
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

The in-app **Help / Manual** tab (F1) explains installation, CSV requirements, each workflow, result interpretation and common errors.

## 2. Logos and assets

Keep the following approved files in `assets/`:

- `assets/sorsu_logo.png`
- `assets/cict_logo.png`

Both logos should remain visible in the application header. The sample data and UI icon folders must also remain beside `main.py` for source and packaged runs.

## 3. Project structure

```text
main.py                 Application entry point
core/                   Data, preprocessing, feature and model logic
gui/                    PyQt6 tabs and application interface
assets/                 SorSU/CICT logos and UI icons
sample_data/            Synthetic CSV datasets
docs/REPORT.md          Brief project report
docs/screenshot/        Report screenshots
tests/                  Core and GUI smoke tests
scripts/                Sample-data generation
build_windows.bat       Windows build script
build.sh                macOS/Linux build script
DataAnalyticsApp.spec   PyInstaller configuration
installer.iss           Optional Windows installer configuration
```

## 4. Sample datasets

All bundled datasets are synthetic and contain no real or private records.

| File | Task | Target | Expected feature types |
|---|---|---|---|
| `regression_house_prices.csv` | Regression | `price` | Numeric area, bedroom count and age; categorical neighborhood and garage; datetime `date_listed`. `listing_id` is an identifier. |
| `classification_customer_churn.csv` | Classification | `churned` (Yes/No) | Numeric tenure, spending and support calls; categorical plan and region; datetime `signup_date`. `customer_id` is an identifier. |
| `clustering_shopper_segments.csv` | Clustering | None | Numeric income, spending score, age and visits. `shopper_id` is an identifier. |

The datasets demonstrate the missing values and row/column cleaning features. The classification dataset is imbalanced, while the clustering dataset contains four shopper groups.

## 5. Requirements and implementation

| Specification requirement | Implementation |
|---|---|
| CSV import and inspection | GUI file picker and drag-and-drop; preview, row/column counts, inferred types, missing-value summary and duplicate count. |
| Data preparation | Placeholder replacement, duplicate removal, row/column removal, type conversion and text tidying. Counts of affected rows or values are reported and cleaning can be undone. |
| Feature engineering | Date parts, days since a date, log, square root, square, ratio, sum, difference and product. Identifier and target columns are excluded or flagged as inappropriate. |
| Regression | Linear, Ridge, Random Forest, Decision Tree and KNN. The split is configurable, defaulting to 80/20. Reports MAE, RMSE and R² plus actual-versus-predicted and residual plots. |
| Classification | Logistic Regression, Random Forest, Decision Tree and KNN. Reports accuracy, balanced accuracy, macro precision/recall/F1, baseline, and a confusion matrix. Rare classes and unusable splits generate warnings. |
| Clustering | K-Means, Agglomerative and DBSCAN. Reports cluster counts/profiles and uses a PCA plot for more than two features. Silhouette and Davies-Bouldin scores are shown only when defined. |
| Exploration | Histogram, box plot, scatter plot, category bar chart, correlation heatmap and missing-value chart, with readable labels and plain-language explanations. |
| In-app manual | Help / Manual tab accessible from the menu or F1, with launch, dataset, workflow, interpretation and error guidance. |
| No data leakage | Data are split before fitted preprocessing. Imputation, scaling and encoding are learned only from supervised training rows. |
| Reproducibility | Random seed 42 is used by default and shown in the interface and results; the seed is editable. |
| Responsiveness | Analysis runs in a worker thread with visible progress and selected settings remain visible. |

## 6. Validation approach

For supervised tasks, the application splits first and uses an 80/20 train/test split by default. Classification uses stratified splitting. The random seed is 42 for reproducible runs.

Imputation, scaling and categorical encoding are stored inside scikit-learn pipelines fitted only on training rows. Test rows are transformed after fitting. The core tests verify:

- loading and missing-value/duplicate handling;
- split-first, training-only preprocessing;
- supervised and clustering results;
- validation of invalid targets and predictors;
- GUI smoke tests for all three analysis modes.

Run the tests with:

```bash
python -m pytest tests -q
```

## 7. Building a desktop executable

### Windows

Double-click `build_windows.bat` or run:

```bat
build_windows.bat
```

This creates `dist\DataAnalyticsApp\DataAnalyticsApp.exe`. Share the complete `dist\DataAnalyticsApp` folder because the executable needs files beside it.

The optional Windows installer is configured in `installer.iss`. Open it in Inno Setup and compile `DataAnalyticsApp_Setup.exe`.

### macOS/Linux

```bash
./build.sh
```

Build on the operating system where the executable will be used. PyInstaller does not cross-compile.

Every build can be checked with:

```text
DataAnalyticsApp.exe --self-test
```

The self-test loads the logos and sample data and runs regression, classification and clustering, then exits with code 0 if successful.

## 8. Demonstrated results

The results recorded in [docs/REPORT.md](docs/REPORT.md) use random seed 42 and an 80/20 train/test split:

| Dataset | Task | Algorithm | Key result |
|---|---|---|---|
| House prices | Regression | Random Forest | MAE 20,430; RMSE 24,870; test R² 0.935 |
| Customer churn | Classification | Logistic Regression | Accuracy 75.8%; baseline 72.5%; macro F1 67.4% |
| Shopper segments | Clustering | K-Means | 4 clusters; silhouette 0.525 |

These metrics reflect the supplied bundled data and should not be treated as guaranteed performance on every new CSV.

## 9. Known limitations

- Small samples and class imbalance can make scores unstable.
- Supervised results come from a single train/test split.
- Clustering has no ground truth and uses numeric features only.
- Results show patterns and associations, not causation.
- Datasets above approximately 200 MB are rejected.
- Hierarchical clustering is limited to 15,000 rows.

## 10. AI-use statement

**Tools used:** Claude Sonnet 5.5 (Anthropic), GitHub Copilot and ChatGPT.

**Parts assisted by AI:**

- **Code generation:** Initial PyQt6 layout, tab structure, file picker and preview table.
- **Data preparation:** Drafting missing-value, duplicate, scaling and encoding functions, including split-first ordering to avoid leakage.
- **Machine-learning modules:** Boilerplate for Linear Regression, Logistic Regression, Random Forest and K-Means, plus metric and plot code.
- **Debugging:** CSV encoding, column-type inference and plot-rendering errors.
- **Documentation:** Drafting the README, in-app manual and report outline. Claude also populated result tables from screenshots, drafted interpretations and figure captions, and edited the report.

**Parts completed without AI assistance:** Choice of datasets, selection of algorithms and settings, feature-engineering options and testing on sample data.

**Review and testing:** All AI-assisted code was read, run and tested by the team. We tested the app on the supplied regression, classification and clustering datasets and on a new CSV. We verified that splitting occurs before imputer, scaler or encoder fitting and corrected errors found during testing.

**Individual contributions:**

- **Marvin Larosa (Development):** Built the GUI with SorSU and CICT logos, CSV import and inspection, data preparation, feature engineering, regression, classification and clustering modules, exploratory charts, input validation and testing.
- **Kim Dominguez (Documentation):** Wrote the in-app manual, README, project report and AI-use statement, prepared sample-dataset descriptions, and compiled the final submission package.
