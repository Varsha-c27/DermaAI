import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image
import matplotlib.pyplot as plt


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# USE THE FINE-TUNED 7-CLASS MODEL
MODEL_PATH = (
    PROJECT_ROOT
    / "Models"
    / "lesion_model_finetuned.keras"
)

RESULTS_DIR = PROJECT_ROOT / "Results"

RESULTS_DIR.mkdir(exist_ok=True)


# ============================================================
# SETTINGS
# ============================================================

IMG_SIZE = 224

LESION_CLASSES = {
    0: "akiec",
    1: "bcc",
    2: "bkl",
    3: "df",
    4: "mel",
    5: "nv",
    6: "vasc"
}


# ============================================================
# LOAD MODEL
# ============================================================

print("\nLoading fine-tuned lesion model...")

if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Fine-tuned lesion model not found:\n{MODEL_PATH}"
    )

model = tf.keras.models.load_model(MODEL_PATH)

print("Fine-tuned lesion model loaded successfully.")


# ============================================================
# FIND LAST CONVOLUTIONAL FEATURE LAYER
# ============================================================

def find_last_conv_layer(model):

    for layer in reversed(model.layers):

        try:

            output_shape = layer.output.shape

            if len(output_shape) == 4:
                return layer.name

        except Exception:
            continue

    raise ValueError(
        "Could not find a suitable convolutional feature layer."
    )


LAST_CONV_LAYER = find_last_conv_layer(model)

print(
    f"Grad-CAM feature layer: {LAST_CONV_LAYER}"
)


# ============================================================
# LOAD IMAGE
# ============================================================

def load_image(image_path):

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found:\n{image_path}"
        )

    image = Image.open(image_path).convert("RGB")

    original_image = np.array(image)

    resized_image = image.resize(
        (IMG_SIZE, IMG_SIZE)
    )

    image_array = np.array(
        resized_image,
        dtype=np.float32
    )

    image_array = np.expand_dims(
        image_array,
        axis=0
    )

    return image_array, original_image


# ============================================================
# GRAD-CAM
# ============================================================

def make_gradcam_heatmap(
    image_array,
    model,
    last_conv_layer_name
):

    # --------------------------------------------------------
    # Build Grad-CAM model
    # --------------------------------------------------------

    last_conv_layer = model.get_layer(
        last_conv_layer_name
    )

    grad_model = tf.keras.Model(
        inputs=model.input,
        outputs=[
            last_conv_layer.output,
            model.output
        ]
    )

    # --------------------------------------------------------
    # Forward pass
    # --------------------------------------------------------

    with tf.GradientTape() as tape:

        conv_outputs, predictions = grad_model(
            image_array,
            training=False
        )

        predicted_class = tf.argmax(
            predictions[0]
        )

        class_score = predictions[
            :,
            predicted_class
        ]

    # --------------------------------------------------------
    # Gradients
    # --------------------------------------------------------

    gradients = tape.gradient(
        class_score,
        conv_outputs
    )

    if gradients is None:

        raise RuntimeError(
            "Gradients could not be calculated. "
            "Grad-CAM cannot be generated."
        )

    # --------------------------------------------------------
    # Global average pooling
    # --------------------------------------------------------

    pooled_gradients = tf.reduce_mean(
        gradients,
        axis=(0, 1, 2)
    )

    conv_outputs = conv_outputs[0]

    # --------------------------------------------------------
    # Weighted feature maps
    # --------------------------------------------------------

    heatmap = tf.reduce_sum(
        conv_outputs * pooled_gradients,
        axis=-1
    )

    # --------------------------------------------------------
    # ReLU
    # --------------------------------------------------------

    heatmap = tf.maximum(
        heatmap,
        0
    )

    # --------------------------------------------------------
    # Normalize 0 → 1
    # --------------------------------------------------------

    max_value = tf.reduce_max(
        heatmap
    )

    heatmap = tf.where(
        max_value > 0,
        heatmap / max_value,
        heatmap
    )

    return (
        heatmap.numpy(),
        int(predicted_class.numpy()),
        predictions[0].numpy()
    )


# ============================================================
# CREATE OVERLAY
# ============================================================

def create_gradcam_overlay(
    original_image,
    heatmap
):

    # Resize heatmap to original image dimensions

    heatmap_image = Image.fromarray(
        np.uint8(
            heatmap * 255
        )
    )

    heatmap_image = heatmap_image.resize(
        (
            original_image.shape[1],
            original_image.shape[0]
        )
    )

    heatmap_array = (
        np.array(heatmap_image)
        / 255.0
    )

    # Apply visualization colormap

    cmap = plt.get_cmap("jet")

    colored_heatmap = cmap(
        heatmap_array
    )[:, :, :3]

    colored_heatmap = np.uint8(
        colored_heatmap * 255
    )

    # Blend with original image

    overlay = (
        0.55 * original_image
        +
        0.45 * colored_heatmap
    )

    overlay = np.clip(
        overlay,
        0,
        255
    ).astype(np.uint8)

    return overlay


