from db_connection import connect
from datetime import date
from fastapi import FastAPI, APIRouter, HTTPException, Cookie
from pydantic import BaseModel
import hashlib
import time
class Stays(BaseModel):
    actual_check_in: date
    actual_check_out: date

router = APIRouter()
def find_role_by_token(token: str):
    if token is None or not isinstance(token, str) or not token:
        return None
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with connect('data/hotel.db') as (sessions, cursor):
        try:
            cursor.execute("SELECT user_id FROM sessions WHERE token_hash = ? AND revoked_at = NULL ", (token_hash,))
            session = cursor.fetchone()
            if session:
                user_id = session[0]
                cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
                role = cursor.fetchone()
                if role:
                    return role[0]  # Return the role of the user
                else:
                    return None
            else:
                return None
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"An error occurred while retrieving the role: {str(e)}")

def find_user_id_by_token(token: str):
    if token is None or not isinstance(token, str) or not token:
        return None
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with connect('data/hotel.db') as (sessions, cursor):
        try:
            cursor.execute("SELECT user_id FROM sessions WHERE token_hash = ?", (token_hash,))
            session = cursor.fetchone()
            if session:
                return session[0]  # Return the user_id associated with the valid token
            else:
                return None
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"An error occurred while retrieving the user_id: {str(e)}")
# Record a stay
@router.post("/record") 
def record_stay(stay: Stays, token: str | None = Cookie(default=None, alias="session_token")): # inputs are given as query parameters in the URL
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized: Please provide a valid token.")
    if not find_role_by_token(token) == "admin":
        raise HTTPException(status_code=403, detail="Forbidden: You do not have permission to perform this action.")
    reservation_id = find_reservation_id_by_token(token)
    try:
        with connect('data/hotel.db') as (conn, cursor):
            cursor.execute("INSERT INTO stays (reservation_id, actual_check_in, actual_check_out) VALUES (?, ?, ?)", (reservation_id, stay.actual_check_in, stay.actual_check_out))
            # update the reservation status to "completed" in the reservations table
            cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("checked_in", stay.reservation_id))
            return {"message": "Stay recorded successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record stay: {str(e)}")

# Read a stay by reservation ID
@router.get("/")
def get_stay(token: str | None = Cookie(default=None, alias="session_token")): # inputs are given as query parameters in the URL
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized: Please provide a valid token.")
    reservation_id = find_reservation_id_by_token(token)
    if not find_role_by_token(token) == "admin":
        # if it is their own stay allow them to view it, otherwise raise an exception
        user_id = find_user_id_by_token(token)
        with connect('data/hotel.db') as (conn, cursor):
            username = cursor.execute("SELECT username FROM users WHERE user_id = ?", (user_id,))
            cursor.execute("SELECT * FROM reservations WHERE id = ? AND username = ?", (reservation_id, username))
            reservation = cursor.fetchone()
        if reservation:
            return {"reservation_id": reservation[0], "customer_name": reservation[1], "room_id": reservation[2], "actual_check_in": reservation[3], "actual_check_out": reservation[4]}
        else:
            raise HTTPException(status_code=403, detail="You have no reservations")
    # for admin

    with connect('data/hotel.db') as (conn, cursor):
        cursor.execute("SELECT * FROM stays WHERE reservation_id = ?", (reservation_id,))
        stay = cursor.fetchone()
        if stay:
            return {"reservation_id": stay[1], "actual_check_in": stay[2], "actual_check_out": stay[3]}
        else:
            raise HTTPException(status_code=404, detail="Stay not found")
    
def find_reservation_id_by_token(token: str):
    if token is None or not isinstance(token, str) or not token:
        return None
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with connect('data/hotel.db') as (sessions, cursor):
        try:
            cursor.execute("SELECT user_id FROM sessions WHERE token_hash = ?", (token_hash,))
            session = cursor.fetchone()
            if session and session[5] == None and session[4] >= int(time.time()):
                user_id = session[1] # for user_id
                cursor.execute("SELECT id FROM reservations WHERE user_id = ?", (user_id,))
                reservation = cursor.fetchone()
                if reservation:
                    return reservation[0]  # Return the reservation_id associated with the valid token
                else:
                    return None
            else:
                return None
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"An error occurred while retrieving the reservation_id: {str(e)}")

# stay gets updated when the user checks out
@router.put("/update-checkout/")
def update_stay_checkout(actual_check_out: date,token: str | None = Cookie(default=None, alias="session_token")): # inputs are given as query parameters in the URL
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized: Please provide a valid token.")
    if not find_role_by_token(token) == "admin":
        raise HTTPException(status_code=403, detail="Forbidden: You do not have permission to perform this action.")
    reservation_id = find_reservation_id_by_token(token) # get the reservation_id from the logged-in user's token
    if reservation_id is None:
        raise HTTPException(status_code=404, detail="Reservation not found for the given token")

    with connect('data/hotel.db') as (conn, cursor):
        cursor.execute("UPDATE stays SET actual_check_out = ? WHERE reservation_id = ?", (actual_check_out, reservation_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Stay not found")
        # update the reservation status to "completed" in the reservations table
        cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("completed", reservation_id))
        return {"message": "Stay checkout updated successfully"}

