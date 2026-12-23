import numpy as np

# ============================================================
# MODEL-BASED SUITABILITY THRESHOLDS
# ============================================================

MIN_CONFIDENCE = 0.50
MAX_NORMALIZED_ENTROPY = 0.75


# ============================================================
# IMAGE-CONTENT THRESHOLDS
# ============================================================

MIN_SKIN_RATIO = 0.15
MAX_WHOLE_SKIN_RATIO = 0.90

MIN_LOCAL_VARIATION = 12.0

MIN_LESION_RATIO = 0.003
MAX_LESION_RATIO = 0.35

MIN_REGION_CONCENTRATION = 0.05


# ============================================================
# OPTIONAL FACE DETECTION
# ============================================================

try:
    import cv2
    FACE_DETECTION_AVAILABLE = True
except ImportError:
    cv2 = None
    FACE_DETECTION_AVAILABLE = False


# ============================================================
# NORMALIZED ENTROPY
# ============================================================

def calculate_normalized_entropy(probabilities):

    probabilities = np.asarray(
        probabilities,
        dtype=np.float32
    )

    probabilities = np.clip(
        probabilities,
        1e-10,
        1.0
    )

    entropy = -np.sum(
        probabilities *
        np.log(probabilities)
    )

    number_of_classes = len(
        probabilities
    )

    if number_of_classes <= 1:
        return 0.0

    max_entropy = np.log(
        number_of_classes
    )

    return float(
        entropy / max_entropy
    )


# ============================================================
# FACE DETECTION
# ============================================================

def _detect_whole_face(img):

    if not FACE_DETECTION_AVAILABLE:
        return {
            "available": False,
            "detected": False,
            "reason": "OpenCV face detection is not available."
        }

    try:

        gray = cv2.cvtColor(
            img,
            cv2.COLOR_RGB2GRAY
        )

        cascade_path = (
            cv2.data.haarcascades +
            "haarcascade_frontalface_default.xml"
        )

        face_cascade = cv2.CascadeClassifier(
            cascade_path
        )

        if face_cascade.empty():

            return {
                "available": False,
                "detected": False,
                "reason": "Face detector could not be loaded."
            }

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.05,
            minNeighbors=3,
            minSize=(50, 50)
        )

        image_height, image_width = (
            img.shape[:2]
        )

        image_area = (
            image_height *
            image_width
        )

        largest_face_ratio = 0.0

        for (
            x,
            y,
            width,
            height
        ) in faces:

            face_area = (
                width *
                height
            )

            ratio = (
                face_area /
                max(image_area, 1)
            )

            largest_face_ratio = max(
                largest_face_ratio,
                ratio
            )

        # A large detected face indicates
        # that the submitted image is probably
        # a whole-face image rather than a
        # focused lesion image.

        whole_face = (
            len(faces) > 0 and
            largest_face_ratio >= 0.08
        )

        return {
            "available": True,
            "detected": bool(
                len(faces) > 0
            ),
            "whole_face": bool(
                whole_face
            ),
            "face_count": int(
                len(faces)
            ),
            "largest_face_ratio": round(
                largest_face_ratio,
                4
            )
        }

    except Exception as error:

        return {
            "available": False,
            "detected": False,
            "reason": str(error)
        }


# ============================================================
# IMAGE CONTENT CHECK
# ============================================================

def _detect_hand_like(img):
    try:
        if img.dtype != np.uint8:
            img_uint8 = np.clip(img * 255.0, 0, 255).astype(np.uint8)
        else:
            img_uint8 = img

        ycrcb = cv2.cvtColor(
            img_uint8,
            cv2.COLOR_RGB2YCrCb
        )

        mask = cv2.inRange(
            ycrcb,
            np.array([0, 133, 77]),
            np.array([255, 173, 127])
        )

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_CLOSE,
            np.ones((5, 5), np.uint8)
        )

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_OPEN,
            np.ones((3, 3), np.uint8)
        )

        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        if not contours:
            return False

        contour = max(
            contours,
            key=cv2.contourArea
        )

        hull = cv2.convexHull(
            contour,
            returnPoints=False
        )

        if hull is None or len(hull) < 3:
            return False

        defects = cv2.convexityDefects(
            contour,
            hull
        )

        if defects is None:
            return False

        deep_defects = sum(
            1
            for _, _, _, depth in defects[:, 0]
            if depth / 256.0 > 25.0
        )

        return deep_defects >= 3

    except Exception:
        return False
