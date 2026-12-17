# implemented CRUD operations for the login modules
import os
import sqlite3
from dotenv import load_dotenv
import json
from argon2 import PasswordHasher,extract_parameters
from argon2.exceptions import InvalidHashError
ph = PasswordHasher()

# checks if the password is already hashed by trying to extract parameters from it. If it can extract parameters without raising an exception, it returns True; otherwise, it returns False.
def is_already_hashed(password: str) -> bool:
  try:
    extract_parameters(password)
    return True
  except (InvalidHashError, TypeError):
    return False

# loads the env file from the root directory and creates a dictionary to hold the variables. This function is used to load the database connection details from the env file.
def load_env():
    load_dotenv("dot.env")
    # creating a dictionary to hold variables
    env_vars = {
        # "API_KEY": os.getenv("API_KEY"),
        # "API_SECRET": os.getenv("API_SECRET"),
        "DB_HOST": os.getenv("DB_HOST"),
        "DB_USER": os.getenv("DB_USER"),
        "DB_PASSWORD": os.getenv("DB_PASSWORD"),
        "DB_NAME": os.getenv("DB_NAME")
    }
    return env_vars

# adds a new user to the database after checking if the username already exists. If the username exists, it prompts the user to enter a different username. It hashes the password using Argon2 before storing it in the database. It also creates a session.json file to store the logged-in user's information.
def add_user(username=None, password=None,role="receptionist"):
    if username is None or password is None:
        username,password = terminal_input() # fallback options for testing purposes
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    while cursor.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone():
        print("Username already exists. Please choose a different username.")
        username = input("Username: ")

    try:
        password_hash = ph.hash(password)  # Hash the password using Argon2
        cursor.execute("INSERT INTO users(username,password_hash,role) VALUES (?,?,?)" ,(username,password_hash,role))
        save_session(username, password, "receptionist")
        users.commit()
        return True
    except Exception as e:
        users.rollback()
        print(f"An error occurred: {e}")
        return False
    finally:
        users.close()

# terminal_input functions to get username and password from the user
def terminal_input():
    username = input("Username: ")
    password = input("Password: ")
    return username,password

def terminal_login():
    username = input("Username: ")
    password = input("Password: ")
    return login(username,password)

def terminal_update():
    username = input("Username: ")
    old_password = input("Old Password: ")
    new_password = input("New Password: ")
    return update_user(username, old_password, new_password)

# password checker function that checks if the username exists in the database and verifies the password against the hash stored in the database. If the username does not exist or the password is incorrect, it returns False; otherwise, it returns True.
def password_checker(username, plain_password):
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()

    password_hash = cursor.execute("SELECT password_hash FROM users WHERE username = ?", (username,)).fetchone()
    password_hash = password_hash[0] if password_hash else None
    if password_hash is None:
        print("Invalid username or password.")
        users.close()
        return False
    
    try:
        if password_verifier(plain_password, password_hash):  # Verify the password against the hash
            return True
        else:
            print("Invalid username or password.")
            return False
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during password verification: {str(e)}")
        print(f"An error occurred during password verification: {e}")
        return False
    finally:
        users.close()

# checks if the user exists in the database
def user_exists(username):
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    exists = cursor.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone() is not None
    users.close()
    return True if exists else False

# hashes the password using Argon2 if it's not already hashed
def password_hasher(password):
    if is_already_hashed(password):
        return password  # Return the password as is if it's already hashed
    else:
        return ph.hash(password)  # Hash the password using Argon2

# verifies the password against the hash using Argon2
def password_verifier(plain_password, password_hash):
    try:
        return ph.verify(password_hash, plain_password)
    except Exception as e:
        # print(f"An error occurred during password verification: {e}")
        return False

# Login function that checks if the user is already logged in and verifies the username and password against the database
def login(username=None, password=None):
    if verify_login():
        print("You are already logged in.")
        return True
    if username is None or password is None:
        username,password = terminal_input() # fallback options
    # checking the password against the hash stored in the database
    password_checker_result = password_checker(username, password)
    if password_checker_result:
        # creating a session.json file to store the logged-in user's information
        password_hash = password_hasher(password)
        save_session(username, password, "receptionist")
        print("Login successful!")
        return True
    return password_checker(username, password)

