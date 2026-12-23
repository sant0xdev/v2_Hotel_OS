from fastapi import FastAPI,APIRouter, HTTPException
from pydantic import BaseModel

from routers import login_router
from routers import reservations_router
from routers import payments_router
from routers import stays_router


app = FastAPI(title="Hotel Management System",
               description="API for managing hotel reservations and user authentication",
                 version="1.0.0")

app.include_router(login_router.router, prefix="/auth", tags=["Login & User Management"])
app.include_router(reservations_router.router, prefix="/reservations", tags=["Reservations"])
app.include_router(payments_router.router, prefix="/payments", tags=["Payments"])
app.include_router(stays_router.router, prefix="/stays", tags=["Stays"])


