"""
Data Loader
Loads CSV or Excel files into a pandas DataFrame.

Works with:
  - one file          load_file("data/sales.csv") or a Streamlit UploadedFile
  - many files        load_many([...])  -> stacks them into one table
  - a whole folder    list_data_files("D:/company/sales") + load_many(...)
                      (no upload, no size limit: GBs of CSVs straight from disk)

Big files (over 50 MB) are loaded "lean": only the columns the agents understand are read,
which saves a lot of memory on large company exports.
"""

import os
from pathlib import Path

import pandas as pd

# Many real CSV files (including Superstore) are not saved in UTF-8,
# so we try several encodings before giving up.
ENCODINGS = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
DATA_EXTENSIONS = (".csv", ".xlsx", ".xls")
LEAN_ABOVE_MB = 50


def _name(file):
    return file if isinstance(file, (str, Path)) else file.name


def _size_mb(file):
    """File size in MB for a path, an UploadedFile or an in-memory file."""
    if isinstance(file, (str, Path)):
        return os.path.getsize(file) / 1e6
    if hasattr(file, "size"):
        return file.size / 1e6
    if hasattr(file, "getbuffer"):
        return file.getbuffer().nbytes / 1e6
    return 0


def _read_csv(file, **options):
    """Read a CSV, trying several text encodings."""
    last_error = None
    for encoding in ENCODINGS:
        try:
            if hasattr(file, "seek"):
                file.seek(0)  # rewind before each attempt
            return pd.read_csv(file, encoding=encoding, **options)
        except UnicodeDecodeError as error:
            last_error = error
    raise ValueError(f"Could not read the CSV file {_name(file)}: {last_error}")


def _useful_columns(file):
    """For big CSVs: the columns the agents understand, or None to read everything."""
    from core.column_mapper import _LOOKUP, _normalize

    header = list(_read_csv(file, nrows=0).columns)
    known = [c for c in header if _normalize(c) in _LOOKUP]
    # Only go lean when the file is clearly understood; otherwise keep every column
    # so the AI column matcher still gets a chance to read unusual names.
    return known if len(known) >= 3 else None


def load_file(file):
    """
    Load one CSV or Excel file.

    file: a path like "data/sales.csv" OR a Streamlit UploadedFile OR a named BytesIO.
    Returns: pandas DataFrame
    """
    name = str(_name(file)).lower()

    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(file)

    if name.endswith(".csv"):
        usecols = _useful_columns(file) if _size_mb(file) > LEAN_ABOVE_MB else None
        return _read_csv(file, usecols=usecols, low_memory=False)

    raise ValueError("Unsupported file type. Please upload a CSV or Excel file.")


def load_many(files):
    """
    Load several files and stack them into one table (e.g. one CSV per month or per branch).

    Returns: (DataFrame, notes) where notes is a list of plain-English remarks for the user.
    """
    files = list(files)
    if not files:
        raise ValueError("No files to load.")

    frames, notes = [], []
    total_mb = sum(_size_mb(f) for f in files)
    first_columns = None
    for file in files:
        frame = load_file(file)
        if first_columns is None:
            first_columns = set(frame.columns)
        elif set(frame.columns) != first_columns:
            notes.append(f"'{Path(str(_name(file))).name}' has different columns from the first file; "
                         "missing values were left empty.")
        frames.append(frame)

    data = frames[0] if len(frames) == 1 else pd.concat(frames, ignore_index=True, sort=False)
    if len(files) > 1:
        notes.insert(0, f"Combined {len(files)} files ({total_mb:,.1f} MB) into one table of {len(data):,} rows.")
    if total_mb > LEAN_ABOVE_MB:
        notes.append("Large data: only the columns the agents use were loaded, to save memory.")
    return data, notes


def list_data_files(folder):
    """All CSV / Excel files inside a folder (and its subfolders), in name order."""
    path = Path(str(folder).strip().strip('"')).expanduser()
    if not path.is_dir():
        raise ValueError(f"Folder not found: {path}")
    files = sorted(p for p in path.rglob("*")
                   if p.is_file() and p.suffix.lower() in DATA_EXTENSIONS and not p.name.startswith("~$"))
    if not files:
        raise ValueError(f"No CSV or Excel files found in {path}")
    return files


def load_manual_data(rows):
    """
    Build a DataFrame from manually entered data.

    rows: a list of dictionaries, e.g. [{"Product": "Laptop", "Sales": 5000}]
    """
    if not rows:
        raise ValueError("No data was entered.")
    return pd.DataFrame(rows)