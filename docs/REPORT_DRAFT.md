# Final Project Report (draft – target 2–4 pages)
**Course:** CS 212 · **Members:** (names) · **Date:** December 2026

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
(Copy and adjust the statement from README section 7.)
