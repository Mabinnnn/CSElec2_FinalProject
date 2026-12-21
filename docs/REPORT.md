# Final Project Report
**Course:** CS 212 · **Members:** Kim Dominguez & Marvin Larosa · **Date:** December 21 2026

## 1. Overview and workflow
Desktop application (PyQt6 + pandas + scikit-learn + matplotlib). Flow: Data → Preparation → Explore → Regression / Classification / Clustering → Help.
Logic (`core/`) is separate from the interface (`gui/`) so it can be tested without a window.

## 2. Algorithms
- Regression: Linear, Ridge, Random Forest, Decision Tree, KNN. Metrics: MAE, RMSE, R².
- Classification: Logistic Regression, Random Forest, Decision Tree, KNN. Metrics: accuracy, balanced accuracy, macro precision/recall/F1, confusion matrix, majority-class baseline.
- Clustering: K-Means, Agglomerative, DBSCAN. Silhouette and Davies–Bouldin (only when defined), cluster profiles, PCA plot for >2 features.

## 3. Preprocessing and feature engineering
Row-wise cleaning (duplicates, placeholders, type conversion, dropping) is logged with counts and undoable. Engineered features: date parts, days since a date, log/sqrt/square, ratio/sum/difference/product (state which ones you used in the demo, e.g. `date_listed_year`).
Imputation, scaling and encoding are fitted on training rows only.

## 4. Validation approach and no-leakage design
Split first (default 80/20, stratified for classification, seed 42); one sklearn Pipeline per run; test rows are only transformed. Input validation blocks invalid targets/predictors; warnings for imbalance, tiny classes and small samples. Unit tests prove the scaler/imputer statistics equal the training-set statistics.

## 5. Results (fill in from your demo runs – use your own numbers)
| Dataset | Task | Algorithm | Key results |
|---|---|---|---|
| regression_house_prices | Regression | | MAE = , RMSE = , R² = |
| classification_customer_churn | Classification | | Accuracy = , baseline = , macro F1 = |
| clustering_shopper_segments | Clustering | | k = , silhouette = |

*(Insert screenshots: Data tab, Preparation log, one chart per mode, Help tab.)*

## 6. Limitations
Small/synthetic data; one split; imbalance; association ≠ causation; clustering has no ground truth.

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