# ============================================================
# MAIN ANALYSIS
# ============================================================

def generate_gradcam(image_path):

    print("\n" + "=" * 70)
    print("             GRAD-CAM EXPLAINABILITY")
    print("=" * 70)

    # --------------------------------------------------------
    # Load image
    # --------------------------------------------------------

    image_array, original_image = load_image(
        image_path
    )

    print(
        f"\nOriginal image size: "
        f"{original_image.shape[1]} x "
        f"{original_image.shape[0]}"
    )

    print(
        f"Using model: "
        f"{MODEL_PATH.name}"
    )

    # --------------------------------------------------------
    # Normal prediction
    # --------------------------------------------------------

    print(
        "\nRunning standard model prediction..."
    )

    normal_prediction = model.predict(
        image_array,
        verbose=0
    )[0]

    normal_class = int(
        np.argmax(normal_prediction)
    )

    normal_label = LESION_CLASSES[
        normal_class
    ]

    normal_confidence = (
        normal_prediction[normal_class]
        * 100
    )

    print(
        f"Standard prediction: "
        f"{normal_label}"
    )

    print(
        f"Standard confidence: "
        f"{normal_confidence:.2f}%"
    )

    # --------------------------------------------------------
    # Grad-CAM
    # --------------------------------------------------------

    print(
        "\nGenerating Grad-CAM heatmap..."
    )

    (
        heatmap,
        gradcam_class,
        gradcam_probabilities
    ) = make_gradcam_heatmap(
        image_array,
        model,
        LAST_CONV_LAYER
    )

    gradcam_label = LESION_CLASSES[
        gradcam_class
    ]

    gradcam_confidence = (
        gradcam_probabilities[
            gradcam_class
        ] * 100
    )

    print(
        f"Grad-CAM prediction: "
        f"{gradcam_label}"
    )

    print(
        f"Grad-CAM confidence: "
        f"{gradcam_confidence:.2f}%"
    )

    # --------------------------------------------------------
    # Consistency check
    # --------------------------------------------------------

    print(
        "\nPrediction consistency check:"
    )

    if normal_class == gradcam_class:

        print(
            "PASS - Standard prediction and "
            "Grad-CAM prediction match."
        )

    else:

        print(
            "WARNING - Predictions do not match."
        )

        print(
            "Standard:",
            normal_label
        )

        print(
            "Grad-CAM:",
            gradcam_label
        )

    # --------------------------------------------------------
    # Compare probabilities
    # --------------------------------------------------------

    print(
        "\nClass probabilities:"
    )

    for index in range(
        len(LESION_CLASSES)
    ):

        print(
            f"{LESION_CLASSES[index]:10s}: "
            f"{normal_prediction[index] * 100:.2f}%"
        )

    # --------------------------------------------------------
    # Create overlay
    # --------------------------------------------------------

    overlay = create_gradcam_overlay(
        original_image,
        heatmap
    )

    # --------------------------------------------------------
    # Save output
    # --------------------------------------------------------

    input_name = Path(
        image_path
    ).stem

    heatmap_path = (
        RESULTS_DIR
        /
        f"{input_name}_gradcam_heatmap.jpg"
    )

    overlay_path = (
        RESULTS_DIR
        /
        f"{input_name}_gradcam_overlay.jpg"
    )

    Image.fromarray(
        np.uint8(
            heatmap * 255
        )
    ).save(
        heatmap_path
    )

    Image.fromarray(
        overlay
    ).save(
        overlay_path
    )

    # --------------------------------------------------------
    # Final information
    # --------------------------------------------------------

    print("\nFiles created:")

    print(
        f"Heatmap : {heatmap_path}"
    )

    print(
        f"Overlay : {overlay_path}"
    )

    print(
        "\nGrad-CAM completed successfully."
    )

    print("\nIMPORTANT:")

    print(
        "Grad-CAM is an AI explainability "
        "visualization showing image regions "
        "that influenced the model prediction."
    )

    print(
        "It is not proof of a medical finding "
        "and is not a medical diagnosis."
    )

    print("=" * 70)


# ============================================================
# COMMAND LINE
# ============================================================

if __name__ == "__main__":

    if len(sys.argv) != 2:

        print("\nUsage:")

        print(
            "python ml\\gradcam.py <image_path>"
        )

        print("\nExample:")

        print(
            "python ml\\gradcam.py "
            "ISIC_0024317.jpg"
        )

        sys.exit(1)

    image_path = Path(
        sys.argv[1]
    )

    if not image_path.exists():

        print(
            f"\nERROR: Image not found: "
            f"{image_path}"
        )

        sys.exit(1)

    generate_gradcam(
        image_path
    )