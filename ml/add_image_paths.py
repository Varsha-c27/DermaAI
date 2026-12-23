import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "Dataset"

PART_1 = DATASET_DIR / "HAM10000_images_part_1"
PART_2 = DATASET_DIR / "HAM10000_images_part_2"

files = [
    "train_metadata.csv",
    "validation_metadata.csv",
    "test_metadata.csv"
]

def find_image(image_id):
    filename = f"{image_id}.jpg"

    path1 = PART_1 / filename
    path2 = PART_2 / filename

    if path1.exists():
        return str(path1)

    if path2.exists():
        return str(path2)

    return None


for filename in files:

    filepath = DATASET_DIR / filename
    df = pd.read_csv(filepath)

    print(f"\nProcessing {filename}...")

    df["image_path"] = df["image_id"].apply(find_image)

    missing = df["image_path"].isna().sum()

    print(f"Total images: {len(df)}")
    print(f"Images found: {len(df) - missing}")
    print(f"Images missing: {missing}")

    if missing > 0:
        print("\nMissing image IDs:")
        print(df.loc[df["image_path"].isna(), "image_id"].head(20).to_list())
        raise FileNotFoundError(
            f"{missing} images could not be located."
        )

    df.to_csv(filepath, index=False)

    print(f"SUCCESS: {filename} updated.")


print("\n" + "=" * 50)
print("ALL IMAGE PATHS CREATED SUCCESSFULLY")
print("=" * 50)