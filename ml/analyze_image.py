import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image
import cv2

try:
    from ml.image_quality import check_image_quality
except ModuleNotFoundError:
    from image_quality import check_image_quality


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ------------------------------------------------------------
# PAD-UFES-20 MODEL
# Used for additional risk information
# ------------------------------------------------------------

PAD_RISK_MODEL_PATH = (
    PROJECT_ROOT
    / "Models"
    / "pad_risk_model.keras"
)

# ------------------------------------------------------------
# HAM10000 MODEL
# Used for 7-class lesion indication
# ------------------------------------------------------------

LESION_MODEL_PATH = (
    PROJECT_ROOT
    / "Models"
    / "lesion_model_finetuned.keras"
)

RESULTS_DIR = PROJECT_ROOT / "Results"


# ============================================================
# SETTINGS
# ============================================================

IMG_SIZE = 224
TOP_K = 3


# ============================================================
# CLASS MAPPINGS
# ============================================================

# ------------------------------------------------------------
# PAD-UFES-20 RISK CLASSES
# ------------------------------------------------------------

RISK_CLASSES = {
    0: "Lower-risk / less concerning",
    1: "Higher-risk / concerning"
}


# ------------------------------------------------------------
# HAM10000 7-CLASS LESION MAPPING
# ------------------------------------------------------------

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
# HAM10000 PROJECT RISK GROUPING
# ============================================================
#
# Higher-risk / concerning:
#     MEL, BCC, AKIEC
#
# Lower-risk / less concerning:
#     NV, BKL, DF, VASC
#
# IMPORTANT:
# This is a project-defined preliminary screening grouping.
# It is NOT a medical diagnosis.
# ============================================================

HIGHER_RISK_CLASSES = {
    "mel",
    "bcc",
    "akiec"
}


# ============================================================
# LOAD AI MODELS
# ============================================================

print("\n" + "=" * 70)
print("             LOADING INTEGRATED AI MODELS")
print("=" * 70)


# ------------------------------------------------------------
# PAD-UFES-20 RISK MODEL
# ------------------------------------------------------------

print("\nLoading PAD-UFES-20 risk model...")

try:

    pad_risk_model = tf.keras.models.load_model(
        PAD_RISK_MODEL_PATH
    )

    print(
        "PAD-UFES-20 risk model loaded successfully."
    )

except Exception as error:

    print(
        "\nERROR: Could not load PAD-UFES-20 risk model."
    )

    print(error)

    raise


# ------------------------------------------------------------
# HAM10000 7-CLASS MODEL
# ------------------------------------------------------------

print(
    "\nLoading HAM10000 fine-tuned 7-class model..."
)

try:

    lesion_model = tf.keras.models.load_model(
        LESION_MODEL_PATH
    )

    print(
        "HAM10000 fine-tuned 7-class "
        "lesion model loaded successfully."
    )

except Exception as error:

    print(
        "\nERROR: Could not load HAM10000 "
        "7-class model."
    )

    print(error)

    raise


print("\nIntegrated AI models ready.")

print(
    "\nArchitecture:"
)

print(
    "PAD-UFES-20 → Additional Risk Information"
)

print(
    "HAM10000 → 7-Class Lesion Indication"
)

print(
    "HAM10000 → Project Risk Mapping"
)

print(
    "HAM10000 → Grad-CAM Explainability"
)

print("=" * 70)


# ============================================================
# BACKWARD COMPATIBILITY
# ============================================================
#
# Existing backend may import `risk_model`.
# Keep this alias.
#
# IMPORTANT:
# risk_model refers to the PAD-UFES-20 model.
# The FINAL displayed project risk is determined
# from the HAM10000 lesion probabilities.
# ============================================================

risk_model = pad_risk_model


# ============================================================
# LOAD IMAGE
# ============================================================

def load_image(image_path):

    image = Image.open(
        image_path
    ).convert("RGB")

    original_size = image.size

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

    return image_array, original_size


# ============================================================
# FIND GRAD-CAM FEATURE LAYER
# ============================================================

