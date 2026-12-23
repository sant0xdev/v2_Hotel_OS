from db_connection import connect
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError
ph = PasswordHasher()
from fastapi import HTTPException, Response, Request, Depends, Cookie
# from token_service import generate_secure_token_with_expiry, verify_token, find_session_by_token
import token_service

def user_exists(username: str):
    with connect('data/hotel.db') as (users, cursor):
        return cursor.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone() is not None

def get_user_id_by_username(username: str):
    with connect('data/hotel.db') as (users, cursor):
        result = cursor.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        return result[0] if result else None

def load_session(token: str = Depends(lambda request: request.cookies.get("session_token"))):
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized: No token provided")
    session = token_service.find_session_by_token(token)
    print(f"Session found: {session}")  # Debugging statement to check the session details
    if not session:
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid or expired token")
    return session  # Return the user_id associated with the valid token

# adds a new user to the database after checking if the username already exists. If the username exists, it prompts the user to enter a different username. It hashes the password using Argon2 before storing it in the database. It also creates a session.json file to store the logged-in user's information.
def add_user(username=None, password=None,role="receptionist",token = Cookie(default=None, alias="session_token"), request: Request = None):
    if token:
        raise HTTPException(status_code=400, detail="User already logged in. Please log out before creating a new user.")
    with connect('data/hotel.db') as (users, cursor):
        if cursor.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone():
            raise HTTPException(status_code=400, detail="User already exists. Please choose a different username.")
        try:
            password_hash = ph.hash(password)  # Hash the password using Argon2
            cursor.execute("INSERT INTO users(username,password_hash,role) VALUES (?,?,?)" ,(username,password_hash,role))
            user_id = cursor.lastrowid
            # create a token and save it browserside in the user's browser as a cookie for session management
            users.commit()
            save_session(request, token=token_service.generate_secure_token_with_expiry(user_id)) # generate a secure token with expiry and save it in the user's browser as a cookie for session management
            return True
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"An error occurred: {e}")

def verify_login(token: str):
    session = token_service.find_session_by_token(token) # gives user_id if the token is valid and not expired, otherwise return None
    if not session or not isinstance(session["user_id"], int):
        return False

    with connect('data/hotel.db') as (users, cursor):
        return cursor.execute(
            "SELECT 1 FROM users WHERE id = ?", (session["user_id"],)
        ).fetchone() is not None


# password checker function that checks if the username exists in the database and verifies the password against the hash stored in the database. If the username does not exist or the password is incorrect, it returns False; otherwise, it returns True.
def password_checker(username, plain_password):
    with connect('data/hotel.db') as (users, cursor):
        if username is None or plain_password is None:
            raise HTTPException(status_code=400, detail="Username and password must be provided")
        password_hash = cursor.execute("SELECT password_hash FROM users WHERE username = ?", (username,)).fetchone()
        password_hash = password_hash[0] if password_hash else None
        if password_hash is None:
            raise HTTPException(status_code=404, detail="User not found")

        if password_verifier(plain_password, password_hash):  # Verify the password against the hash
            return True
        else:
            raise HTTPException(status_code=401, detail="Invalid username or password.")
    


# verifies the password against the hash using Argon2
def password_verifier(plain_password, password_hash):
    try:
        return ph.verify(password_hash, plain_password)
    except Exception as e:
        return False
    
# saving the token by the server clientside using the backend
def save_session(response: Response,token = Cookie(default=None, alias="session_token")):
    # asking the user's browser to store the token in a cookie
    response.set_cookie(
    key="session_token",
    value=token,
    httponly=True,
    secure=True,
    samesite="lax",
    max_age=3600 # 1 hr in seconds
    )
    return True


# updates the user's password in the database after verifying the old password. If the user is already logged in, it allows changing the password without providing the old password. It also updates the session.json file with the new password.
def update_user(username=None, new_password=None,token: str | None = Cookie(default=None, alias="session_token")):
    if not (token and token_service.verify_token(token)):
        raise HTTPException(status_code=401, detail="Unauthorized: Please provide a valid token or login credentials.")
    with connect('data/hotel.db') as (users, cursor):
        try:
            new_password_hash = ph.hash(new_password)  # Hash the new password
            cursor.execute("UPDATE users SET password_hash = ? WHERE username = ?",(new_password_hash,username))
            return True
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"An error occurred: {e}")

# DELETE
def delete_session(response: Response):
    response.delete_cookie(key="session_token")
    return True

def delete_user(username=None, token=Cookie(default=None, alias="session_token")):
    if not(token and token_service.verify_token(token)):
        raise HTTPException(status_code=401, detail="Unauthorized: Please provide a valid token or login credentials.")
    
    with connect('data/hotel.db') as (users, cursor):
        try:
            cursor.execute("DELETE FROM users WHERE username = ?",(username,))
            return True
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"An error occurred: {e}")
