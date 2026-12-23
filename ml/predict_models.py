import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RISK_MODEL_PATH = PROJECT_ROOT / "Models" / "risk_model.keras"

# USE THE FINE-TUNED 7-CLASS MODEL
LESION_MODEL_PATH = (
    PROJECT_ROOT / "Models" / "lesion_model_finetuned.keras"
)


# ============================================================
# CLASS MAPPINGS
# ============================================================

LESION_CLASSES = {
    0: "akiec",
    1: "bcc",
    2: "bkl",
    3: "df",
    4: "mel",
    5: "nv",
    6: "vasc"
}

RISK_CLASSES = {
    0: "Lower-risk / less concerning",
    1: "Higher-risk / concerning"
}


# ============================================================
# IMAGE SETTINGS
# ============================================================

IMG_SIZE = (224, 224)


# ============================================================
# LOAD MODELS
# ============================================================

print("\nLoading models...")

if not RISK_MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Risk model not found:\n{RISK_MODEL_PATH}"
    )

if not LESION_MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Fine-tuned lesion model not found:\n{LESION_MODEL_PATH}"
    )

risk_model = tf.keras.models.load_model(RISK_MODEL_PATH)
lesion_model = tf.keras.models.load_model(LESION_MODEL_PATH)

print("Risk model loaded successfully.")
print("Fine-tuned 7-class lesion model loaded successfully.")


# ============================================================
# LOAD AND PREPROCESS IMAGE
# ============================================================

def load_image(image_path):

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found:\n{image_path}"
        )

    image = Image.open(image_path).convert("RGB")

    original_size = image.size

    image = image.resize(IMG_SIZE)

    image_array = np.array(
        image,
        dtype=np.float32
    )

    # Add batch dimension
    image_array = np.expand_dims(
        image_array,
        axis=0
    )

    return image_array, original_size


# ============================================================
# PREDICTION
# ============================================================

def predict(image_path):

    print("\n" + "=" * 70)
    print("SKIN LESION AI PRELIMINARY SCREENING")
    print("=" * 70)

    image, original_size = load_image(image_path)

    print(f"\nImage: {image_path}")
    print(f"Original image size: {original_size}")
    print(f"Model input size: {IMG_SIZE}")

    # ========================================================
    # RISK MODEL
    # ========================================================

    risk_probabilities = risk_model.predict(
        image,
        verbose=0
    )[0]

    risk_index = int(
        np.argmax(risk_probabilities)
    )

    risk_confidence = float(
        risk_probabilities[risk_index]
    )

    risk_result = RISK_CLASSES[risk_index]

    # ========================================================
    # 7-CLASS LESION MODEL
    # ========================================================

    lesion_probabilities = lesion_model.predict(
        image,
        verbose=0
    )[0]

    lesion_index = int(
        np.argmax(lesion_probabilities)
    )

    lesion_confidence = float(
        lesion_probabilities[lesion_index]
    )

    lesion_result = LESION_CLASSES[lesion_index]

    # ========================================================
    # RISK RESULT
    # ========================================================

    print("\n" + "-" * 70)
    print("PRELIMINARY RISK INDICATION")
    print("-" * 70)

    print(f"Result     : {risk_result}")
    print(
        f"Confidence : "
        f"{risk_confidence * 100:.2f}%"
    )

    print("\nRisk probabilities:")

    for index, class_name in RISK_CLASSES.items():

        print(
            f"  {class_name:<35}"
            f"{risk_probabilities[index] * 100:>7.2f}%"
        )

    # ========================================================
    # 7-CLASS RESULT
    # ========================================================

    print("\n" + "-" * 70)
    print("7-CLASS LESION INDICATION")
    print("-" * 70)

    print(
        f"AI-indicated category : "
        f"{lesion_result}"
    )

    print(
        f"Confidence            : "
        f"{lesion_confidence * 100:.2f}%"
    )

    # ========================================================
    # TOP 3 LESION PREDICTIONS
    # ========================================================

    top_indices = np.argsort(
        lesion_probabilities
    )[::-1][:3]

    print("\nTop 3 AI-indicated categories:")

    for rank, index in enumerate(
        top_indices,
        start=1
    ):

        print(
            f"  {rank}. "
            f"{LESION_CLASSES[index]:<10}"
            f"{lesion_probabilities[index] * 100:>7.2f}%"
        )

    # ========================================================
    # ALL LESION PROBABILITIES
    # ========================================================

    print("\nAll lesion probabilities:")

    for index, class_name in LESION_CLASSES.items():

        print(
            f"  {class_name:<10}"
            f"{lesion_probabilities[index] * 100:>7.2f}%"
        )

    # ========================================================
    # MEDICAL SAFETY DISCLAIMER
    # ========================================================

    print("\n" + "=" * 70)
    print("IMPORTANT MEDICAL SAFETY NOTICE")
    print("=" * 70)

    print(
        "This AI-generated result is intended for "
        "preliminary screening support only."
    )

    print(
        "It is NOT a medical diagnosis and should not "
        "replace evaluation by a qualified healthcare "
        "professional."
    )

    print(
        "The AI-indicated lesion category is an "
        "algorithmic prediction and should not be "
        "treated as a confirmed disease diagnosis."
    )

    print("=" * 70)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    if len(sys.argv) < 2:

        print("\nUsage:")
        print(
            "python ml\\predict_models.py "
            "<image_path>"
        )

        print("\nExample:")
        print(
            "python ml\\predict_models.py "
            "ISIC_0024317.jpg"
        )

        sys.exit(1)

    image_path = sys.argv[1]

    predict(image_path)