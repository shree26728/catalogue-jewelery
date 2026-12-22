"""Create an approved OWNER for an existing verified Firebase account."""

import argparse
import sys
from datetime import datetime, timezone
from uuid import uuid4

from firebase_admin import auth
from firebase_admin.exceptions import FirebaseError
from google.auth.exceptions import GoogleAuthError
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.modules.users.models import User


def create_owner(db, account, full_name, *, dry_run=False):
    """Validate and insert within the caller's transaction. Never promote another role."""
    full_name = full_name.strip()
    email = (account.email or "").strip().lower()
    if not 1 <= len(full_name) <= 150:
        raise ValueError("Enter a full name of up to 150 characters.")
    if account.disabled:
        raise ValueError("This Firebase account is disabled.")
    if not email or not account.email_verified:
        raise ValueError("Verify this account's email in Firebase first.")

    # Core queries avoid loading unrelated ORM relationships in this standalone CLI.
    users = User.__table__
    existing = db.execute(
        select(users.c.id, users.c.firebase_uid, users.c.email, users.c.role)
        .where(or_(users.c.firebase_uid == account.uid, func.lower(users.c.email) == email))
    ).all()
    if existing:
        row = existing[0]
        if (len(existing) == 1 and row.firebase_uid == account.uid
                and row.email.lower() == email and row.role == "OWNER"):
            return f"Already an OWNER ({row.id}). No changes made."
        raise ValueError("Firebase UID or email already belongs to an application user. No role changed.")
    if dry_run:
        return "Eligible for OWNER creation. Dry run completed without writing."

    owner_id = uuid4()
    db.execute(users.insert().values(
        id=owner_id,
        firebase_uid=account.uid,
        full_name=full_name,
        email=email,
        mobile_number=None,
        shop_id=None,
        role="OWNER",
        approval_status="APPROVED",
        email_verified_at=datetime.now(timezone.utc),
        mobile_verified_at=None,
    ))
    return f"Created approved OWNER ({owner_id})."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    identity = parser.add_mutually_exclusive_group()
    identity.add_argument("--email", help="Verified Firebase email")
    identity.add_argument("--uid", help="Firebase user ID")
    parser.add_argument("--name", help="Owner's full name")
    parser.add_argument("--dry-run", action="store_true", help="Check eligibility without saving")
    args = parser.parse_args()

    try:
        from app.core.firebase import firebase_app
        from app.database.session import SessionLocal

        if args.uid is not None:
            account = auth.get_user(args.uid.strip(), app=firebase_app)
        else:
            email = args.email or input("Verified Firebase email: ")
            account = auth.get_user_by_email(email.strip(), app=firebase_app)
        name = args.name or input("Owner full name: ")
        with SessionLocal.begin() as db:
            result = create_owner(db, account, name, dry_run=args.dry_run)
        print(result)
        return 0
    except auth.UserNotFoundError:
        error = "No user found in the configured Firebase project."
    except (FirebaseError, GoogleAuthError, FileNotFoundError):
        error = "Cannot access Firebase. Check the Admin credentials and project."
    except IntegrityError:
        error = "Database constraints prevented creation. Check for duplicates and pending migrations."
    except SQLAlchemyError:
        error = "Database operation failed. Check PostgreSQL and the Alembic revision."
    except ValueError as exc:
        error = str(exc)
    except (EOFError, KeyboardInterrupt):
        error = "Cancelled."
    print(error, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
