import sqlite3
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError
ph = PasswordHasher()
from fastapi import HTTPException, Response
from token_service import generate_secure_token_with_expiry, verify_token, find_session_by_token


# adds a new user to the database after checking if the username already exists. If the username exists, it prompts the user to enter a different username. It hashes the password using Argon2 before storing it in the database. It also creates a session.json file to store the logged-in user's information.
def add_user(username=None, password=None,role="receptionist"):
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    if cursor.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone():
        raise HTTPException(status_code=400, detail="User already exists. Please choose a different username.")
    try:
        password_hash = ph.hash(password)  # Hash the password using Argon2
        cursor.execute("INSERT INTO users(username,password_hash,role) VALUES (?,?,?)" ,(username,password_hash,role))
        # create a token and save it browserside in the user's browser as a cookie for session management
        save_session(generate_secure_token_with_expiry(username)) # generate a secure token with expiry and save it in the user's browser as a cookie for session management
        users.commit()
        return True
    except Exception as e:
        users.rollback()
        print(f"An error occurred: {e}")
        return False
    finally:
        users.close()

def verify_login(token):
    session = find_session_by_token(token) # gives user_id if the token is valid and not expired, otherwise return None
    if session["user_id"] is not None:
        return True
    else:
        return False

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
    finally:
        users.close()

# checks if the user exists in the database
def user_exists(username):
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    exists = cursor.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone() is not None
    users.close()
    return True if exists else False


# verifies the password against the hash using Argon2
def password_verifier(plain_password, password_hash):
    try:
        return ph.verify(password_hash, plain_password)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during password verification: {str(e)}")

# saving the token by the server clientside using the backend
def save_session(response: Response,token):
    # asking the user's browser to store the token in a cookie
    response.set_cookie(
    key="session_token",
    value=token,
    httponly=True,
    secure=True,
    samesite="lax",
    max_age=86400 # 1 day in seconds
    )
    return True


# updates the user's password in the database after verifying the old password. If the user is already logged in, it allows changing the password without providing the old password. It also updates the session.json file with the new password.
def update_user(username=None, old_password=None, new_password=None , token=None):
    if token:
        verify_token(token) # token sent by the user in the request header, if the user is already logged in, it allows changing the password without providing the old password.
    else:# assuming the user is not logged in, it checks if the username and old password are provided. If not, it prompts the user to enter them. It then verifies the old password against the database and updates the password with the new hashed password if the verification is successful.
        raise HTTPException(status_code=401, detail="Unauthorized: Please provide a valid token or login credentials.")
    
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    try:
        new_password_hash = ph.hash(input("Enter New password: "))  # Hash the new password
        cursor.execute("UPDATE users SET password_hash = ? WHERE username = ?",(new_password_hash,username))
        save_session(username, new_password, "receptionist")  # Update session with new password
        users.commit()
        return True
    except Exception as e:
        users.rollback()
        raise HTTPException(status_code=500, detail=f"An error occurred: {e}")
    finally:
        users.close()

# DELETE
def delete_session(response: Response):
    response.delete_cookie(key="session_token")
    return True

def delete(username=None, token=None):
    if token and not verify_token(token):
        raise HTTPException(status_code=401, detail="Unauthorized: Please provide a valid token or login credentials.")
    elif token and verify_token(token):
        pass # user is already logged in, proceed to delete the user
    else:
        raise HTTPException(status_code=401, detail="Unauthorized: Please provide a valid token or login credentials.")
    
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    try:
        cursor.execute("DELETE FROM users WHERE username = ?",(username,))  
        users.commit()
        return True
    except Exception as e:
        users.rollback()
        raise HTTPException(status_code=500, detail=f"An error occurred: {e}")
    finally:
        users.close()
