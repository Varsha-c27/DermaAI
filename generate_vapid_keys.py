import base64
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid


PROJECT_ROOT = Path(__file__).resolve().parent

PRIVATE_KEY_PATH = (
    PROJECT_ROOT / "backend" / "vapid_private_key.pem"
)

PUBLIC_KEY_PATH = (
    PROJECT_ROOT / "backend" / "vapid_public_key.txt"
)


PRIVATE_KEY_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)


# Generate the VAPID key pair once.
# Do NOT regenerate these keys after subscriptions are created.
vapid = Vapid()
vapid.generate_keys()


PRIVATE_KEY_PATH.write_bytes(
    vapid.private_pem()
)


public_raw = vapid.public_key.public_bytes(
    encoding=serialization.Encoding.X962,
    format=serialization.PublicFormat.UncompressedPoint
)


public_key = base64.urlsafe_b64encode(
    public_raw
).decode("ascii").rstrip("=")


PUBLIC_KEY_PATH.write_text(
    public_key,
    encoding="utf-8"
)


print("VAPID keys generated successfully.")
print(f"Private key: {PRIVATE_KEY_PATH}")
print(f"Public key:  {PUBLIC_KEY_PATH}")
print()
print("Keep the private key secret.")
print("Do not regenerate the keys after users subscribe.")
