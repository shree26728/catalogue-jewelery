
from datetime import datetime, timezone

from firebase_admin import auth
from sqlalchemy import select, func, or_

from app.core.firebase import firebase_app
from app.database.session import SessionLocal
from app.modules.users.models import User


def create_owner():
    print("=== Main Owner Bootstrap ===")

    firebase_uid = input("Enter Firebase Owner UID: ").strip()
    full_name = input("Enter Owner full name: ").strip()

    if not firebase_uid or not full_name:
        print("Firebase UID and full name are required.")
        return

    try:
        # Verify the Firebase account
        firebase_user = auth.get_user(firebase_uid, app=firebase_app)

        if not firebase_user.email:
            print("Firebase account does not have an email.")
            return

        if not firebase_user.email_verified:
            print("Firebase email is not verified. Cannot create Owner.")
            return

        if firebase_user.disabled:
            print("Firebase account is disabled.")
            return

        email = firebase_user.email.strip().lower()

        with SessionLocal() as db:
            existing_user = db.scalar(
                select(User).where(
                    or_(
                        User.firebase_uid == firebase_uid,
                        func.lower(User.email) == email,
                    )
                )
            )

            if existing_user:
                print("A user with this Firebase UID or email already exists.")
                return

            owner = User(
                firebase_uid=firebase_uid,
                full_name=full_name,
                email=email,
                mobile_number=None,
                shop_id=None,
                role="OWNER",
                approval_status="APPROVED",
                email_verified_at=datetime.now(timezone.utc),
                mobile_verified_at=None,
            )

            db.add(owner)
            db.commit()
            db.refresh(owner)

            print("\nMain Owner created successfully!")
            print(f"Database User ID : {owner.id}")
            print(f"Firebase UID     : {owner.firebase_uid}")
            print(f"Email            : {owner.email}")
            print(f"Role             : {owner.role}")
            print(f"Status           : {owner.approval_status}")

    except auth.UserNotFoundError:
        print("Firebase UID not found.")
    except Exception as error:
        print(f"Owner creation failed: {error}")


if __name__ == "__main__":
    create_owner()
