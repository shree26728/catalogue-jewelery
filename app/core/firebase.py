
from pathlib import Path

import firebase_admin
from firebase_admin import credentials

from app.core.config import settings


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Firebase service account JSON
FIREBASE_CREDENTIALS = (
    BASE_DIR / "secrets" / "firebasekey.json"
)


def initialize_firebase():
    """
    Initialize Firebase Admin SDK.
    Reuse the existing Firebase app if already initialized.
    """

    try:
        return firebase_admin.get_app()

    except ValueError:
        if not FIREBASE_CREDENTIALS.exists():
            if settings.FIREBASE_USE_DEFAULT_CREDENTIALS:
                options = (
                    {"projectId": settings.GOOGLE_CLOUD_PROJECT}
                    if settings.GOOGLE_CLOUD_PROJECT else None
                )
                return firebase_admin.initialize_app(options=options)
            raise FileNotFoundError(
                f"Firebase credentials not found: "
                f"{FIREBASE_CREDENTIALS}"
            )

        credential = credentials.Certificate(
            str(FIREBASE_CREDENTIALS)
        )

        return firebase_admin.initialize_app(credential)


firebase_app = initialize_firebase()
