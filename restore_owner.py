from firebase_admin import auth
from app.core.firebase import firebase_app
from getpass import getpass

OWNER_UID = "TwKjiKyEQKPG0GDlAlC8dkA8ji42"

password = getpass("Enter a new password: ")

if len(password) < 6:
    raise ValueError("Password must contain at least 6 characters.")

user = auth.update_user(
    OWNER_UID,
    password=password,
    app=firebase_app,
)

print("Main Owner password updated successfully.")
print("UID:", user.uid)