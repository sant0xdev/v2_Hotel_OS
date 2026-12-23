import secrets # not random because random is not cryptographically secure
import hashlib
import time
from fastapi import HTTPException, Cookie, Depends
from db_connection import connect

def generate_secure_token():
    token = secrets.token_urlsafe(32) # gives a secure random token of 32 bytes, URL-safe

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()
    return token, token_hash   # return both the token (give it to the user) and its hash for storage(in the database) and verification

def verify_token(token: str|None = Cookie(default=None, alias = "session_token"), token_hash: str|None = None) -> bool:
    if not isinstance(token, str) or not token or not token_hash:
        return False
    # Hash the provided token and compare it with the stored hash
    # compare_digest is used to prevent timing attacks
    if secrets.compare_digest(hashlib.sha256(token.encode()).hexdigest(), token_hash): # Verify the token against the hash
        session = find_session_by_token(token)
        if session and session["expires_at"] > int(time.time()) and session["revoked_at"] == None: # check if the session is not expired
            return True
        return False
    else:
        return False


def generate_secure_token_with_expiry(user_id: int): # passed as query parameter from the frontend, the user can specify how long the token should be valid for
    token, token_hash = generate_secure_token()
    created_at = int(time.time())
    expiry_at = created_at + 3600 # 1 hour from now, you can change this to any duration you want
    # stores the hash in the database for verification, the actual token is given to the user and not stored in the database for security reasons
    with connect('data/hotel.db') as (sessions, cursor):
        cursor.execute("INSERT INTO sessions (user_id, token_hash, created_at, expires_at, revoked_at) VALUES (?, ?, ?, ?, ?)", (user_id, token_hash, created_at, expiry_at, None))
    return token # to hand back to the user, the hash is stored in the database for verification

# return user_id if the token is valid and not expired, otherwise return None
def find_session_by_token(token: str):
    if token is None or not isinstance(token, str) or not token:
        return None
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with connect('data/hotel.db') as (sessions, cursor):
        try:
            cursor.execute("SELECT * FROM sessions WHERE token_hash = ?", (token_hash,))
            session = cursor.fetchone()
            dic = {
                "session_id": session[0],
                "user_id": session[1],
                "token_hash": session[2],
                "created_at": session[3],
                "expires_at": session[4],
                "revoked_at": session[5]
                }
            if dic["revoked_at"] != None:
                return None
            if session and dic["expires_at"] > int(time.time()): # check if the session is not expired
                return dic # return user_id
            elif session and dic["expires_at"] <= int(time.time()): # check if the session is expired
                cursor.execute("UPDATE sessions SET revoked_at = ? WHERE token_hash = ?", (int(time.time()), token_hash))
                return None
            else:
                return None
        except Exception as e:
            return None