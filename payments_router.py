from db_connection import connect
from fastapi import APIRouter, HTTPException, Cookie, Depends
from pydantic import BaseModel
import time # for simulating payment confirmation delay in awaiting_payment_confirmation function
from datetime import date
from token_service import verify_token, find_session_by_token

router = APIRouter()

class Payment(BaseModel):
    amount: float # is in paise, so divide by 100 to get the amount in rupees
    payment_method: str

def find_reservation_id_by_token(token: str, actor = Depends(verify_token())):
    # Logic to find reservation_id by token
    with connect('data/hotel.db') as (conn, cursor):
        cursor.execute("SELECT id FROM reservations WHERE token = ?", (token,))
        reservation_id = cursor.fetchone() # returns a tuple of the reservation_id if found, otherwise returns None
    if reservation_id:
        return reservation_id[0] # return the reservation_id as an integer
    else:
        return None

def pricing(user_id, reservation_id, room_number, token = Cookie(default=None, alias="session_token")):
    # Logic to calculate the price for a reservation
    with connect('data/hotel.db') as (conn, cursor):
        # cursor.execute("SELECT room_id, check_in_date, check_out_date FROM reservations WHERE id = ?", (reservation_id,))
          # returns a tuple of (room_id, check_in_date, check_out_date) if found, otherwise returns None
        check_in_date, check_out_date = cursor.execute("SELECT check_in_date,check_out_date FROM reservations WHERE id = ?", (reservation_id,)).fetchone() # returns a tuple of (check_in_date, check_out_date) if found, otherwise returns None
        if check_in_date and check_out_date:
            cursor.execute("SELECT base_price FROM room_types WHERE room_number = ?", (room_number,)) 
            amount = cursor.fetchone() # base_price is in paise, so amount is also in paise
            if amount:
                price_per_night = amount[0]
                from datetime import datetime
                check_in_date = datetime.strptime(check_in_date, "%Y-%m-%d")
                check_out_date = datetime.strptime(check_out_date, "%Y-%m-%d")
                num_nights = (check_out_date - check_in_date).days
                total_price = num_nights * price_per_night # total_price is in paise, so divide by 100 to get the amount in rupees
                reservation_fee = int(total_price * 0.1) # 10% of the total price as reservation fee, in paise
                return reservation_fee, total_price
            else:
                raise HTTPException(status_code=404, detail="Room type not found")
        else:
            raise HTTPException(status_code=404, detail="Reservation not found")

# late fees for cancelling the reservation after the check-in date has passed or for checking out late is calculated in the late_fee_calculation function
def late_fee_calculation(reservation_id: int,token = Cookie(default=None, alias="session_token")):
    # Logic to calculate late fee for a reservation
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized: No token provided")
    with connect('data/hotel.db') as (conn, cursor):
        cursor.execute("SELECT check_out_date FROM reservations WHERE id = ?", (reservation_id,))
        end_date = cursor.fetchone()
        if end_date:
            from datetime import datetime
            current_date = datetime.now().date()
            end_date = datetime.strptime(end_date[0], "%Y-%m-%d").date()
            if current_date > end_date:
                # late_fee is in paise
                late_fee = (current_date - end_date).days * 100000 # Assuming a late fee of ruppees 1000 per day
                # call the payments endpoint to charge the late fee to the user
                awaiting_payment_confirmation(reservation_id)# wait for payment confirmation before proceeding
                process_payment(reservation_id, late_fee, "upi")


def awaiting_payment_confirmation(reservation_id: int): 
    # Logic to wait for payment confirmation
    # This is a placeholder function; in a real application, you would implement logic to check the payment status from the payment gateway.
    # For example, you might poll the payment gateway's API or listen for a webhook notification.
    # Here, we'll just simulate a successful payment confirmation after a delay.
    time.sleep(1)  # Simulate waiting for payment confirmation
    return True  # Simulate successful payment confirmation

# Endpoint to process a payment for a reservation

def process_payment(user_id: int, reservation_id: int, payment_method): # passed as query parameters in the URL
    # Logic to process payment
    awaiting_payment_confirmation(reservation_id)  # Start the payment confirmation thread 
    amount = pricing(user_id, reservation_id, room_number = None) # get the amount to be charged for the reservation
    with connect('data/hotel.db') as (conn, cursor):
        try:
            # Insert payment record into the database
            cursor.execute("INSERT INTO payments (reservation_id, amount, payment_method, status) VALUES (?, ?, ?, ?)", (reservation_id, amount, payment_method, "processed"))
            # update the reservation status to "paid" in the reservations table
            cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("confirmed", reservation_id))
            return {"status": "Success","message": "Payment processed successfully", "reservation_id": reservation_id, "amount": amount, "payment_method": payment_method}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to process payment: {str(e)}")

# retrieve payment details by payment_id
@router.get("/payments/")
def get_payment(token = Cookie(default=None, alias="session_token")):
    # Logic to retrieve payment details by payment_id
    with connect('data/hotel.db') as (conn, cursor):
        reservation_id = find_reservation_id_by_token(token)  # get the reservation_id from the logged-in user's token
        if reservation_id is None:
            raise HTTPException(status_code=404, detail="Reservation not found for the given token")
        
        cursor.execute("SELECT * FROM payments WHERE reservation_id = ?", (reservation_id,))
        payment_data = cursor.fetchone() # returns a tuple of the payment data if found, otherwise returns None
    if payment_data:
        return {"payment": payment_data} 
    else:
        raise HTTPException(status_code=404, detail="Payment not found")


