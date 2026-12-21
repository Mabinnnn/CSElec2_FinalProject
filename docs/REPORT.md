# Desktop Data Analytics Application: Final Project Report

**Course:** CS 212 – Introduction to Computational Science  
**Members:** Kim Dominguez and Marvin Larosa  
**Date:** December 21, 2026

## 1. Overview and workflow
The application is built with PyQt6, pandas, scikit-learn and matplotlib. The user works through these tabs: Data → Preparation → Explore → Regression / Classification / Clustering → Help. The logic (`core/`) is kept separate from the interface (`gui/`) so it can be tested without opening a window.

![Figure 1. Data import and inspection of the house-price dataset](screenshot/Data%20Preview.png)

*Figure 1. Data tab showing the preview, row and column counts, missing values and duplicates.*

## 2. Algorithms
- **Regression:** Linear, Ridge, Random Forest, Decision Tree and KNN. Measures are MAE, RMSE and R².
- **Classification:** Logistic Regression, Random Forest, Decision Tree and KNN. Outputs are accuracy, balanced accuracy, macro precision, recall and F1, a confusion matrix and a majority-class baseline.
- **Clustering:** K-Means, Agglomerative and DBSCAN. Outputs are Silhouette and Davies–Bouldin scores (only when defined), cluster profiles, and a PCA plot for more than two features.

## 3. Preprocessing and feature engineering
Row-wise cleaning (duplicates, placeholders, type conversion and dropping) is logged with counts and can be undone. In the house-price data, 6 duplicate rows were removed (406 → 400).

The available engineered features are date parts, days since a date, log, square root, square, ratio, sum, difference and product. For the regression run, we created `date_listed_year`, the year taken from `date_listed`.

For regression and classification, imputation, encoding and scaling are fitted on training rows only. Numeric gaps are filled with the median and categorical gaps with the most frequent value. Categorical columns are one-hot encoded. Scaling is skipped for Random Forest, which is not sensitive to feature scale.

## 4. Validation approach and no-leakage design
The data is split first (80/20 by default, stratified for classification, random seed 42). Each run uses one scikit-learn Pipeline, so test rows are only transformed. Input validation blocks invalid targets and predictors, and the app warns about imbalance, tiny classes and small samples. Unit tests check that the scaler and imputer statistics equal the training-set statistics.

## 5. Results

| Dataset | Task | Algorithm | Key results |
|---|---|---|---|
| regression_house_prices | Regression | Random Forest | MAE = 20,430, RMSE = 24,870, R² = 0.935 |
| classification_customer_churn | Classification | Logistic Regression | Accuracy = 75.8%, baseline = 72.5%, macro F1 = 67.4% |
| clustering_shopper_segments | Clustering | K-Means | k = 4, silhouette = 0.525 |

All runs used random seed 42. Regression and classification used an 80/20 train/test split, and their scores are from the test rows.

**Regression.** Predictions were off by about 20,430 on average, compared with about 82,800 if the training average were always predicted. Training R² (0.986) is higher than test R² (0.935), which suggests some overfitting.

![Figure 2. Actual versus predicted house prices](screenshot/Regression%20Actual%20vs%20Predicted.png)

*Figure 2. Actual versus predicted prices for the 80 test rows.*

**Classification.** Accuracy is only 3.3 points above always guessing “No”. The model found only 15 of the 33 customers who churned (recall = 0.45), so it missed more than half of them.

![Figure 3. Confusion matrix for customer churn](screenshot/Classification%20Confusion%20matrix.png)

*Figure 3. Confusion matrix for the 120 test rows.*

**Clustering.** K-Means found four groups of 75 shoppers each, with reasonable separation (silhouette = 0.525, Davies–Bouldin = 0.709). The two plot axes hold 67% of the variation in the four features, so some overlap in the plot is expected.

![Figure 4. PCA plot of the shopper clusters](screenshot/Clustering%20cluster%20plot.png)

*Figure 4. Shopper clusters shown on two principal components.*

## 6. Limitations
- Small samples and class imbalance can make scores unstable.
- Supervised scores come from a single train/test split.
- Clustering has no ground truth and uses numeric features only.
- Results show patterns and associations, not causation.
- Datasets above about 200 MB are rejected, and hierarchical clustering is limited to 15,000 rows.

## 7. AI-use statement
**Tools used:** Claude Sonnet 5.5 (Anthropic), GitHub Copilot and ChatGPT.

**Parts the tools assisted with:**

- **Code generation:** Initial PyQt6 layout, tab structure, file picker and preview table.
- **Data preparation:** Drafting functions for missing values, duplicates, scaling and encoding, including split-first ordering to avoid leakage.
- **Machine-learning modules:** Boilerplate for Linear Regression, Logistic Regression, Random Forest and K-Means, plus metric and plot code.
- **Debugging:** CSV encoding, column-type inference and plot-rendering errors.
- **Documentation:** Drafting the README, in-app manual and report outline. Claude also filled in the results table from our screenshots, drafted the result interpretations and figure captions, and edited this report.

**Parts done without AI assistance:** Choice of datasets, selection of algorithms and settings, choice of feature-engineering options, and testing on sample data.

**Review and testing:** All AI-generated code was read, run and tested by the team. We tested the app on the regression, classification and clustering datasets and on a new CSV. We checked that splitting happens before any imputer, scaler or encoder is fitted, and fixed errors found during testing. AI suggestions can contain errors, so they need to be checked.

## 8. Individual contributions
- **Marvin Larosa (Development):** Built the application, including the GUI with SorSU and CICT logos, CSV import and inspection, data preparation, feature engineering, the regression, classification and clustering modules, exploratory charts, input validation and testing.
- **Kim Dominguez (Documentation):** Wrote the in-app manual, README, project report, AI-use statement and sample-dataset descriptions, and compiled the final submission package.
