from pathlib import Path
import pandas as pd

REQUIRED_COLS = ["id", "url_link"]


def read_input(file_path: str) -> pd.DataFrame:
    p = Path(file_path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    if p.suffix.lower() == ".csv":
        df = pd.read_csv(p)
    elif p.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(p, engine="openpyxl")
    else:
        raise ValueError("Supported formats: .csv, .xlsx")
    return df


def validate_input_df(df: pd.DataFrame):
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def ensure_result_columns(df: pd.DataFrame, column_names: list[str]):
    for col in column_names:
        if col not in df.columns:
            df[col] = ""


def save_output(df: pd.DataFrame, input_path: str) -> str:
    p = Path(input_path)
    out_name = f"{p.stem}_done{p.suffix}"
    out_path = p.with_name(out_name)
    if p.suffix.lower() == ".csv":
        df.to_csv(out_path, index=False)
    else:
        df.to_excel(out_path, index=False)
    return str(out_path)
