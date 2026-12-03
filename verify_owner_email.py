
from firebase_admin import auth
from app.core.firebase import firebase_app

firebase_uid = input("Enter Firebase Owner UID: ").strip()

try:
    user = auth.get_user(firebase_uid, app=firebase_app)

    if user.email_verified:
        print("Email is already verified.")
    elif not user.email:
        print("Firebase account has no email address.")
    else:
        link = auth.generate_email_verification_link(
            user.email,
            app=firebase_app
        )

        print("\nVerification link generated.")
        print("Open this link in your browser:")
        print(link)

except auth.UserNotFoundError:
    print("Firebase user not found.")
except Exception as error:
    print(f"Error: {error}")
