import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

# ==============================
# 1. Load HAM10000 metadata
# ==============================

metadata_path = "Dataset/HAM10000_metadata.csv"

df = pd.read_csv(metadata_path)

print("Total images:", len(df))
print("Unique lesions:", df["lesion_id"].nunique())


# ==============================
# 2. First split
#    70% Training
#    30% Temporary
# ==============================

split1 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.30,
    random_state=42
)

train_idx, temp_idx = next(
    split1.split(df, groups=df["lesion_id"])
)

train_df = df.iloc[train_idx].copy()
temp_df = df.iloc[temp_idx].copy()


# ==============================
# 3. Second split
#    15% Validation
#    15% Testing
# ==============================

split2 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.50,
    random_state=42
)

val_idx, test_idx = next(
    split2.split(temp_df, groups=temp_df["lesion_id"])
)

val_df = temp_df.iloc[val_idx].copy()
test_df = temp_df.iloc[test_idx].copy()


# ==============================
# 4. Save metadata files
# ==============================

train_df.to_csv(
    "Dataset/train_metadata.csv",
    index=False
)

val_df.to_csv(
    "Dataset/validation_metadata.csv",
    index=False
)

test_df.to_csv(
    "Dataset/test_metadata.csv",
    index=False
)


# ==============================
# 5. Display split information
# ==============================

print("\n==============================")
print("TRAINING SET")
print("==============================")
print("Images:", len(train_df))
print("Unique lesions:", train_df["lesion_id"].nunique())

print("\nClass distribution:")
print(train_df["dx"].value_counts())


print("\n==============================")
print("VALIDATION SET")
print("==============================")
print("Images:", len(val_df))
print("Unique lesions:", val_df["lesion_id"].nunique())

print("\nClass distribution:")
print(val_df["dx"].value_counts())


print("\n==============================")
print("TEST SET")
print("==============================")
print("Images:", len(test_df))
print("Unique lesions:", test_df["lesion_id"].nunique())

print("\nClass distribution:")
print(test_df["dx"].value_counts())


# ==============================
# 6. Check for lesion leakage
# ==============================

train_lesions = set(train_df["lesion_id"])
val_lesions = set(val_df["lesion_id"])
test_lesions = set(test_df["lesion_id"])

print("\n==============================")
print("LEAKAGE CHECK")
print("==============================")

print(
    "Train ∩ Validation:",
    len(train_lesions & val_lesions)
)

print(
    "Train ∩ Test:",
    len(train_lesions & test_lesions)
)

print(
    "Validation ∩ Test:",
    len(val_lesions & test_lesions)
)


# ==============================
# 7. Final check
# ==============================

if (
    len(train_lesions & val_lesions) == 0
    and
    len(train_lesions & test_lesions) == 0
    and
    len(val_lesions & test_lesions) == 0
):
    print("\nSUCCESS: No lesion leakage detected.")
else:
    print("\nWARNING: Lesion overlap detected.")