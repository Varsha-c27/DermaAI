from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image


# Image quality settings
MIN_WIDTH = 224
MIN_HEIGHT = 224
MIN_BRIGHTNESS = 40
MAX_BRIGHTNESS = 235
MIN_CONTRAST = 15
BLUR_THRESHOLD = 10


def check_image_quality(image_path):

    image_path = Path(image_path)

    if not image_path.exists():
        return {
            "valid": False,
            "message": "Image file was not found."
        }

    try:
        image = Image.open(image_path).convert("RGB")
    except Exception as e:
        return {
            "valid": False,
            "message": f"Unable to read image: {e}"
        }

    width, height = image.size

    image_array = np.array(image)

    gray = cv2.cvtColor(
        image_array,
        cv2.COLOR_RGB2GRAY
    )

    # Resolution
    resolution_ok = (
        width >= MIN_WIDTH and
        height >= MIN_HEIGHT
    )

    # Brightness
    brightness = float(np.mean(gray))

    brightness_ok = (
        MIN_BRIGHTNESS <= brightness <= MAX_BRIGHTNESS
    )

    # Contrast
    contrast = float(np.std(gray))

    contrast_ok = contrast >= MIN_CONTRAST

    # Sharpness / blur
    blur_score = float(
        cv2.Laplacian(
            gray,
            cv2.CV_64F
        ).var()
    )

    blur_ok = blur_score >= BLUR_THRESHOLD

    checks = {
        "Resolution": resolution_ok,
        "Brightness": brightness_ok,
        "Contrast": contrast_ok,
        "Sharpness": blur_ok
    }

    passed = sum(checks.values())

    overall_ok = (
        resolution_ok and
        passed >= 3
    )

    if overall_ok:
        message = (
            "Image quality is acceptable "
            "for preliminary AI screening."
        )
    else:
        message = (
            "Image quality may be insufficient. "
            "Please capture a clearer, well-lit image."
        )

    return {
        "valid": overall_ok,
        "message": message,
        "width": width,
        "height": height,
        "brightness": brightness,
        "contrast": contrast,
        "blur_score": blur_score,
        "checks": checks
    }


def display_result(result):

    print("\n" + "=" * 60)
    print("IMAGE QUALITY CHECK")
    print("=" * 60)

    if "width" in result:
        print(
            f"Resolution : "
            f"{result['width']} x {result['height']}"
        )

        print(
            f"Brightness : "
            f"{result['brightness']:.2f}"
        )

        print(
            f"Contrast   : "
            f"{result['contrast']:.2f}"
        )

        print(
            f"Sharpness  : "
            f"{result['blur_score']:.2f}"
        )

        print("\nIndividual checks:")

        for name, status in result["checks"].items():

            if status:
                symbol = "PASS"
            else:
                symbol = "FAIL"

            print(f"  {name:<12}: {symbol}")

    print("\nOverall result:")

    if result["valid"]:
        print("  PASS")
    else:
        print("  FAIL")

    print(f"  {result['message']}")

    print("=" * 60)


if __name__ == "__main__":

    if len(sys.argv) < 2:

        print("\nUsage:")
        print(
            "python ml\\image_quality.py "
            "<image_path>"
        )

        print("\nExample:")
        print(
            "python ml\\image_quality.py "
            "ISIC_0024317.jpg"
        )

        sys.exit(1)

    image_path = sys.argv[1]

    result = check_image_quality(image_path)

    display_result(result)