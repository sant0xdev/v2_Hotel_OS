import sqlite3

import login
from routers import login_router

from fastapi import FastAPI,APIRouter, HTTPException
from pydantic import BaseModel

from routers import login_router
conn = sqlite3.connect('data/hotel.db')
conn = sqlite3.connect("data/hotel.db", check_same_thread=False)

cursor = conn.cursor()


# router = APIRouter()
# router.include_router()

app = FastAPI()
app.include_router(login_router.router, prefix="/login", tags=["login"])


