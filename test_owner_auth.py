
import requests
from getpass import getpass

API_KEY = input("Enter Firebase Web API Key: ").strip()
EMAIL = input("Enter Owner Email: ").strip()
PASSWORD = getpass("Enter Owner Firebase Password: ")

# Step 1: Firebase login
firebase_url = (
    "https://identitytoolkit.googleapis.com/v1/"
    f"accounts:signInWithPassword?key={API_KEY}"
)

firebase_response = requests.post(
    firebase_url,
    json={
        "email": EMAIL,
        "password": PASSWORD,
        "returnSecureToken": True,
    },
    timeout=30,
)

if firebase_response.status_code != 200:
    print("Firebase login failed:")
    print(firebase_response.json())
    raise SystemExit(1)

firebase_data = firebase_response.json()
id_token = firebase_data["idToken"]

print("\nFirebase login successful.")
print("Firebase UID:", firebase_data["localId"])

# Step 2: Call FastAPI
api_response = requests.get(
    "http://127.0.0.1:8000/api/v1/auth/me",
    headers={"Authorization": f"Bearer {id_token}"},
    timeout=30,
)

print("\nFastAPI Status Code:", api_response.status_code)
print("FastAPI Response:")
print(api_response.text)
