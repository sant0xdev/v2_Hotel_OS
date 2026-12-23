from routers import login as login_service
from db_connection import connect
from routers import payments_router
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Cookie
from pydantic import BaseModel
import token_service
import hashlib
import time
from datetime import date
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
router = APIRouter() 

ph = PasswordHasher()

class Reservation(BaseModel):
    # user_id: int  # given by token, not passed by the user, to ensure that the user cannot make a reservation for another user
    #room_id: int # auto-assigned by the system based on availability
    max_guests: int
    start_date: date
    end_date: date

def find_username_by_user_id(user_id: str):
    with connect('data/hotel.db') as (users, cursor):
        cursor.execute("SELECT username FROM users WHERE id = ?", (user_id,))
        username = cursor.fetchone()
    if username:
        return username[0]
    else:
        return None

def find_reservation_by_token_and_user_id(
    user_id: int, token: str | None
) -> tuple | None:
    with connect("data/hotel.db") as (conn, cursor):
        if not token:
            raise HTTPException(status_code=401, detail="Unauthorized")

        token_hash = hashlib.sha256(token.encode()).hexdigest()
        session = cursor.execute(
            """SELECT user_id FROM sessions
               WHERE token_hash = ? AND expires_at > ? AND revoked_at IS NULL""",
            (token_hash, int(time.time())),
        ).fetchone()
        if session is None or session[0] != user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        cursor = conn.execute(
            """SELECT r.*
               FROM reservations AS r
               JOIN users AS u ON u.username = r.customer_name
               WHERE u.id = ?
               ORDER BY r.created_at DESC
               LIMIT 1""",
            (user_id,),
        )
        return cursor.fetchone() # return a tuple containing the reservation details if found, otherwise return None

def assign_room_based_on_availability(max_guests: int, start_date: date, end_date: date):
    with connect('data/hotel.db') as (conn, cursor):
    # chance to include users choice like room type, view, floor etc. in the above query to assign a room based on availability and user preference
        cursor.execute(
            """
            SELECT r.id, r.room_number
            FROM rooms AS r
            JOIN room_types AS rt ON r.room_type_id = rt.id
            WHERE r.status = 'ready'
                AND rt.max_occupancy >= ?
                AND NOT EXISTS (
                    SELECT 1
                    FROM reservations AS existing
                    WHERE existing.room_id = r.id
                    AND existing.status != 'cancelled'
                    AND existing.check_in_date < ?
                    AND existing.check_out_date > ?
                )
            LIMIT 1
            """,
            (max_guests, end_date.isoformat(), start_date.isoformat()),
        )
        room = cursor.fetchone()
        if room:
            room_id, room_number = room
            return room_id, room_number  # Return the room ID and room number if available
        else:
            return None  # No available room found

