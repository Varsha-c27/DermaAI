import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "Dataset"

# Higher-risk/concerning research grouping
# This is NOT a medical diagnosis.
risk_map = {
    "mel": 1,
    "bcc": 1,
    "akiec": 1,

    "nv": 0,
    "bkl": 0,
    "df": 0,
    "vasc": 0
}

# 7-class lesion labels
lesion_map = {
    "akiec": 0,
    "bcc": 1,
    "bkl": 2,
    "df": 3,
    "mel": 4,
    "nv": 5,
    "vasc": 6
}

files = [
    "train_metadata.csv",
    "validation_metadata.csv",
    "test_metadata.csv"
]

for filename in files:

    filepath = DATASET_DIR / filename
    df = pd.read_csv(filepath)

    # Create binary preliminary risk label
    df["risk_label"] = df["dx"].map(risk_map)

    # Create 7-class lesion label
    df["lesion_label"] = df["dx"].map(lesion_map)

    # Safety check
    if df["risk_label"].isna().any():
        raise ValueError(f"Unknown diagnosis found in {filename}")

    if df["lesion_label"].isna().any():
        raise ValueError(f"Unknown lesion class found in {filename}")

    # Save updated CSV
    df.to_csv(filepath, index=False)

    print("\n" + "=" * 50)
    print(filename)
    print("=" * 50)

    print("\nRisk distribution:")
    print(df["risk_label"].value_counts().sort_index())

    print("\n7-class distribution:")
    print(df["dx"].value_counts())

print("\nSUCCESS: Risk and 7-class labels created.")