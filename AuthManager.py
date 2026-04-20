import logging
import json
import os
from fastapi.responses import RedirectResponse


class AuthManager:
    
    USERLIST_FILE = "data/userlist.json"

    def __init__(self):
        logging.debug("Initializing AuthManager")
        self.name = None
        self.email = None
        os.makedirs("data", exist_ok=True)
        if not os.path.exists(self.USERLIST_FILE):
            with open(self.USERLIST_FILE, "w") as f:
                json.dump([], f)

    def set_profile(self, name: str, email: str):
        logging.info(f"Setting profile: name={name}, email={email}")
        self.name = name
        self.email = email

    def clear(self):
        logging.debug("Clearing profile information")
        self.name = None
        self.email = None

    def is_authenticated(self):
        logging.debug(f"Authenticating user: {self.__dict__}")
        if not self.email:
            logging.debug(f"User {self.email} not authenticated, redirecting to /login")
            return RedirectResponse(url="/login", status_code=302)

    def signup_user(self, name: str, email: str, password: str):
        """Add or update a user in userlist.json"""
        logging.debug(f"Attempting signup for: name={name}, email={email}")
        try:
            with open(self.USERLIST_FILE, "r") as f:
                users = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            users = []

        for user in users:
            if user["email"] == email:
                logging.info(f"User {email} already exists. Updating password and name.")
                user["password"] = password
                user["name"] = name  # optionally update name too
                with open(self.USERLIST_FILE, "w") as f:
                    json.dump(users, f, indent=2)
                logging.info(f"User {email} password updated.")
                return {"success": True, "message": "Password updated for existing user."}

        users.append({
            "name": name,
            "email": email,
            "password": password
        })

        with open(self.USERLIST_FILE, "w") as f:
            json.dump(users, f, indent=2)

        logging.info(f"User {email} signed up successfully")
        return {"success": True, "message": "User registered successfully."}


    def login_user(self, email: str, password: str):
        """Check user login credentials"""
        with open(self.USERLIST_FILE, "r") as f:
            users = json.load(f)

        for user in users:
            if user["email"] == email and user["password"] == password:
                logging.debug(f"User {email} logged in successfully: {user}")
                self.set_profile(user["name"], user["email"])
                return {
                    "success": True,
                    "name": user["name"],
                    "email": user["email"]
                }
        logging.warning(f"Login failed for {email}")
        self.clear()
        return {"success": False, "message": "Invalid email or password."}

    def update_profile(self, email: str, new_name: str):
        """Update the user's name in userlist.json"""
        logging.debug(f"Updating profile for {email} with new name: {new_name}")

        # Load the JSON file safely
        try:
            with open(self.USERLIST_FILE, "r") as f:
                users = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logging.error(f"User list file error: {e}")
            return {"success": False, "message": "User list not found or corrupted."}

        # Track if the user exists before writing changes
        user_found = False
        for user in users:
            if user.get("email") == email:
                user["name"] = new_name
                user_found = True
                break  # Stop looping once found

        if user_found:
            # Write changes back to the file only once
            try:
                with open(self.USERLIST_FILE, "w") as f:
                    json.dump(users, f, indent=2)
                logging.debug(f"User {email} name updated to {new_name}")

                # Ensure instance attribute updates (if relevant)
                if hasattr(self, "email") and self.email == email:
                    self.name = new_name

                return {"success": True, "message": "Profile updated successfully."}
            except IOError as e:
                logging.error(f"Failed to write updated user list: {e}")
                return {"success": False, "message": "Error updating profile."}
        else:
            logging.warning(f"User {email} not found for profile update.")
            return {"success": False, "message": "User not found."}