def _check_image_content(image):

    """
    Engineering-level image suitability check.

    This is NOT medical diagnosis.

    Attempts to reject:
    - backgrounds/walls
    - whole-face images
    - large uniform skin regions
    - unfocused images
    - images without a concentrated region

    It does not determine whether a lesion is
    benign or malignant.
    """

    try:

        img = np.asarray(
            image
        )

        # Remove batch dimension
        if img.ndim == 4:
            img = img[0]

        if img.size == 0:

            return {
                "available": False,
                "reason": "The image is empty."
            }

        # Convert normalized image to 0-255
        if img.max() <= 1.0:
            img = img * 255.0

        img = np.clip(
            img,
            0,
            255
        ).astype(
            np.uint8
        )

        if (
            img.ndim != 3 or
            img.shape[2] < 3
        ):

            return {
                "available": False,
                "reason":
                    "The image format is not suitable for skin-lesion analysis."
            }

        img = img[:, :, :3]

        # ----------------------------------------------------
        # RGB CHANNELS
        # ----------------------------------------------------

        r = img[:, :, 0].astype(
            np.float32
        )

        g = img[:, :, 1].astype(
            np.float32
        )

        b = img[:, :, 2].astype(
            np.float32
        )

        maximum = np.maximum(
            np.maximum(r, g),
            b
        )

        minimum = np.minimum(
            np.minimum(r, g),
            b
        )

        # ----------------------------------------------------
        # SIMPLE SKIN MASK
        # ----------------------------------------------------

        skin_mask = (
            (r > 45) &
            (g > 25) &
            (b > 15) &
            ((maximum - minimum) > 8) &
            (r >= g * 0.75) &
            (r >= b * 1.05)
        )

        skin_ratio = float(
            np.mean(
                skin_mask
            )
        )

        # ----------------------------------------------------
        # REJECT VERY LITTLE SKIN
        # ----------------------------------------------------

        if skin_ratio < MIN_SKIN_RATIO:

            return {
                "available": False,
                "reason":
                    "A sufficiently large skin region could not be detected.",
                "skin_ratio":
                    round(
                        skin_ratio,
                        4
                    )
            }

        # ----------------------------------------------------
        # GRAYSCALE
        # ----------------------------------------------------

        gray = (
            0.299 * r +
            0.587 * g +
            0.114 * b
        )

        # ----------------------------------------------------
        # LOCAL IMAGE VARIATION
        # ----------------------------------------------------

        difference_x = np.abs(
            gray[:, 1:] -
            gray[:, :-1]
        )

        difference_y = np.abs(
            gray[1:, :] -
            gray[:-1, :]
        )

        local_variation = float(
            (
                np.mean(
                    difference_x
                ) +
                np.mean(
                    difference_y
                )
            ) / 2.0
        )

        # ----------------------------------------------------
        # VERY LOW DETAIL / BLANK IMAGE
        # ----------------------------------------------------

        

        # ----------------------------------------------------
        # SKIN STATISTICS
        # ----------------------------------------------------

        skin_pixels = gray[
            skin_mask
        ]

        if len(skin_pixels) == 0:

            return {
                "available": False,
                "reason":
                    "A usable skin region could not be detected.",
                "skin_ratio":
                    round(
                        skin_ratio,
                        4
                    )
            }

        skin_median = float(
            np.median(
                skin_pixels
            )
        )

        skin_std = float(
            np.std(
                skin_pixels
            )
        )

        # ----------------------------------------------------
        # DARK REGION
        # ----------------------------------------------------

        dark_region = (
            skin_mask &
            (
                gray <
                skin_median * 0.72
            )
        )

        lesion_ratio = float(
            np.mean(
                dark_region
            )
        )

        # ----------------------------------------------------
        # CONTRAST REGION
        # ----------------------------------------------------

        contrast_region = (
            skin_mask &
            (
                np.abs(
                    gray -
                    skin_median
                ) >
                max(
                    18.0,
                    skin_std * 1.25
                )
            )
        )

        contrast_ratio = float(
            np.mean(
                contrast_region
            )
        )

        # ----------------------------------------------------
        # FACE DETECTION
        # ----------------------------------------------------

        face_check = _detect_whole_face(
            img
        )
        hand_like = _detect_hand_like(
            img
        )

        # ----------------------------------------------------
        # REJECT WHOLE FACE
        # ----------------------------------------------------

        if (
            face_check.get(
                "whole_face",
                False
            )
        ):

            return {
                "available": False,
                "reason":
                    "The image appears to show a whole face rather than a focused skin-lesion region.",
                "skin_ratio":
                    round(
                        skin_ratio,
                        4
                    ),
                "local_variation":
                    round(
                        local_variation,
                        4
                    ),
                "lesion_ratio":
                    round(
                        lesion_ratio,
                        4
                    ),
                "contrast_ratio":
                    round(
                        contrast_ratio,
                        4
                    ),
                "face_check":
                    face_check
            }
        if hand_like:
            return {
                "available": False,
                "reason": "The image appears to show a hand or palm rather than a focused skin-lesion region.",
                "skin_ratio": round(skin_ratio, 4),
                "local_variation": round(local_variation, 4),
                "lesion_ratio": round(lesion_ratio, 4),
                "contrast_ratio": round(contrast_ratio, 4),
                "face_check": face_check
            }

        # ----------------------------------------------------
        # REJECT VERY LARGE UNFOCUSED SKIN AREA
        # ----------------------------------------------------

        if skin_ratio >= MAX_WHOLE_SKIN_RATIO and contrast_ratio < 0.08:

            return {
                "available": False,
                "reason":
                    "The image contains a very large skin region without a sufficiently focused lesion-like area.",
                "skin_ratio":
                    round(
                        skin_ratio,
                        4
                    ),
                "local_variation":
                    round(
                        local_variation,
                        4
                    ),
                "lesion_ratio":
                    round(
                        lesion_ratio,
                        4
                    ),
                "contrast_ratio":
                    round(
                        contrast_ratio,
                        4
                    ),
                "face_check":
                    face_check
            }

        # ----------------------------------------------------
        # REJECT MOSTLY UNIFORM SKIN
        # ----------------------------------------------------

        if (
            skin_ratio > 0.65
            and
            skin_std < 18.0
            and
            local_variation < 14.0
            and
            lesion_ratio <
            MIN_LESION_RATIO
        ):

            return {
                "available": False,
                "reason":
                    "The image appears to show mostly uniform skin without a focused lesion.",
                "skin_ratio":
                    round(
                        skin_ratio,
                        4
                    ),
                "skin_std":
                    round(
                        skin_std,
                        4
                    ),
                "local_variation":
                    round(
                        local_variation,
                        4
                    ),
                "lesion_ratio":
                    round(
                        lesion_ratio,
                        4
                    ),
                "face_check":
                    face_check
            }

        # ----------------------------------------------------
        # REJECT EXCESSIVELY LARGE DARK REGION
        # ----------------------------------------------------

        if (
            lesion_ratio >
            MAX_LESION_RATIO
            and
            skin_ratio > 0.30
        ):

            return {
                "available": False,
                "reason":
                    "The image does not contain a sufficiently focused lesion-like region.",
                "skin_ratio":
                    round(
                        skin_ratio,
                        4
                    ),
                "lesion_ratio":
                    round(
                        lesion_ratio,
                        4
                    ),
                "contrast_ratio":
                    round(
                        contrast_ratio,
                        4
                    ),
                "face_check":
                    face_check
            }

        # ----------------------------------------------------
        # FIND CONCENTRATED REGION
        # ----------------------------------------------------

        if np.any(
            dark_region
        ):

            ys, xs = np.where(
                dark_region
            )

            if len(xs) > 0:

                image_height = (
                    img.shape[0]
                )

                image_width = (
                    img.shape[1]
                )

                region_width = (
                    np.max(xs) -
                    np.min(xs) +
                    1
                )

                region_height = (
                    np.max(ys) -
                    np.min(ys) +
                    1
                )

                region_area = (
                    region_width *
                    region_height
                )

                image_area = (
                    image_width *
                    image_height
                )

                bounding_ratio = (
                    region_area /
                    max(
                        image_area,
                        1
                    )
                )

                concentration = (
                    lesion_ratio /
                    max(
                        bounding_ratio,
                        1e-6
                    )
                )

            else:

                concentration = 0.0

        else:

            concentration = 0.0

        # ----------------------------------------------------
        # FOCUSED REGION
        # ----------------------------------------------------

        focused_region_found = (
            lesion_ratio >= MIN_LESION_RATIO
            and
            concentration >= MIN_REGION_CONCENTRATION
            and
            contrast_ratio >= 0.015
        )

        if not focused_region_found:

            return {
                "available": False,
                "reason":
                    "A focused skin-lesion region could not be identified.",
                "skin_ratio":
                    round(
                        skin_ratio,
                        4
                    ),
                "local_variation":
                    round(
                        local_variation,
                        4
                    ),
                "lesion_ratio":
                    round(
                        lesion_ratio,
                        4
                    ),
                "contrast_ratio":
                    round(
                        contrast_ratio,
                        4
                    ),
                "concentration":
                    round(
                        concentration,
                        4
                    ),
                "face_check":
                    face_check
            }

        # ----------------------------------------------------
        # CONTENT CHECK PASSED
        # ----------------------------------------------------

        return {
            "available": True,
            "reason":
                "A potentially relevant focused skin region was detected.",
            "skin_ratio":
                round(
                    skin_ratio,
                    4
                ),
            "skin_std":
                round(
                    skin_std,
                    4
                ),
            "local_variation":
                round(
                    local_variation,
                    4
                ),
            "lesion_ratio":
                round(
                    lesion_ratio,
                    4
                ),
            "contrast_ratio":
                round(
                    contrast_ratio,
                    4
                ),
            "concentration":
                round(
                    concentration,
                    4
                ),
            "face_check":
                face_check
        }

    except Exception as error:

        return {
            "available": False,
            "reason":
                "The image could not be evaluated for suitability.",
            "error":
                str(error)
        }