# creates a session.json file to store the logged-in user's information which includes the username, password, role, and logged_in status. This file is used to verify if the user is already logged in during subsequent login attempts.
def save_session(username, plain_password, role):
    session_data = {
        "username": username,
        "password": plain_password,
        "role": role,
        "logged_in": "True"
    }
    with open("session.json", "w") as f:
        json.dump(session_data, f)
    print("Session saved successfully.")

# verifies if the user is already logged in by checking the session.json file and comparing the username and password with the database. If the user is already logged in, it returns True; otherwise, it returns False.
def verify_login(username=None, plain_password=None):
    session = retrieve_session()
    # get password from users table in the database and compare with the password in session.json
    if session:
        # security flaw what if someone edits logged_in and sets it to a True value 
        if session.get("logged_in") == "True" and session.get("username") == username and password_checker(session.get("username"),session.get("password")):
            # print("You are already logged in.")
            return True
    else:
        return False

# retrieves the session data from the session.json file if it exists; otherwise, it returns None. This function is used to check if the user is already logged in during subsequent login attempts.
def retrieve_session():
    if os.path.exists("session.json"):
        with open("session.json", "r") as f:
            session = json.load(f)
            return session
    else:
        return None
# updates the user's password in the database after verifying the old password. If the user is already logged in, it allows changing the password without providing the old password. It also updates the session.json file with the new password.
def update_user(username=None, old_password=None, new_password=None):
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    if retrieve_session() is not None:
        session = retrieve_session()
        username = session.get("username")
        old_password = session.get("password")
        if verify_login(username, old_password):
            print("since you are already logged in, you can change your password without providing the old password.")
            try:
                new_password_hash = ph.hash(input("Enter New password: "))  # Hash the new password
                cursor.execute("UPDATE users SET password_hash = ? WHERE username = ?",(new_password_hash,username))
                save_session(username, new_password, "receptionist")  # Update session with new password
                users.commit()
                return True
            except Exception as e:
                users.rollback()
                print(f"An error occurred: {e}")
                return False
            finally:
                users.close()
    print("since you are not logged in, you need to provide the old password to change your password.")
    if username is None:
        username = input("Username: ") # fallback options
    if old_password is None:
        old_password = input("Old Password: ") # fallback options
    if new_password is None:
        new_password = input("New Password: ") # fallback options
    
    if password_checker(username, old_password):
        try:
            new_password_hash = ph.hash(new_password)  # Hash the new password
            cursor.execute("UPDATE users SET password_hash = ? WHERE username = ?",(new_password_hash,username))
            users.commit()
            return True
        except Exception as e:
            users.rollback()
            print(f"An error occurred: {e}")
            return False
        finally:
            users.close()
    else:
        users.close()
        print("Invalid username or password.")
        return False
        
# DELETE
def delete(username=None, password=None):
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    if retrieve_session() is not None:
        session = retrieve_session()
        username = session.get("username")
        password = session.get("password")
        if verify_login(username, password):
            print("since you are already logged in, you can delete your password with providing the old password.")
            try:
                # print("Deleting....") 
                cursor.execute("DELETE FROM users WHERE username = ?",(username,))  
                users.commit()
                return True
            except Exception as e:
                users.rollback()
                print(f"An error occurred: {e}")
                return False
            finally:
                users.close()
    
    if username is None or password is None:
        username,password = terminal_input()
    if password_checker(username, password):
        # print("Deleting user...")
        try:
            cursor.execute("DELETE FROM users WHERE username = ?",(username,))
            users.commit()
            return True
        except Exception as e:
            users.rollback()
            print(f"An error occurred: {e}")
            return False
        finally:
            users.close()
    else:
        users.close()
        print("Invalid username or password.")
        return False
