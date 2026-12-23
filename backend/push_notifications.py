import json
import logging
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from pywebpush import WebPushException, webpush


# ============================================================
# DERMAAI WEB PUSH SERVICE
# ============================================================
#
# This file is intentionally separate from backend/main.py.
# It handles only push subscriptions and sending notifications.
# Existing AI/auth/report logic stays in main.py.
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "dermaai_users.db"

VAPID_PRIVATE_KEY_PATH = (
    PROJECT_ROOT / "backend" / "vapid_private_key.pem"
)

VAPID_PUBLIC_KEY_PATH = (
    PROJECT_ROOT / "backend" / "vapid_public_key.txt"
)

VAPID_SUBJECT = os.getenv(
    "DERMAAI_VAPID_SUBJECT",
    "mailto:dermaai@example.com"
)


def get_push_database_connection():
    connection = sqlite3.connect(
        str(DATABASE_PATH)
    )
    connection.row_factory = sqlite3.Row
    return connection

def initialize_push_storage():

    connection = get_push_database_connection()

    try:

        # Keep the existing notification subscription table.
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS push_subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                endpoint TEXT UNIQUE NOT NULL,
                subscription_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id)
                    REFERENCES users(id)
            )
            """
        )

        # Check whether the account mapping existed beforehand.
        mapping_exists = connection.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'push_subscription_users'
            """
        ).fetchone() is not None

        # Allow the same browser subscription to serve
        # multiple DermaAI accounts.
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS push_subscription_users (
                subscription_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,

                PRIMARY KEY (subscription_id, user_id),

                FOREIGN KEY (subscription_id)
                    REFERENCES push_subscriptions(id),

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
            )
            """
        )

        # Preserve the ownership currently recorded for
        # existing subscriptions during the initial migration.
        if not mapping_exists:

            connection.execute(
                """
                INSERT OR IGNORE INTO push_subscription_users
                (
                    subscription_id,
                    user_id,
                    created_at
                )
                SELECT
                    id,
                    user_id,
                    updated_at
                FROM push_subscriptions
                """
            )

        connection.commit()

    finally:
        connection.close()


def get_public_vapid_key():
    if not VAPID_PUBLIC_KEY_PATH.exists():
        raise FileNotFoundError(
            "VAPID public key was not generated yet."
        )

    public_key = (
        VAPID_PUBLIC_KEY_PATH
        .read_text(encoding="utf-8")
        .strip()
    )

    if not public_key:
        raise ValueError(
            "VAPID public key file is empty."
        )

    return public_key

def save_push_subscription(user_id, subscription_info):

    if not isinstance(subscription_info, dict):
        raise ValueError(
            "Push subscription must be a JSON object."
        )

    endpoint = str(
        subscription_info.get("endpoint", "")
    ).strip()

    keys = subscription_info.get("keys") or {}

    if not endpoint:
        raise ValueError(
            "Push subscription endpoint is missing."
        )

    if not keys.get("p256dh") or not keys.get("auth"):
        raise ValueError(
            "Push subscription encryption keys are missing."
        )

    now = datetime.utcnow().isoformat()

    subscription_json = json.dumps(subscription_info)

    connection = get_push_database_connection()

    try:

        existing = connection.execute(
            """
            SELECT id
            FROM push_subscriptions
            WHERE endpoint = ?
            """,
            (endpoint,)
        ).fetchone()

        if existing:

            subscription_id = existing["id"]

            # Update the browser subscription without
            # transferring it away from another account.
            connection.execute(
                """
                UPDATE push_subscriptions
                SET subscription_json = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    subscription_json,
                    now,
                    subscription_id
                )
            )

        else:

            cursor = connection.execute(
                """
                INSERT INTO push_subscriptions
                (
                    user_id,
                    endpoint,
                    subscription_json,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    endpoint,
                    subscription_json,
                    now,
                    now
                )
            )

            subscription_id = cursor.lastrowid

        # Link the subscription to this account.
        # The same browser subscription can belong
        # to more than one DermaAI account.
        connection.execute(
            """
            INSERT OR IGNORE INTO push_subscription_users
            (
                subscription_id,
                user_id,
                created_at
            )
            VALUES (?, ?, ?)
            """,
            (
                subscription_id,
                user_id,
                now
            )
        )

        connection.commit()

    finally:
        connection.close()

def remove_push_subscription(user_id, endpoint):

    endpoint = str(endpoint or "").strip()

    if not endpoint:
        return

    connection = get_push_database_connection()

    try:

        subscription = connection.execute(
            """
            SELECT id
            FROM push_subscriptions
            WHERE endpoint = ?
            """,
            (endpoint,)
        ).fetchone()

        if not subscription:
            return

        subscription_id = subscription["id"]

        # Remove this account's association only.
        connection.execute(
            """
            DELETE FROM push_subscription_users
            WHERE subscription_id = ?
              AND user_id = ?
            """,
            (
                subscription_id,
                user_id
            )
        )

        # Keep the browser subscription if another
        # DermaAI account is still associated with it.
        remaining = connection.execute(
            """
            SELECT 1
            FROM push_subscription_users
            WHERE subscription_id = ?
            LIMIT 1
            """,
            (subscription_id,)
        ).fetchone()

        # Delete the subscription only when no account
        # associations remain.
        if not remaining:

            connection.execute(
                """
                DELETE FROM push_subscriptions
                WHERE id = ?
                """,
                (subscription_id,)
            )

        connection.commit()

    finally:
        connection.close()


def send_push_to_user(
    user_id,
    title,
    body,
    url="/"
):
    """
    Sends push notifications to browser subscriptions
    associated with the specified DermaAI account.
    """
    if not VAPID_PRIVATE_KEY_PATH.exists():
        logging.warning(
            "Push notification skipped: VAPID private key not found."
        )
        return 0

    # Fetch the subscriptions linked to this account.
    connection = get_push_database_connection()

    try:
        subscriptions = connection.execute(
            """
            SELECT DISTINCT
                ps.id,
                ps.endpoint,
                ps.subscription_json
            FROM push_subscriptions AS ps
            JOIN push_subscription_users AS psu
                ON psu.subscription_id = ps.id
            WHERE psu.user_id = ?
            """,
            (user_id,)
        ).fetchall()

    finally:
        connection.close()

    if not subscriptions:
        logging.info(
            "No push subscriptions found for user_id=%s",
            user_id
        )
        return 0

    payload = json.dumps(
        {
            "title": str(title),
            "body": str(body),
            "url": str(url or "/"),
            "icon": "/frontend/icon-192.png"
        }
    )

    sent_count = 0

    for row in subscriptions:
        try:
            subscription_info = json.loads(
                row["subscription_json"]
            )

            webpush(
                subscription_info=subscription_info,
                data=payload,
                vapid_private_key=str(
                    VAPID_PRIVATE_KEY_PATH
                ),
                vapid_claims={
                    "sub": VAPID_SUBJECT
                },
                ttl=3600
            )

            # The push service accepted the notification.
            sent_count += 1

        except WebPushException as error:
            status_code = getattr(
                error,
                "status_code",
                None
            )

            logging.warning(
                "Web Push failed for subscription %s: %s",
                row["id"],
                error
            )

            # Remove expired subscriptions and their mappings.
            if status_code in {404, 410}:
                cleanup_connection = (
                    get_push_database_connection()
                )

                try:
                    cleanup_connection.execute(
                        """
                        DELETE FROM push_subscription_users
                        WHERE subscription_id = ?
                        """,
                        (row["id"],)
                    )

                    cleanup_connection.execute(
                        """
                        DELETE FROM push_subscriptions
                        WHERE id = ?
                        """,
                        (row["id"],)
                    )

                    cleanup_connection.commit()

                finally:
                    cleanup_connection.close()

        except Exception as error:
            logging.warning(
                "Unexpected push notification error "
                "for subscription %s: %s",
                row["id"],
                error
            )

    return sent_count


              
            