def find_gradcam_layer(model):

    preferred_names = [
        "top_activation",
        "top_conv",
        "block7a_project_bn"
    ]

    # --------------------------------------------------------
    # Try preferred EfficientNet layers
    # --------------------------------------------------------

    for layer_name in preferred_names:

        try:

            layer = model.get_layer(
                layer_name
            )

            if len(layer.output.shape) == 4:

                return layer

        except ValueError:

            continue

        except Exception:

            continue

    # --------------------------------------------------------
    # Search nested EfficientNet model
    # --------------------------------------------------------

    for layer in model.layers:

        if isinstance(
            layer,
            tf.keras.Model
        ):

            try:

                for nested_layer in reversed(
                    layer.layers
                ):

                    if (
                        len(
                            nested_layer.output.shape
                        ) == 4
                    ):

                        return nested_layer

            except Exception:

                continue

    # --------------------------------------------------------
    # Fallback: search top-level layers backwards
    # --------------------------------------------------------

    for layer in reversed(
        model.layers
    ):

        try:

            if len(
                layer.output.shape
            ) == 4:

                return layer

        except Exception:

            continue

    raise RuntimeError(
        "Could not find a suitable 4D "
        "feature layer for Grad-CAM."
    )


# ============================================================
# GENERATE GRAD-CAM
# ============================================================