# ============================================================
# MAIN SUITABILITY FUNCTION
# ============================================================

def check_lesion_suitability(lesion_model, image):

    # Check image content
    content_check = _check_image_content(image)

    # Run the trained lesion model using the same
    # 0-255 preprocessing used during model training
    model_input = np.asarray(image, dtype=np.float32)

    if model_input.max() <= 1.0:
        model_input = model_input * 255.0

    prediction = lesion_model.predict(
        model_input,
        verbose=0
    )

    probabilities = np.asarray(
        prediction[0],
        dtype=np.float32
    )

    predicted_index = int(
        np.argmax(probabilities)
    )

    max_confidence = float(
        probabilities[predicted_index]
    )

    normalized_entropy = calculate_normalized_entropy(
        probabilities
    )

    confidence_pass = (
        max_confidence >= MIN_CONFIDENCE
    )

    entropy_pass = (
        normalized_entropy <= MAX_NORMALIZED_ENTROPY
    )

    # --------------------------------------------------------
    # Reject only obvious unsuitable images
    # --------------------------------------------------------

    face_check = content_check.get(
        "face_check",
        {}
    )

    is_whole_face = face_check.get(
        "whole_face",
        False
    )

    skin_ratio = content_check.get(
        "skin_ratio",
        0
    )

    local_variation = content_check.get(
        "local_variation",
        100
    )

    # Whole face = reject
    if is_whole_face:
        suitable = False
    elif skin_ratio < MIN_SKIN_RATIO:
        suitable = False
    elif not content_check["available"]:
        suitable = False
    else:
        focused_content_override = (
            content_check.get("available", False)
            and content_check.get("concentration", 0) >= 0.20
            and content_check.get("lesion_ratio", 0) >= 0.05
            and content_check.get("contrast_ratio", 0) >= 0.12
            and skin_ratio >= MIN_SKIN_RATIO
        )

        suitable = (
            confidence_pass and
            entropy_pass
        ) or focused_content_override

    # --------------------------------------------------------
    # SUITABLE
    # --------------------------------------------------------

    if suitable:

        return {
            "suitable": True,
            "status": "suitable",
            "message":
                "The image appears sufficiently consistent with the supported skin-lesion image distribution for preliminary AI analysis.",
            "confidence":
                round(
                    max_confidence * 100,
                    2
                ),
            "normalized_entropy":
                round(
                    normalized_entropy,
                    4
                ),
            "predicted_class_index":
                predicted_index,
            "checks": {
                "confidence":
                    confidence_pass,
                "entropy":
                    entropy_pass,
                "image_content":
                    content_check.get(
                        "available",
                        False
                    )
            },
            "content_check":
                content_check
        }

    # --------------------------------------------------------
    # NOT SUITABLE
    # --------------------------------------------------------

    return {
        "suitable": False,
        "status": "not_suitable",
        "message":
            "The image does not appear sufficiently consistent with the supported skin-lesion image distribution. No preliminary risk indication should be provided.",
        "confidence":
            round(
                max_confidence * 100,
                2
            ),
        "normalized_entropy":
            round(
                normalized_entropy,
                4
            ),
        "predicted_class_index":
            predicted_index,
        "checks": {
            "confidence":
                confidence_pass,
            "entropy":
                entropy_pass,
            "image_content":
                content_check.get(
                    "available",
                    False
                )
        },
        "content_check":
            content_check
    }

    