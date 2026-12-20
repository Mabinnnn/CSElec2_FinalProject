"""In-app user manual (HTML shown in the Help tab)."""

MANUAL_HTML = """
<style>
 h1 {color:#7d0302;} h2 {color:#7d0302; margin-top:22px;} h3 {color:#231f20;}
 code {background:#f4eded; padding:1px 4px;} td, th {padding:3px 10px 3px 0; vertical-align:top;}
 .tip {background:#eef6ff; padding:6px;} .warn {background:#fff4e0; padding:6px;}
</style>
<h1>User Manual</h1>
<p>This application takes you from a raw CSV file to explored data, cleaned features and three kinds of analysis —
<b>regression</b>, <b>classification</b> and <b>clustering</b> — without writing code.</p>
<h3>Contents</h3>
<ol>
<li><a href="#install">Installation and launch</a></li>
<li><a href="#format">Dataset format</a></li>
<li><a href="#flow">Recommended workflow</a></li>
<li><a href="#data">Data tab: import and inspection</a></li>
<li><a href="#prep">Preparation tab: cleaning, feature engineering, preprocessing</a></li>
<li><a href="#explore">Explore tab</a></li>
<li><a href="#reg">Regression</a></li>
<li><a href="#clf">Classification</a></li>
<li><a href="#clu">Clustering</a></li>
<li><a href="#repro">Reproducibility and no-leakage design</a></li>
<li><a href="#errors">Common errors and fixes</a></li>
<li><a href="#limits">Limitations and responsible use</a></li>
</ol>

<h2 id="install">1. Installation and launch</h2>
<ol>
<li>Install <b>Python 3.11 or newer</b> (python.org).</li>
<li>Open a terminal in the project folder and create an environment:<br>
<code>python -m venv .venv</code>, then activate it (<code>.venv\\Scripts\\activate</code> on Windows,
<code>source .venv/bin/activate</code> on macOS/Linux).</li>
<li>Install the libraries: <code>pip install -r requirements.txt</code></li>
<li>Start the app: <code>python main.py</code></li>
</ol>
<p>If you received a packaged executable (a <code>.exe</code> or app bundle), just double-click it; nothing needs installing.</p>

<h3>Building the desktop application (.exe)</h3>
<p>You can turn the project into a stand-alone desktop program that runs on a PC <b>without Python</b>. Build it on the same
operating system you want to run it on (a Windows <code>.exe</code> must be built on Windows).</p>
<ol>
<li>Install <b>Python 3.11 or newer</b> from python.org. During setup tick <b>Add python to PATH</b>.</li>
<li>Open the project folder in File Explorer and double-click <code>build_windows.bat</code>.
(Terminal alternative: run <code>build_windows.bat</code> from a command prompt opened in the project folder.)</li>
<li>Wait a few minutes. The script creates a clean build environment, installs the libraries, builds the program and then
tests it. It ends with <b>Done</b>; if it ends with <b>BUILD FAILED</b>, read the messages above that line.</li>
<li>Your program is now in <code>dist\\DataAnalyticsApp\\DataAnalyticsApp.exe</code>. Double-click it to start the application.</li>
<li>To give it to someone else, zip the <b>whole</b> <code>dist\\DataAnalyticsApp</code> folder. The <code>.exe</code> does not work
on its own; it needs the files beside it.</li>
</ol>
<p><b>macOS / Linux:</b> open a terminal in the project folder and run <code>./build.sh</code>. The program appears in
<code>dist/DataAnalyticsApp/</code>.</p>
<p><b>Optional installer (Windows):</b> after building, install the free <i>Inno Setup</i> program, open
<code>installer.iss</code> in it and press <b>Compile</b>. This creates <code>installer_output\\DataAnalyticsApp_Setup.exe</code>,
a normal setup program with Start-menu and desktop shortcuts.</p>
<p><b>Check a build:</b> <code>DataAnalyticsApp.exe --self-test</code> loads the logos and sample data, runs one regression,
one classification and one clustering analysis, and exits with code 0 if everything works.</p>
<p>The folders <code>assets/</code> (logos) and <code>sample_data/</code> must stay next to <code>main.py</code>.</p>

<h2 id="format">2. Dataset format</h2>
<ul>
<li>A <b>.csv</b> file (comma-, semicolon-, tab- or pipe-separated text; UTF-8 or Windows encodings are detected automatically).</li>
<li>The <b>first row holds column names</b>; every other row is one record (one customer, house, student …).</li>
<li>Missing values: leave the cell empty. Placeholders such as <code>?</code> or <code>N/A</code> can be converted in Preparation.</li>
<li>Dates should look like <code>2024-03-31</code> (year first). They are detected and converted automatically.</li>
<li>Use only public, synthetic or properly authorised data. Do not load private records or credentials.</li>
</ul>
<h3>Bundled sample datasets (all synthetic)</h3>
<table>
<tr><th align="left">File</th><th align="left">Use for</th><th align="left">Target</th><th align="left">Useful features</th></tr>
<tr><td>regression_house_prices.csv</td><td>Regression</td><td><code>price</code> (number)</td>
<td>floor_area_m2, bedrooms, age_years, neighborhood, has_garage, date_listed (create a date part); <code>listing_id</code> is an identifier.</td></tr>
<tr><td>classification_customer_churn.csv</td><td>Classification</td><td><code>churned</code> (Yes/No)</td>
<td>tenure_months, monthly_spend, support_calls, plan, region, signup_date; <code>customer_id</code> is an identifier.</td></tr>
<tr><td>clustering_shopper_segments.csv</td><td>Clustering</td><td>none</td>
<td>annual_income_k, spending_score, age, visits_per_month; <code>shopper_id</code> is an identifier.</td></tr>
</table>

<h2 id="flow">3. Recommended workflow</h2>
<ol>
<li><b>Data</b> – open a CSV and check rows, columns, types and missing values.</li>
<li><b>Preparation</b> – fix obvious problems (duplicates, placeholders), create features, choose preprocessing settings.</li>
<li><b>Explore</b> – look at distributions and relationships to decide what to model.</li>
<li><b>Regression / Classification / Clustering</b> – choose columns and an algorithm, press Run, read the summary and charts.</li>
</ol>
<p>The top bar shows the dataset name and the <b>random seed</b>. The progress bar at the bottom appears while an analysis runs.</p>

<h2 id="data">4. Data tab</h2>
<ul>
<li><b>Open CSV file…</b> opens a file picker; <b>Load sample</b> loads a bundled example. You can also <b>drag a CSV file onto the window</b>,
or press one of the sample buttons on the welcome panel shown before any data is loaded.</li>
<li><b>Overview</b> cards show row and column counts, numeric columns, missing values, and duplicate rows. A card turns <b>gold</b> when it
points at something to look at (missing values, columns with gaps, duplicate rows) – fix these in the Preparation tab.</li>
<li><b>Preview</b> shows the first 200 rows (missing cells appear in red as NaN).</li>
<li><b>Columns &amp; inferred types</b> lists each column's type: <i>numeric</i>, <i>categorical</i> (a limited set of labels),
<i>boolean</i>, <i>datetime</i> or <i>text</i> (too many different values to treat as categories).</li>
<li><b>Missing-value summary</b> ranks columns by number and percentage of gaps.</li>
</ul>

<h2 id="prep">5. Preparation tab</h2>
<h3>Cleaning (applied immediately, can be undone)</h3>
<table>
<tr><td><b>Placeholders</b></td><td>Turns text like <code>?</code> into real missing values; columns that become fully numeric are converted.</td></tr>
<tr><td><b>Duplicates</b></td><td>Removes repeated rows (keeps the first) and reports how many.</td></tr>
<tr><td><b>Drop rows</b></td><td>Removes rows with a gap in one column or any column. Data is never discarded silently: the log gives counts.</td></tr>
<tr><td><b>Drop columns</b></td><td>Removes chosen columns (e.g. identifiers) or columns with too many gaps.</td></tr>
<tr><td><b>Convert</b></td><td>Changes a column to number, date-time or text. Values that fail become missing and are counted.</td></tr>
<tr><td><b>Tidy text</b></td><td>Trims spaces and optionally lower-cases so 'Yes ' and 'yes' match.</td></tr>
</table>
<h3>Feature engineering</h3>
<p>Create a new column from existing ones: a date part (year, month, day of week …), days since a reference date, log,
square root, square, or ratio / sum / difference / product of two numeric columns. Each description is shown in the
form. Examples: <code>floor_area_m2</code> ÷ <code>bedrooms</code>; month extracted from a signup date.
These features are computed row by row, so they cannot leak test information.</p>
<h3>Model preprocessing</h3>
<p>These steps <b>learn</b> numbers from the data (a median, a mean and spread, a list of categories), so they are fitted on
the <b>training rows only</b> inside each analysis:</p>
<ul>
<li><b>Missing values</b> – fill them (default) or drop rows with gaps.</li>
<li><b>Fill numeric / category gaps</b> – median, mean, most frequent, constant 0, or the label 'Missing'.</li>
<li><b>Scaling</b> – standardise, min-max or robust. Applied only to numeric columns, and skipped for tree models that do not need it.</li>
<li><b>Encoding</b> – one-hot (a yes/no column per category) or ordinal integer codes. Applied only to category columns.</li>
</ul>
<p>The results summary lists exactly what was done and how many values were affected.</p>

<h2 id="explore">6. Explore tab</h2>
<p>Six chart types: histogram, box plot, scatter plot, bar chart of category counts, correlation heatmap and missing values.
Pick the columns; the chart and a plain-language explanation update immediately. The toolbar above each chart zooms, pans and
saves an image. The <i>Summary statistics</i> tab shows count, mean, spread and so on for each column.</p>

<h2 id="reg">7. Regression (predict a number)</h2>
<p><i>In the three analysis tabs, the validation message and the <b>Run</b> button stay at the bottom of the settings panel, so they are always visible while you scroll through the options.</i></p>
<ol>
<li>Choose a <b>numeric target</b>. The predictors list excludes the target and obvious identifiers by default.</li>
<li>Choose an algorithm (Linear, Ridge, Random Forest, Decision Tree, K-Nearest Neighbors) and its settings.</li>
<li>Choose the test percentage (default 20%). Press <b>Run regression</b>. The coloured message above the button tells you
about invalid choices (red) and cautions (amber).</li>
</ol>
<h3>Reading the results</h3>
<ul>
<li><b>MAE</b> – average size of the error, in the target's units. Smaller is better.</li>
<li><b>RMSE</b> – like MAE but penalises big misses more.</li>
<li><b>R²</b> – share of the variation explained on unseen data: 1 is perfect, 0 is no better than predicting the average,
negative is worse.</li>
<li><b>Actual vs predicted</b> – dots near the dashed diagonal are good predictions.</li>
<li><b>Residuals</b> – errors should scatter evenly around zero; patterns mean something is missed.</li>
<li><b>Feature importance</b> – how much test performance falls when a predictor is shuffled.</li>
<li>A big gap between training and test scores means <b>overfitting</b>.</li>
</ul>

<h2 id="clf">8. Classification (predict a category)</h2>
<ol>
<li>Choose a <b>categorical target</b> (text labels, booleans, or an integer column with few values).</li>
<li>Choose predictors, an algorithm (Logistic Regression, Random Forest, Decision Tree, K-Nearest Neighbors) and the test size.</li>
<li>The app warns if a class has too few examples, classes are imbalanced, or the split cannot hold every class.</li>
</ol>
<h3>Reading the results</h3>
<ul>
<li><b>Accuracy</b> – share of test rows labelled correctly. Compare it with the <b>baseline</b> of always guessing the most common class.</li>
<li><b>Confusion matrix</b> – rows are actual classes, columns are predictions; the diagonal is correct.</li>
<li><b>Precision</b> – when it predicts a class, how often it is right. <b>Recall</b> – how many real members of the class it finds.
<b>F1</b> – balance of the two. <b>Macro</b> averages treat every class equally.</li>
<li>With imbalanced classes, trust recall/F1 and the confusion matrix more than accuracy; try class weight 'balanced'.</li>
</ul>

<h2 id="clu">9. Clustering (find groups)</h2>
<ol>
<li>Tick two or more <b>numeric</b> features. No target is used.</li>
<li>Choose K-Means, Agglomerative or DBSCAN and set its parameters (number of clusters, or eps and min points).</li>
<li>Optional: <b>Suggest k</b> compares k = 2…10 using inertia (elbow) and silhouette.</li>
<li>Press <b>Run clustering</b>. Use <b>Export</b> to save every row's cluster to CSV.</li>
</ol>
<h3>Reading the results</h3>
<ul>
<li><b>Cluster plot</b> – with exactly two features the plot shows them directly. With three or more, <b>PCA</b> squeezes them into
two summary axes (the axis labels give the share of variation each keeps), so overlap in the picture may not be real overlap.</li>
<li><b>Silhouette</b> (−1 to 1) – higher means groups are tighter and better separated. It is shown only when it is defined
(at least two clusters; DBSCAN noise points are excluded). <b>Davies–Bouldin</b> – lower is better.</li>
<li>The <b>profile table</b> gives each group's average feature values, so you can describe the groups in words.</li>
<li>DBSCAN labels sparse points as <b>Noise</b>. Increase eps (or lower min points) to reduce noise.</li>
<li>Features are scaled by default so that large-number columns do not dominate.</li>
</ul>

<h2 id="repro">10. Reproducibility and no-leakage design</h2>
<ul>
<li>The <b>random seed</b> (default 42, editable in the top bar) controls the split and every random algorithm. The same data,
settings and seed always give the same results. The seed is printed in every results summary.</li>
<li>For regression and classification the rows are <b>split first</b>. The imputer, scaler and encoder are then fitted on the
training rows only, and merely applied to the test rows. The model never sees the test answers.</li>
<li>Classification splits are <b>stratified</b> so class proportions stay similar in both parts.</li>
<li>Clustering has no target and no test set, so all selected rows are used.</li>
</ul>

<h2 id="errors">11. Common errors and fixes</h2>
<table>
<tr><th align="left">Message</th><th align="left">What to do</th></tr>
<tr><td>'… is not a supported file type'</td><td>Choose a .csv file (export from Excel with <i>Save as → CSV</i>).</td></tr>
<tr><td>'The file is empty' / 'no data rows'</td><td>Open the file in a text editor; it needs a header row and at least one data row.</td></tr>
<tr><td>'python' is not recognized (when building or launching)</td><td>Python is not installed or not on the PATH. Reinstall Python and tick <i>Add python to PATH</i>, then open a new terminal.</td></tr>
<tr><td>BUILD FAILED, or the built .exe closes immediately</td><td>Read the messages printed above <i>BUILD FAILED</i>. Delete the <code>build</code>, <code>dist</code> and <code>.buildenv</code> folders and run <code>build_windows.bat</code> again. Antivirus software may block a new .exe; allow it, or run the app with <code>python main.py</code>.</td></tr>
<tr><td>'Some rows have a different number of fields'</td><td>A row has extra or missing commas, often unquoted text containing commas. Fix it in a spreadsheet.</td></tr>
<tr><td>Only one column detected</td><td>The delimiter is unusual. Re-save as comma-separated.</td></tr>
<tr><td>'Regression needs a numeric target'</td><td>Pick a numeric column, or use Classification for categories.</td></tr>
<tr><td>'Classification needs a categorical target'</td><td>The column looks continuous. Use Regression, or convert to categories in Preparation.</td></tr>
<tr><td>'classes have only 1 example'</td><td>Remove those rows or choose another target; at least 2 examples per class are needed to split.</td></tr>
<tr><td>'… looks like an identifier'</td><td>Untick it (or drop it in Preparation); IDs carry no general pattern.</td></tr>
<tr><td>'… is a date and cannot be used directly'</td><td>Create a date part in Preparation → Feature engineering, then tick that column.</td></tr>
<tr><td>'too many different text values'</td><td>Free text cannot be encoded. Untick or drop the column.</td></tr>
<tr><td>'Silhouette … not defined'</td><td>Fewer than two clusters were found (common with DBSCAN). Change eps or choose K-Means.</td></tr>
<tr><td>'did not fully converge'</td><td>Raise Max iterations for Logistic Regression and keep scaling on.</td></tr>
<tr><td>A chart says it cannot be drawn</td><td>It needs a different kind of column (e.g. numeric for a histogram). Read the message on the chart.</td></tr>
</table>

<h2 id="limits">12. Limitations and responsible use</h2>
<ul>
<li>Small datasets give unstable scores; a different seed may change them noticeably.</li>
<li>With imbalanced classes, accuracy can look high while a minority class is missed.</li>
<li>A model's success shows association, <b>not causation</b>.</li>
<li>Clustering has no ground truth; groups depend on the features, scaling and algorithm chosen.</li>
<li>Scores describe performance on data like the loaded dataset; they may not hold for different populations.</li>
<li>Use only public, synthetic or properly authorised data.</li>
</ul>
"""
