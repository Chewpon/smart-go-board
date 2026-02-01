import os
import secrets
import string
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

def generate_password(length=16):
    """Generate a secure random password."""
    alphabet = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(alphabet) for i in range(length))

def get_credentials():
    """
    Retrieve credentials from environment variables or generate them.
    Returns: (username, password)
    """
    username = os.getenv("APP_USERNAME")
    password = os.getenv("APP_PASSWORD")

    if not username:
        username = "admin" # Default username
        # Only print if we are actually generating it (to avoid log spam on restarts if env is set)
        print(f"[AUTH] No APP_USERNAME found. Using default: '{username}'")

    if not password:
        password = generate_password()
        print(f"[AUTH] No APP_PASSWORD found. Generated temporary password: '{password}'")
        print("[AUTH] Please set APP_USERNAME and APP_PASSWORD in .env for persistent credentials.")
    
    return username, password
