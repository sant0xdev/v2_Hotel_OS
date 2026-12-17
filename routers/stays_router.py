import time,datetime

import sqlite3
from fastapi import FastAPI, APIRouter, HTTPException
from pydantic import BaseModel

class Stays(BaseModel):
    reservation_id: int
    actual_check_in: datetime.datetime
    actual_check_out: datetime.datetime

router = APIRouter()

# Record a stay
@router.post("/record") 
def record_stay(stay: Stays): # inputs are given as query parameters in the URL
    try:
        conn = sqlite3.connect('data/hotel.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO stays (reservation_id, actual_check_in, actual_check_out) VALUES (?, ?, ?)", (stay.reservation_id, stay.actual_check_in, stay.actual_check_out))
        # update the reservation status to "completed" in the reservations table    
        cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("checked_in", stay.reservation_id))
        conn.commit()
        return {"message": "Stay recorded successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record stay: {str(e)}")
    finally:
        conn.close()

# Read a stay by reservation ID
@router.get("/{reservation_id}")
def get_stay(reservation_id: int):
    try:
        conn = sqlite3.connect('data/hotel.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM stays WHERE reservation_id = ?", (reservation_id,))
        stay = cursor.fetchone()
        if stay:
            return {"reservation_id": stay[0], "actual_check_in": stay[1], "actual_check_out": stay[2]}
        else:
            raise HTTPException(status_code=404, detail="Stay not found")
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to retrieve stay: {str(e)}")
    finally:
        conn.close()

# stay gets updated when the user checks out
@router.put("/checkout/{reservation_id}")
def update_stay_checkout(reservation_id: int, actual_check_out: datetime.datetime):
    try:
        conn = sqlite3.connect('data/hotel.db')
        cursor = conn.cursor()
        cursor.execute("UPDATE stays SET actual_check_out = ? WHERE reservation_id = ?", (actual_check_out, reservation_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Stay not found")
        # update the reservation status to "completed" in the reservations table
        cursor.execute("UPDATE reservations SET status = ? WHERE id = ?", ("completed", reservation_id))
        conn.commit()
        return {"message": "Stay checkout updated successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update stay checkout: {str(e)}")
    finally:
        conn.close()
