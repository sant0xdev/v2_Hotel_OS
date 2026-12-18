import secrets # not random because random is not cryptographically secure
import hashlib
import sqlite3
import time
from fastapi import HTTPException

def generate_secure_token():
    token = secrets.token_urlsafe(32) # gives a secure random token of 32 bytes, URL-safe

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()
    return token, token_hash   # return both the token (give it to the user) and its hash for storage(in the database) and verification

def verify_token(token: str, token_hash: str) -> bool:
    # Hash the provided token and compare it with the stored hash
    return hashlib.sha256(token.encode()).hexdigest() == token_hash


def generate_secure_token_with_expiry(user_id: int): # passed as query parameter from the frontend, the user can specify how long the token should be valid for
    sessions = sqlite3.connect('data/hotel.db')
    cursor = sessions.cursor()
    token, token_hash = generate_secure_token()
    created_at = int(time.now())
    expiry_at = created_at + 3600 # 1 hour from now, you can change this to any duration you want
    # stores the hash in the database for verification, the actual token is given to the user and not stored in the database for security reasons
    cursor.execute("INSERT INTO sessions (user_id, token_hash, created_at, expires_at) VALUES (?, ?, ?, ?)", (user_id, token_hash, created_at, expiry_at))
    sessions.commit()
    return token # to hand back to the user, the hash is stored in the database for verification

# return user_id if the token is valid and not expired, otherwise return None
def find_session_by_token(token: str):
    sessions = sqlite3.connect('data/hotel.db')
    cursor = sessions.cursor()
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    try:
        cursor.execute("SELECT * FROM sessions WHERE token_hash = ?", (token_hash,))
        session = cursor.fetchone()
        dic = {
            "session_id": session[0],
            "user_id": session[1],
            "token_hash": session[2],
            "created_at": session[3],
            "expires_at": session[4]
            }
        if session and dic["expires_at"] > int(time.now()): # check if the session is not expired
            return dic # return user_id
        else:
            return None
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred while retrieving the session: {str(e)}")
    finally:
        sessions.close()