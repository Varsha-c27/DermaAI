import pandas as pd

from pathlib import Path
from sklearn.model_selection import GroupShuffleSplit


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_DIR = (
    PROJECT_ROOT /
    "Dataset" /
    "PAD_UFES_20"
)

IMAGES_DIR = (
    DATASET_DIR /
    "images"
)

METADATA_PATH = (
    DATASET_DIR /
    "metadata.csv"
)

OUTPUT_DIR = (
    DATASET_DIR /
    "prepared"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# LOAD METADATA
# ============================================================

print("\n" + "=" * 70)
print("PAD-UFES-20 DATASET PREPARATION")
print("=" * 70)

df = pd.read_csv(
    METADATA_PATH
)

print("\nTotal metadata records:")
print(len(df))


# ============================================================
# FIND IMAGE PATHS
# ============================================================

print("\nFinding image files...")

image_files = {
    path.name: path.resolve()
    for path in IMAGES_DIR.rglob("*")
    if path.is_file()
    and path.suffix.lower()
    in [".png", ".jpg", ".jpeg"]
}


def get_image_path(filename):

    path = image_files.get(
        filename
    )

    if path is None:
        return None

    return str(path)


df["image_path"] = df[
    "img_id"
].apply(
    get_image_path
)


# ============================================================
# REMOVE RECORDS WITHOUT IMAGES
# ============================================================

missing_images = df[
    "image_path"
].isna().sum()

print(
    "\nMissing images:",
    missing_images
)

df = df.dropna(
    subset=["image_path"]
).copy()

print(
    "Records with valid images:",
    len(df)
)


# ============================================================
# STANDARDIZE DIAGNOSIS LABELS
# ============================================================

df["diagnostic"] = (
    df["diagnostic"]
    .astype(str)
    .str.strip()
    .str.upper()
)


# ============================================================
# CREATE PROJECT LABEL
# ============================================================
#
# PAD-UFES-20 labels:
#
# BCC -> bcc
# MEL -> mel
# NEV -> nv
# ACK -> akiec
# SEK -> bkl
#
# SCC does not have a direct equivalent
# in your current HAM10000 7-class model.
#
# For the first clinical model,
# we keep all 6 PAD-UFES-20 classes
# as their own categories.
# ============================================================

PAD_CLASSES = {
    "ACK": "ack",
    "BCC": "bcc",
    "MEL": "mel",
    "NEV": "nev",
    "SCC": "scc",
    "SEK": "sek"
}

df["clinical_label"] = (
    df["diagnostic"]
    .map(PAD_CLASSES)
)


# ============================================================
# REMOVE UNKNOWN LABELS
# ============================================================

unknown_labels = df[
    "clinical_label"
].isna().sum()

print(
    "\nUnknown labels:",
    unknown_labels
)

df = df.dropna(
    subset=["clinical_label"]
).copy()


# ============================================================
# CREATE NUMERIC LABEL
# ============================================================

CLASS_NAMES = sorted(
    df["clinical_label"]
    .unique()
)

CLASS_TO_INDEX = {
    class_name: index
    for index, class_name
    in enumerate(CLASS_NAMES)
}

df["clinical_label_index"] = (
    df["clinical_label"]
    .map(CLASS_TO_INDEX)
)


# ============================================================
# CREATE RISK LABEL
# ============================================================
#
# This is a PROJECT-SPECIFIC preliminary
# risk grouping for model training.
#
# Higher-risk/concerning:
# MEL, BCC, SCC, ACK
#
# Lower-risk/less concerning:
# NEV, SEK
# ============================================================

HIGHER_RISK = [
    "MEL",
    "BCC",
    "SCC",
    "ACK"
]

df["clinical_risk_label"] = (
    df["diagnostic"]
    .isin(HIGHER_RISK)
    .astype(int)
)


# ============================================================
# DATASET SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("CLASS DISTRIBUTION")
print("=" * 70)

print(
    df["clinical_label"]
    .value_counts()
)

print("\nClass mapping:")

for name, index in CLASS_TO_INDEX.items():

    print(
        f"{index}: {name}"
    )


print("\nRisk distribution:")

print(
    df["clinical_risk_label"]
    .value_counts()
)


# ============================================================
# PATIENT-LEVEL SPLIT
# ============================================================
#
# First:
#
# 80% train
# 20% temporary
#
# Then temporary:
#
# 50% validation
# 50% test
#
# Final approximate split:
#
# Train = 80%
# Validation = 10%
# Test = 10%
# ============================================================

print("\n" + "=" * 70)
print("CREATING PATIENT-LEVEL SPLITS")
print("=" * 70)


splitter_1 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.20,
    random_state=SEED
)

train_index, temp_index = next(
    splitter_1.split(
        df,
        groups=df["patient_id"]
    )
)

train_df = (
    df.iloc[train_index]
    .copy()
)

temp_df = (
    df.iloc[temp_index]
    .copy()
)


splitter_2 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.50,
    random_state=SEED
)

validation_index, test_index = next(
    splitter_2.split(
        temp_df,
        groups=temp_df["patient_id"]
    )
)

validation_df = (
    temp_df.iloc[validation_index]
    .copy()
)

test_df = (
    temp_df.iloc[test_index]
    .copy()
)


# ============================================================
# VERIFY PATIENT LEAKAGE
# ============================================================

train_patients = set(
    train_df["patient_id"]
)

validation_patients = set(
    validation_df["patient_id"]
)

test_patients = set(
    test_df["patient_id"]
)


print(
    "\nPatient overlap checks:"
)

print(
    "Train ∩ Validation:",
    len(
        train_patients &
        validation_patients
    )
)

print(
    "Train ∩ Test:",
    len(
        train_patients &
        test_patients
    )
)

print(
    "Validation ∩ Test:",
    len(
        validation_patients &
        test_patients
    )
)


# ============================================================
# SAVE SPLITS
# ============================================================

train_path = (
    OUTPUT_DIR /
    "train_metadata.csv"
)

validation_path = (
    OUTPUT_DIR /
    "validation_metadata.csv"
)

test_path = (
    OUTPUT_DIR /
    "test_metadata.csv"
)


train_df.to_csv(
    train_path,
    index=False
)

validation_df.to_csv(
    validation_path,
    index=False
)

test_df.to_csv(
    test_path,
    index=False
)


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("PAD-UFES-20 PREPARATION COMPLETE")
print("=" * 70)

print(
    "\nTraining images:",
    len(train_df)
)

print(
    "Validation images:",
    len(validation_df)
)

print(
    "Test images:",
    len(test_df)
)


print("\nUnique patients:")

print(
    "Training:",
    train_df["patient_id"].nunique()
)

print(
    "Validation:",
    validation_df["patient_id"].nunique()
)

print(
    "Test:",
    test_df["patient_id"].nunique()
)


print("\nFiles created:")

print(train_path)
print(validation_path)
print(test_path)


print("\n" + "=" * 70)
print("DONE")
print("=" * 70)