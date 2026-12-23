import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

METADATA = PROJECT_ROOT / "Dataset" / "HAM10000_metadata.csv"

IMAGE_DIRS = [
    PROJECT_ROOT / "Dataset" / "HAM10000_images_part_1",
    PROJECT_ROOT / "Dataset" / "HAM10000_images_part_2"
]

df = pd.read_csv(METADATA)

classes_to_find = ["mel", "bcc", "akiec", "nv"]

print("\nFinding test images...\n")

for class_name in classes_to_find:

    row = df[df["dx"] == class_name].iloc[0]

    image_id = row["image_id"]
    filename = image_id + ".jpg"

    image_path = None

    for folder in IMAGE_DIRS:
        possible_path = folder / filename

        if possible_path.exists():
            image_path = possible_path
            break

    print("=" * 70)
    print(f"CLASS: {class_name}")
    print(f"Image ID: {image_id}")

    if image_path:
        print(f"Image path: {image_path}")
    else:
        print("IMAGE NOT FOUND!")