def generate_gradcam(
    model,
    image,
    class_index
):

    feature_layer = find_gradcam_layer(
        model
    )

    grad_model = tf.keras.models.Model(
        inputs=model.inputs,
        outputs=[
            feature_layer.output,
            model.output
        ]
    )

    image_tensor = tf.convert_to_tensor(
        image,
        dtype=tf.float32
    )

    with tf.GradientTape() as tape:

        feature_maps, predictions = (
            grad_model(
                image_tensor,
                training=False
            )
        )

        class_score = predictions[
            :,
            class_index
        ]

    gradients = tape.gradient(
        class_score,
        feature_maps
    )

    if gradients is None:

        raise RuntimeError(
            "Gradients could not be calculated "
            "for the selected feature layer."
        )

    # --------------------------------------------------------
    # Global average pooling of gradients
    # --------------------------------------------------------

    pooled_gradients = tf.reduce_mean(
        gradients,
        axis=(1, 2)
    )

    feature_maps = feature_maps[0]

    pooled_gradients = (
        pooled_gradients[0]
    )

    # --------------------------------------------------------
    # Weight feature maps
    # --------------------------------------------------------

    heatmap = tf.reduce_sum(
        feature_maps
        * pooled_gradients,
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
    # Normalize
    # --------------------------------------------------------

    max_value = tf.reduce_max(
        heatmap
    )

    heatmap = tf.where(
        max_value > 0,
        heatmap / max_value,
        heatmap
    )

    return heatmap.numpy()


# ============================================================
# SAVE GRAD-CAM RESULTS
# ============================================================

def save_gradcam_results(
    image_path,
    heatmap
):

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    original_image = cv2.imread(
        str(image_path)
    )

    if original_image is None:

        raise RuntimeError(
            "Could not read image for "
            "Grad-CAM visualization."
        )

    height, width = (
        original_image.shape[:2]
    )

    heatmap_resized = cv2.resize(
        heatmap,
        (width, height)
    )

    heatmap_uint8 = np.uint8(
        255 * heatmap_resized
    )

    colored_heatmap = (
        cv2.applyColorMap(
            heatmap_uint8,
            cv2.COLORMAP_JET
        )
    )

    overlay = cv2.addWeighted(
        original_image,
        0.6,
        colored_heatmap,
        0.4,
        0
    )

    image_stem = Path(
        image_path
    ).stem

    heatmap_path = (
        RESULTS_DIR
        / f"{image_stem}_gradcam_heatmap.jpg"
    )

    overlay_path = (
        RESULTS_DIR
        / f"{image_stem}_gradcam_overlay.jpg"
    )

    cv2.imwrite(
        str(heatmap_path),
        colored_heatmap
    )

    cv2.imwrite(
        str(overlay_path),
        overlay
    )

    return (
        heatmap_path,
        overlay_path
    )


# ============================================================
# MAIN ANALYSIS
# ============================================================

def analyze_image(
    image_path
):

    print("\n" + "=" * 70)
    print(
        "       SKIN LESION PRELIMINARY AI ANALYSIS"
    )
    print("=" * 70)


    # ========================================================
    # STEP 1 — IMAGE QUALITY
    # ========================================================

    print(
        "\n[1/5] Checking image quality..."
    )

    try:

        quality_pass = (
            check_image_quality(
                image_path
            )
        )

    except Exception as error:

        print(
            f"\nImage quality check failed: {error}"
        )

        return

    if not quality_pass:

        print("\n" + "=" * 70)
        print("IMAGE QUALITY: FAIL")
        print("=" * 70)

        print(
            "\nPlease capture/upload a clearer image."
        )

        print("\nRecommended:")
        print("- Good lighting")
        print("- Lesion clearly visible")
        print("- Avoid excessive blur")
        print("- Avoid extreme brightness/darkness")
        print("- Keep the lesion inside the frame")

        return

    print(
        "\nImage quality check PASSED."
    )


    # ========================================================
    # STEP 2 — LOAD IMAGE
    # ========================================================

    print(
        "\n[2/5] Preparing image..."
    )

    try:

        image, original_size = (
            load_image(
                image_path
            )
        )

    except Exception as error:

        print(
            f"\nCould not process image: {error}"
        )

        return

    print(
        f"Original image size: "
        f"{original_size}"
    )


    # ========================================================
    # STEP 3 — PAD-UFES-20 ADDITIONAL RISK MODEL
    # ========================================================
    #
    # PAD-UFES-20 probabilities are retained as
    # additional model information.
    #
    # They DO NOT determine the final displayed
    # project risk.
    # ========================================================

    print(
        "\n[3/5] Running PAD-UFES-20 "
        "additional risk analysis..."
    )

    try:

        risk_prediction = (
            pad_risk_model.predict(
                image,
                verbose=0
            )
        )

        pad_risk_probabilities = (
            risk_prediction[0]
        )

    except Exception as error:

        print(
            f"\nPAD-UFES-20 risk analysis failed: {error}"
        )

        return


    # ========================================================
    # STEP 4 — HAM10000 7-CLASS MODEL
    # ========================================================

    print(
        "[4/5] Running HAM10000 "
        "7-class lesion analysis..."
    )

    try:

        lesion_prediction = (
            lesion_model.predict(
                image,
                verbose=0
            )
        )

        lesion_probabilities = (
            lesion_prediction[0]
        )

        lesion_index = int(
            np.argmax(
                lesion_probabilities
            )
        )

        lesion_label = LESION_CLASSES[
            lesion_index
        ]

        lesion_confidence = (
            float(
                lesion_probabilities[
                    lesion_index
                ]
            ) * 100
        )

    except Exception as error:

        print(
            f"\nLesion model analysis failed: {error}"
        )

        return


    # ========================================================
    # FINAL PROJECT RISK MAPPING
    # ========================================================
    #
    # HAM10000 probabilities are grouped into:
    #
    # Higher-risk:
    #     MEL + BCC + AKIEC
    #
    # Lower-risk:
    #     NV + BKL + DF + VASC
    #
    # This makes the displayed risk probabilities
    # consistent with the HAM10000 lesion prediction.
    # ========================================================

    higher_risk_probability = 0.0

    lower_risk_probability = 0.0

    for index, probability in enumerate(
        lesion_probabilities
    ):

        lesion_class = LESION_CLASSES[
            index
        ]

        if lesion_class in HIGHER_RISK_CLASSES:

            higher_risk_probability += float(
                probability
            )

        else:

            lower_risk_probability += float(
                probability
            )


    # --------------------------------------------------------
    # Final risk probabilities
    # --------------------------------------------------------

    final_risk_probabilities = {
        "Lower-risk / less concerning":
            lower_risk_probability,

        "Higher-risk / concerning":
            higher_risk_probability
    }


    # --------------------------------------------------------
    # Final risk label
    # --------------------------------------------------------

    if (
        higher_risk_probability
        >= lower_risk_probability
    ):

        final_risk_index = 1

        final_risk_label = (
            "Higher-risk / concerning"
        )

    else:

        final_risk_index = 0

        final_risk_label = (
            "Lower-risk / less concerning"
        )


    # --------------------------------------------------------
    # Final risk confidence
    # --------------------------------------------------------

    final_risk_confidence = (
        max(
            lower_risk_probability,
            higher_risk_probability
        ) * 100
    )


    # ========================================================
    # TOP-3 LESION PREDICTIONS
    # ========================================================

    sorted_classes = sorted(
        enumerate(
            lesion_probabilities
        ),
        key=lambda item: item[1],
        reverse=True
    )

    top_three = (
        sorted_classes[:TOP_K]
    )


    # ========================================================
    # STEP 5 — GRAD-CAM
    # ========================================================

    print(
        "[5/5] Generating Grad-CAM explanation..."
    )

    gradcam_status = "FAILED"

    heatmap_path = None
    overlay_path = None

    try:

        heatmap = generate_gradcam(
            lesion_model,
            image,
            lesion_index
        )

        (
            heatmap_path,
            overlay_path
        ) = save_gradcam_results(
            image_path,
            heatmap
        )

        gradcam_status = "SUCCESS"

    except Exception as error:

        print(
            f"\nGrad-CAM warning: {error}"
        )


    # ========================================================
    # DISPLAY RESULTS
    # ========================================================

    print("\n" + "=" * 70)
    print("                    AI ANALYSIS RESULT")
    print("=" * 70)


    # ========================================================
    # FINAL PROJECT RISK RESULT
    # ========================================================

    print(
        "\nPRELIMINARY RISK INDICATION"
    )

    print("-" * 70)

    print(
        f"Result     : {final_risk_label}"
    )

    print(
        f"Confidence : {final_risk_confidence:.2f}%"
    )

    print(
        "\nPROJECT RISK PROBABILITIES"
    )

    print(
        f"Lower-risk / less concerning      : "
        f"{lower_risk_probability * 100:.2f}%"
    )

    print(
        f"Higher-risk / concerning          : "
        f"{higher_risk_probability * 100:.2f}%"
    )


    # ========================================================
    # PAD-UFES ADDITIONAL OUTPUT
    # ========================================================

    print(
        "\nPAD-UFES-20 ADDITIONAL RISK OUTPUT"
    )

    print("-" * 70)

    for index, probability in enumerate(
        pad_risk_probabilities
    ):

        print(
            f"{RISK_CLASSES[index]:35s}: "
            f"{probability * 100:.2f}%"
        )


    # ========================================================
    # LESION RESULT
    # ========================================================

    print(
        "\n" + "-" * 70
    )

    print(
        "7-CLASS LESION CATEGORY"
    )

    print("-" * 70)

    print(
        f"Indication : {lesion_label}"
    )

    print(
        f"Confidence : {lesion_confidence:.2f}%"
    )


    # ========================================================
    # TOP 3
    # ========================================================

    print(
        "\nTOP-3 AI-INDICATED "
        "LESION CATEGORIES"
    )

    for rank, (
        index,
        probability
    ) in enumerate(
        top_three,
        start=1
    ):

        print(
            f"{rank}. "
            f"{LESION_CLASSES[index]:10s} "
            f": {probability * 100:.2f}%"
        )


    # ========================================================
    # ALL LESION PROBABILITIES
    # ========================================================

    print(
        "\nALL LESION CLASS PROBABILITIES"
    )

    for index, probability in (
        sorted_classes
    ):

        print(
            f"{LESION_CLASSES[index]:10s}: "
            f"{probability * 100:.2f}%"
        )


    # ========================================================
    # GRAD-CAM
    # ========================================================

    print(
        "\n" + "-" * 70
    )

    print(
        "AI EXPLANATION — GRAD-CAM"
    )

    print("-" * 70)

    print(
        f"Status : {gradcam_status}"
    )

    if gradcam_status == "SUCCESS":

        print(
            f"Heatmap : {heatmap_path}"
        )

        print(
            f"Overlay : {overlay_path}"
        )

        print(
            "\nGrad-CAM highlights image regions "
            "that influenced the model's "
            "predicted lesion category."
        )


    # ========================================================
    # RECOMMENDATION
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "                         NEXT STEP"
    )

    print("=" * 70)

    if final_risk_index == 1:

        print(
            "\nThe AI indicates a "
            "higher-risk/concerning pattern "
            "based on the AI-indicated "
            "lesion category."
        )

        print(
            "Consider discussing the result "
            "with a qualified healthcare professional."
        )

    else:

        print(
            "\nThe AI indicates a "
            "lower-risk/less concerning pattern "
            "based on the AI-indicated "
            "lesion category."
        )

        print(
            "If the lesion changes, persists, "
            "or causes concern, seek evaluation "
            "from a qualified healthcare professional."
        )


    # ========================================================
    # DISCLAIMER
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "IMPORTANT DISCLAIMER"
    )

    print("=" * 70)

    print(
        "\nThis AI-generated result is intended "
        "for preliminary screening support only."
    )

    print(
        "It is NOT a medical diagnosis and should "
        "not replace evaluation by a qualified "
        "healthcare professional."
    )

    print("=" * 70)


# ============================================================
# COMMAND LINE ENTRY
# ============================================================

if __name__ == "__main__":

    if len(sys.argv) != 2:

        print("\nUsage:")

        print(
            "python ml\\analyze_image.py "
            "<image_path>"
        )

        print("\nExample:")

        print(
            "python ml\\analyze_image.py "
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


    analyze_image(
        image_path
    )