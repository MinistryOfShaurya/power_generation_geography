"""
paths.py -- where the project lives. Every script gets its folders from here.

=============================================================================
  PROJECT FOLDER   <-- the only setting you might ever need to change
=============================================================================
You normally do NOT need to edit anything. The project folder is found
automatically: it is the folder that contains this file (the top of the
repository). So wherever you put the project, it just works, for example:

    ~/Documents/GISFI/Power_Plants_VT     (Mac)
    C:/Users/<you>/Power_Plants_VT        (Windows)
    /home/<you>/Power_Plants_VT           (Linux)

Only if the code and the data are in different places, point to the data
folder in ONE of these two ways:

  1. Set an environment variable before running (nothing to edit):
         export P5_ROOT=~/Documents/GISFI/Power_Plants_VT    (Mac / Linux)
         set P5_ROOT=C:/Users/<you>/Power_Plants_VT          (Windows)

  2. Or type the folder on the PROJECT_DIR line below, e.g.
         PROJECT_DIR = "~/Documents/GISFI/Power_Plants_VT"
=============================================================================
"""
import os
from pathlib import Path

PROJECT_DIR = None          # <-- leave as None to find the folder automatically
# =============================================================================

_root = PROJECT_DIR or os.environ.get('P5_ROOT') or Path(__file__).resolve().parent
ROOT_PATH = Path(os.path.expanduser(str(_root))).resolve()

# Folders inside the project (same layout on every computer)
ROOT  = str(ROOT_PATH)
RAW   = str(ROOT_PATH / 'data_raw')         # downloaded source files, untouched
PROC  = str(ROOT_PATH / 'data_processed')   # cleaned inputs built by the 01/02 scripts
OUT   = str(ROOT_PATH / 'results')          # result tables (the numbers in the paper)
FIG   = str(ROOT_PATH / 'figures')          # figures
FONTS = str(ROOT_PATH / 'assets' / 'fonts') # Source Sans 3 (SIL Open Font Licence) used in every figure
