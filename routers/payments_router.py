import sqlite3
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import time # for simulating payment confirmation delay in awaiting_payment_confirmation function
import threading # for simulating payment confirmation delay in awaiting_payment_confirmation function
from datetime import date

router = APIRouter()

class Payment(BaseModel):
    reservation_id: int
    amount: float # is in paise, so divide by 100 to get the amount in rupees
    payment_method: str

def pricing(reservation_id: int):
    # Logic to calculate the price for a reservation
    conn = sqlite3.connect('data/hotel.db')
    cursor = conn.cursor()
    cursor.execute("SELECT room_id, check_in_date, check_out_date FROM reservations WHERE id = ?", (reservation_id,))
    reservation_data = cursor.fetchone()
    if reservation_data:
        room_id, check_in_date, check_out_date = reservation_data
        cursor.execute("SELECT base_price FROM room_types WHERE id = ?", (room_id,)) # here id is room_id
        amount = cursor.fetchone() # base_price is in paise, so amount is also in paise
        if amount:
            price_per_night = amount[0]
            from datetime import datetime
            check_in_date = datetime.strptime(check_in_date, "%Y-%m-%d")
            check_out_date = datetime.strptime(check_out_date, "%Y-%m-%d")
            num_nights = (check_out_date - check_in_date).days
            total_price = num_nights * price_per_night # total_price is in paise, so divide by 100 to get the amount in rupees
            return total_price
    conn.close()
    return None

# late fees for cancelling the reservation after the check-in date has passed or for checking out late is calculated in the late_fee_calculation function
def late_fee_calculation(reservation_id: int):
    # Logic to calculate late fee for a reservation
    conn = sqlite3.connect('data/hotel.db')
    cursor = conn.cursor()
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
            threading.Thread(target=awaiting_payment_confirmation, args=(reservation_id,)).start() # wait for payment confirmation before proceeding
            process_payment(reservation_id, late_fee, "upi")
            conn.commit()
    conn.close()

def awaiting_payment_confirmation(reservation_id: int): 
    # Logic to wait for payment confirmation
    # This is a placeholder function; in a real application, you would implement logic to check the payment status from the payment gateway.
    # For example, you might poll the payment gateway's API or listen for a webhook notification.
    # Here, we'll just simulate a successful payment confirmation after a delay.
    time.sleep(5)  # Simulate waiting for payment confirmation
    return True  # Simulate successful payment confirmation

# Endpoint to process a payment for a reservation
@router.post("/process_payment/")
def process_payment(reservation_id: int, payment_method): # passed as query parameters in the URL
    # Logic to process payment
    awaiting_payment_confirmation(reservation_id)  # Start the payment confirmation thread 
    conn = sqlite3.connect('data/hotel.db')
    cursor = conn.cursor()
    amount = pricing(reservation_id)
    try:
        # Insert payment record into the database
        cursor.execute("INSERT INTO payments (reservation_id, amount, payment_method, status) VALUES (?, ?, ?)", (reservation_id, amount, payment_method, "processed"))
        # update the reservation status to "paid" in the reservations table
        cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("confirmed", reservation_id))
        conn.commit()
        return {"message": "Payment processed successfully", "reservation_id": reservation_id, "amount": amount, "payment_method": payment_method}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to process payment: {str(e)}")
    finally:
        conn.close()

# retrieve payment details by payment_id
@router.get("/payments/{payment_id}")
def get_payment(payment_id: int):
    # Logic to retrieve payment details by payment_id
    conn = sqlite3.connect('data/hotel.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM payments WHERE id = ?", (payment_id,))
    payment_data = cursor.fetchone() # returns a tuple of the payment data if found, otherwise returns None
    conn.close()
    if payment_data:
        return {"payment": payment_data} 
    else:
        raise HTTPException(status_code=404, detail="Payment not found")

# get payment details by reservation_id
@router.get("/payments/reservation/{reservation_id}")
def get_payment_by_reservation(reservation_id: int):
    # Logic to retrieve payment details by reservation_id
    conn = sqlite3.connect('data/hotel.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM payments WHERE reservation_id = ?", (reservation_id,))
    payment_data = cursor.fetchone() # returns a tuple of the payment data if found, otherwise returns None
    conn.close()
    if payment_data:
        return {"payment": payment_data} 
    else:
        raise HTTPException(status_code=404, detail="Payment not found for the given reservation ID")

