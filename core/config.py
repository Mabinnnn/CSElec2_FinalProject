"""Shared constants for the Desktop Data Analytics Application."""

APP_TITLE = "Desktop Data Analytics Application"
COURSE = "CS 212 – Introduction to Computational Science"
AUTHORS = "Replace with the names of the group members"  # shown in Help > About

DEFAULT_SEED = 42            # fixed random seed (user can change it in the top bar)
PREVIEW_ROWS = 200           # rows shown in table previews
MAX_CATEGORIES = 50          # more distinct text values than this => treated as free text / identifier
MAX_CLASSES = 20             # classification target limit
MAX_SCATTER_POINTS = 5000    # scatter plots are sub-sampled above this
MIN_ROWS_SUPERVISED = 20     # fewer usable rows than this => error
SMALL_SAMPLE = 50            # fewer usable rows than this => warning
MAX_FILE_MB = 200

# ---- SorSU brand palette (sampled from assets/sorsu_logo.png) ---------------------------------------------
# Single source of truth: used by gui/theme.py (Qt stylesheet), core/plots.py (charts) and gui/manual.py.
MAROON_DARK = "#4a0102"    # header / status bar / menu bar
MAROON = "#7d0302"         # the seal's ring, ribbon and torch flame
MAROON_MID = "#9b1b1a"     # hover state
MAROON_LIGHT = "#f7eded"   # tinted panels
GOLD = "#d9b72b"           # accent for borders/focus on light backgrounds (the seal's rays are too pale on white)
GOLD_PALE = "#f2f285"      # the seal's sun-rays; used for text and gradients on maroon
GOLD_LIGHT = "#fffbe0"     # warning banner / tooltip background
SEAL_GRAY = "#787878"      # the seal's gear
INK = "#231f20"            # near-black text
BORDER = "#d8cccc"
CICT_BLUE = "#3c60c0"      # sampled from the CICT logo; used as a secondary chart colour
