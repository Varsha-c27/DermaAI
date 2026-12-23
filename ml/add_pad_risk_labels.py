from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

PREPARED_DIR = (
    BASE_DIR
    / "Dataset"
    / "PAD_UFES_20"
    / "prepared"
)

FILES = [
    "train_metadata.csv",
    "validation_metadata.csv",
    "test_metadata.csv",
]

# Project-specific preliminary risk grouping
RISK_MAP = {
    "MEL": 1,
    "BCC": 1,
    "SCC": 1,
    "ACK": 1,

    "NEV": 0,
    "SEK": 0,
}


print("=" * 70)
print("ADDING PAD-UFES-20 RISK LABELS")
print("=" * 70)

for filename in FILES:

    path = PREPARED_DIR / filename

    print(f"\nProcessing: {filename}")

    df = pd.read_csv(path)

    print("Columns before:")
    print(list(df.columns))

    if "diagnostic" not in df.columns:
        raise ValueError(
            f"'diagnostic' column not found in {filename}"
        )

    # Create risk label from diagnosis
    df["risk_label"] = (
        df["diagnostic"]
        .str.upper()
        .map(RISK_MAP)
    )

    # Verify that every diagnosis received a label
    missing_labels = df["risk_label"].isna().sum()

    if missing_labels > 0:
        unknown = (
            df.loc[
                df["risk_label"].isna(),
                "diagnostic"
            ]
            .unique()
            .tolist()
        )

        raise ValueError(
            f"Unknown diagnoses in {filename}: {unknown}"
        )

    df["risk_label"] = df["risk_label"].astype(int)

    # Save updated metadata
    df.to_csv(path, index=False)

    print("Risk labels added successfully.")

    print("\nRisk distribution:")
    print(
        df["risk_label"]
        .value_counts()
        .sort_index()
    )

    print("\nColumns after:")
    print(list(df.columns))


print("\n")
print("=" * 70)
print("RISK LABEL CREATION COMPLETE")
print("=" * 70)