# Create a reservation
@router.post("/")
def create_reservation(
    reservation: Reservation,
    token: str | None = Cookie(default=None, alias="session_token"),
): # actor =  Depends(login.verify_login) # only logged in users can create a reservation
    # Logic to create a reservation # dict contains user_id
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized: No token provided")
    user_id = token_service.find_session_by_token(token).get("user_id")  # get the user_id from the logged-in user's token
    if user_id is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

    username = find_username_by_user_id(user_id)  # get the username from the logged-in user's token
    if username is None:
        raise HTTPException(
            status_code=401, detail="Session is not linked to an existing user"
        )

    # reservation_data = find_reservation_by_token_and_user_id(user_id, token) 

    check_in_date = reservation.start_date.isoformat()
    check_out_date = reservation.end_date.isoformat()
    with connect('data/hotel.db') as (conn, cursor):
        room_id, room_number = assign_room_based_on_availability(reservation.max_guests, check_in_date, check_out_date)
        if room_id is None:
            raise HTTPException(status_code=400, detail="No available room found for the specified dates and number of guests")
        
        reservation_id = (cursor.execute("SELECT MAX(id) FROM reservations").fetchone()[0] or 0) + 1  # generate a new reservation_id by incrementing the max id in the reservations table
        cursor.execute("INSERT INTO reservations (id, customer_name, room_id, check_in_date, check_out_date,status, total_amount, reservation_fee) VALUES (?, ? ,?, ?, ?, ?, ?, ?)", (reservation_id, username ,room_id, check_in_date, check_out_date, "pending", total_amount, 0))
        conn.commit()
        reservation_fee, total_amount = payments_router.pricing(user_id, reservation_id, room_number) # calculate the total amount based on the room price and number of nights
        # reservation_fee = payments_router.calculate_reservation_fee(total_amount) # calculate the reservation fee based
        payment_response = payments_router.process_payment(user_id, reservation_id, "upi") # Assuming the payment method is UPI. In future, we can add more payment methods like credit card, debit card, net banking etc.
        if payment_response.get("status") != "Success":
            raise HTTPException(status_code=400, detail="Payment failed. Reservation not created.")
        cursor.execute("UPDATE reservations SET total_amount = ?, reservation_fee = ? WHERE id = ?", (total_amount, reservation_fee, reservation_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=500, detail="Failed to create reservation")
        reservation_id = cursor.lastrowid  # get the last inserted reservation_id
        
        conn.commit()
        
        return {"message": "Reservation created successfully"}

@router.get("/")
def get_reservation(token: str | None = Cookie(default=None, alias="session_token") ): # only logged in users can view their reservations
    if token is None:
        raise HTTPException(status_code=401, detail="Unauthorized: No token provided")
    user_id = token_service.find_session_by_token(token).get("user_id")  # get the user_id from the logged-in user's token
    if user_id is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

    username = find_username_by_user_id(user_id)  # get the username from the logged-in user's token
    if username is None:
        raise HTTPException(
            status_code=401, detail="Session is not linked to an existing user"
        )
    reservation_data = find_reservation_by_token_and_user_id(user_id, token)
    if reservation_data:
        return {"reservation": reservation_data}
    else:
        raise HTTPException(status_code=404, detail="Reservation not found")

# to make the project easier maybe tell the user the updating time is not possible 😅 if they have multiple reservations
# Update a reservation by ID
    # @router.put("/") # before the user checks in, they can update their reservation details like changing the room or changing the dates of their stay. After the user checks in, they cannot update their reservation details. Also it does't allow the user to update their reservation to a room that is already booked by another user for the same dates.
    # def update_reservation(token: str | None = Cookie(default=None)):
    #     # Logic to update a reservation by ID
    #     reservation = connect('data/hotel.db')
    #     cursor = reservation.cursor()
    #     user_id = find_user_id_by_token(token)  # get the user_id from the logged-in user's token
    #     username = find_username_by_user_id(user_id)  # get the user_id from the logged-in user's token
    #     # find reservation by ID and user_id to ensure that the user can only delete their own reservation
    #     reservation_id = cursor.execute("SELECT id FROM reservations WHERE user_id = ?", (user_id,)).fetchone()[0]

    #     # find reservation by ID and user_id to ensure that the user can only update their own reservation
    #     cursor.execute("SELECT * FROM reservations WHERE id = ? AND user_id = ?", (reservation_id, user_id))
    #     existing_reservation = cursor.fetchall()

    #     if not existing_reservation:
    #         raise HTTPException(status_code=404, detail="Reservation not found or you do not have permission to update this reservation")   

    #     # we need the room_id of the existing reservation to check if the user is trying to update their reservation to a room that is already booked by another user for the same dates. If the user is trying to update their reservation to a room that is already booked by another user for the same dates, we should not allow the user to update their reservation and return an error message.
    #     cursor.execute("SELECT room_id FROM reservations WHERE id = ?", (reservation_id,))
    #     room_id = cursor.fetchone()[0]
    #     if len(existing_reservation) > 1: # for the MVP, we will not allow the user to have multiple reservations for the same ID. If the user has multiple reservations for the same ID, we should not allow the user to update their reservation and return an error message.
    #         raise HTTPException(status_code=400, detail="Multiple reservations found for the same ID. Please contact the hotel staff for assistance.")
            
    #     # annoyingly, the user can update their reservation details even after they have checked in. To prevent this, we need to check the status of the reservation before allowing the user to update their reservation details. If the status is "checked_in", we should not allow the user to update their reservation details and return an error message.
    #     # we make the user talk with real people 🥹
    #     if existing_reservation[0][5] == "completed" or existing_reservation[0][5] == "checked_in": # check if the reservation status is checked_in, if yes then do not allow the user to update their reservation details
    #         raise HTTPException(status_code=400, detail="Cannot update reservation after check-in or check-out. Please contact the hotel staff for assistance.")
        
    #     # validate that the updating reservation does not conflict with existing reservations for the same room
    #     check_conflict(room_id, Reservation['start_date'], Reservation['end_date'])


# checks if the updating reservation does not conflict with existing reservations for the same room
def check_conflict(room_id: int, start_date: str, end_date: str) -> bool:
    with connect('data/hotel.db') as (reservation, cursor):
        cursor.execute("SELECT * FROM reservations WHERE room_id = ? AND ((check_in_date <= ? AND check_out_date >= ?) OR (check_in_date <= ? AND check_out_date >= ?) AND status != ?)", (room_id, start_date, start_date, end_date, end_date, "cancelled"))
        conflicting_reservation = cursor.fetchone()
    return conflicting_reservation is not None

# Delete a reservation by ID
@router.delete("/")
def delete_reservation(token: str | None = Cookie(default=None, alias="session_token")):    
    # Logic to delete a reservation by ID
    session = token_service.find_session_by_token(token)
    if not session:
        raise HTTPException(status_code = 404, detail = "session not found")  # get the user_id from the logged-in user's token
    user_id = session["user_id"]
    # find reservation by ID and user_id to ensure that the user can only delete their own reservation
    reservation_data = find_reservation_by_token_and_user_id(user_id, token)
    reservation_id = reservation_data[0] if reservation_data else None
    if reservation_id is None:
        raise HTTPException(status_code=404, detail="Reservation not found or you do not have permission to delete this reservation")
    
    with connect('data/hotel.db') as (reservation, cursor):
        try:
             # late fee calculation
            late_fee = payments_router.late_fee_calculation(reservation_id) # call the late fee calculation function to calculate the late fee if the user checks out late. This function will check if the current date is greater than the end date of the reservation. If it is, it will calculate the late fee and call the payments endpoint to charge the late fee to the user.
            cursor.execute("SELECT check_out_date FROM reservations WHERE id = ?", (reservation_id,))
            end_date = cursor.fetchone()
            if end_date:
                end_date = date.fromisoformat(end_date[0]);
                current_date = date.today()
                if current_date > end_date:
                    # call the payments endpoint to charge the late fee to the user
                    payments_router.process_payment(reservation_id, late_fee, "upi") # Assuming the payment method is UPI. In future, we can add more payment methods like credit card, debit card, net banking etc.
                    cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("cancelled", reservation_id))
                    reservation.commit()
                else:
                    # if the user checks out before the end date, we can just cancel the reservation without charging any late fee
                    cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("cancelled", reservation_id))
                    reservation.commit()
            return {"message": "Reservation deleted successfully"}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete reservation: {str(e)}")

