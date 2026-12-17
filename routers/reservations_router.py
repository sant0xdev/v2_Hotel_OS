from routers import login
import os
import sqlite3
from routers import reservations_router
from routers import payments_router
from fastapi import FastAPI, APIRouter, HTTPException
from pydantic import BaseModel
import datetime
import threading

router = APIRouter() 


class Reservation(BaseModel):
    user_id: int
    #room_id: int # auto-assigned by the system based on availability
    max_guests: int
    start_date: str
    end_date: str


# Create a reservation
@router.post("/{customer_name}")
def create_reservation(Reservation: dict):
    # Logic to create a reservation
    reservation = sqlite3.connect('data/hotel.db')
    cursor = reservation.cursor()
    try:
        # logic to assign a room based on availability and max_guests
        cursor.execute("SELECT id FROM rooms WHERE max_guests <= ? AND id NOT IN (SELECT room_id FROM reservations WHERE (start_date <= ? AND end_date >= ?))", (Reservation['max_guests'], Reservation['start_date'], Reservation['end_date'] ))
        # chance to include users choice like room type, view, floor etc. in the above query to assign a room based on availability and user preference
        room_id = cursor.fetchone() # for now it select room_id randomly from the available rooms based on max_guests and availability. In future, we can add more logic to assign a room based on user preference like room type, view, floor etc.
        if not room_id:
            raise HTTPException(status_code=400, detail="No available rooms for the selected dates and number of guests")
        room_id = room_id[0]
        cursor.execute("INSERT INTO reservations (id, customer_name, room_id, check_in_date, check_out_in,status) VALUES (?, ? ,?, ?, ?, ?)", (reservation['user_id'], customer_name ,reservation['room_id'], reservation['start_date'], reservation['end_date'], "pending"))
        reservation.commit()
        # call the payments endpoint to charge the user for the reservation
        payment_response = reservations_router.process_payment(Reservation['user_id'], Reservation['room_id'], Reservation['start_date'], Reservation['end_date'])
        return {"message": "Reservation created successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create reservation: {str(e)}")
    finally:
        reservation.close()


# Read a reservation by ID
@router.get("/{reservation_id}")
def get_reservation(reservation_id: int ):
    # Logic to get a reservation by ID
    reservation = sqlite3.connect('data/hotel.db')
    cursor = reservation.cursor()
    cursor.execute("SELECT * FROM reservations WHERE id = ?", (reservation_id,))
    reservation_data = cursor.fetchone()
    reservation.close()
    if reservation_data:
        return {"reservation": reservation_data}
    else:
        raise HTTPException(status_code=404, detail="Reservation not found")


# Update a reservation by ID
@router.put("/{reservation_id}") # before the user checks in, they can update their reservation details like changing the room or changing the dates of their stay. After the user checks in, they cannot update their reservation details. Also it does't allow the user to update their reservation to a room that is already booked by another user for the same dates.
def update_reservation(reservation_id: int, Reservation: dict):
    # Logic to update a reservation by ID
    reservation = sqlite3.connect('data/hotel.db')
    cursor = reservation.cursor()
    # validate that the updating reservation does not conflict with existing reservations for the same room
    cursor.execute("SELECT * FROM reservations WHERE room_id = ? AND id != ? AND ((start_date <= ? AND end_date >= ?) OR (start_date <= ? AND end_date >= ?)", (Reservation['room_id'], reservation_id, Reservation['start_date'], Reservation['start_date'], Reservation['end_date'], Reservation['end_date']))
    conflicting_reservation = cursor.fetchone()
    if conflicting_reservation:
        raise HTTPException(status_code=400, detail="Reservation conflicts with an existing reservation for the same room")
    try:
        cursor.execute("UPDATE reservations SET user_id = ?, room_id = ?, start_date = ?, end_date = ? WHERE id = ?", (Reservation['user_id'], Reservation['room_id'], Reservation['start_date'], Reservation['end_date'], reservation_id))
        reservation.commit()
        if cursor.rowcount == 0: # row count is 0 if no rows were updated, meaning the reservation ID does not exist
            raise HTTPException(status_code=404, detail="Reservation not found")
        return {"message": "Reservation updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update reservation: {str(e)}")
    finally:
        reservation.close()


# Delete a reservation by ID
@router.delete("/{reservation_id}")
def delete_reservation(reservation_id: int):    
    # Logic to delete a reservation by ID
    reservation = sqlite3.connect('data/hotel.db')
    cursor = reservation.cursor()
    try:
        cursor.execute("DELETE FROM reservations WHERE id = ?", (reservation_id,))
        reservation.commit()
        if cursor.rowcount == 0: # row count is 0 if no rows were deleted, meaning the reservation ID does not exist
            raise HTTPException(status_code=404, detail="Reservation not found")
        # late fee calculation
        threading.Thread(target=payments_router.late_fee_calculation, args=(reservation_id,)).start() # call the late fee calculation function to calculate the late fee if the user checks out late. This function will check if the current date is greater than the end date of the reservation. If it is, it will calculate the late fee and call the payments endpoint to charge the late fee to the user.

        cursor.execute("SELECT check_out_date FROM reservations WHERE id = ?", (reservation_id,))
        end_date = cursor.fetchone()
        if end_date:
            from datetime import datetime
            end_date = datetime.strptime(end_date[0], "%Y-%m-%d")
            current_date = datetime.now()
            if current_date > end_date:
                late_fee = (current_date - end_date).days * 100000 # Assuming a late fee of $10 per day
                # call the payments endpoint to charge the late fee to the user
                payments_router.process_payment(reservation_id, late_fee, "upi")
                cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("cancelled", reservation_id))
                reservation.commit()
        return {"message": "Reservation deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete reservation: {str(e)}")
    finally:
        reservation.close()

