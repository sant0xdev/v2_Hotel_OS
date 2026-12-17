import sqlite3
from routers import login
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

conn = sqlite3.connect('hotel.db')
conn = sqlite3.connect('hotel.db', check_same_thread=False)
cursor = conn.cursor()

router = APIRouter()

class User(BaseModel):
    username: str
    password: str
    role: str

class LoginRequest(BaseModel):
    username: str
    password: str

class ChangePasswordRequest(BaseModel):
    username: str
    old_password: str
    new_password: str

@router.get("/users")
def get_users():
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    return {"users": users}

@router.get("/users/{username}")
def get_user(username: str):
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    if user:
        return {"user": user}
    else:
        raise HTTPException(status_code=404, detail="User not found")
      

# creates a new user in the database
@router.post("/users")
def create_user(user: User):
    if login.user_exists(User.username):
        raise HTTPException(status_code=400, detail="User already exists")

    if login.add_user(user.username, user.password, user.role):
        return {"message": "User created successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to create user")

# logs in a user
@router.post("/login")
def login_route(loginRequest: LoginRequest):
    if login.login(loginRequest.username, loginRequest.password):
        return {"message": "Login successful"}
    else:
        return {"message": "Invalid username or password"}

# changes a user's password
@router.post("/change_password")
def change_password_route(password_reset: ChangePasswordRequest):
    if login.update_user(password_reset.username, password_reset.old_password, password_reset.new_password):
        return {"message": "Password changed successfully"}
    else:
        raise HTTPException(status_code=400, detail="Invalid username or password")
    
# deletes a user from the database
@router.delete("/delete_user")
def delete_user_route(LoginRequest: LoginRequest):
    if login.delete(LoginRequest.username, LoginRequest.password):
        return {"message": "User deleted successfully"}
    else:
        raise HTTPException(status_code=400, detail="Invalid username or password")


# gets all users from the database
@router.get("/users")
def get_users():
    cursor.execute("SELECT username FROM users")
    users = cursor.fetchall() # what does fetchall() return?
    #It returns a list of tuples, where each tuple represents a row in the result set. Each tuple contains the values of the columns for that row. In this case, since we are selecting only the username column, each tuple will contain a single value (the username).
    # users = [user[0] for user in users] # extract the usernames from the tuples
    return {"users": users}

@router.get("/users/count")
def get_user_count():
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    return {"user_count": count}



