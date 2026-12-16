import sqlite3

import login
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
conn = sqlite3.connect('hotel.db')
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

@router.get("/users",tags=["users"])
def get_users():
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    return {"users": users}

@router.get("/users/{username}",tags=["users"])
def get_user(username: str):
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    if user:
        return {"user": user}
    else:
        raise HTTPException(status_code=404, detail="User not found")
      

# creates a new user in the database
@router.post("/users",tags=["users"])
def create_user(User: User):
    if login.user_exists(User.username):
        raise HTTPException(status_code=400, detail="User already exists")

    if login.add_user(User.username, User.password, User.role):
        return {"message": "User created successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to create user")

# logs in a user
@router.get("/login",tags=["users"])
def login_route(LoginRequest: LoginRequest):
    if login.login(LoginRequest.username, LoginRequest.password):
        return {"message": "Login successful"}
    else:
        return {"message": "Invalid username or password"}

# changes a user's password
@router.post("/change_password",tags=["users"])
def change_password_route(password_reset: ChangePasswordRequest):
    if login.update_user(password_reset.username, password_reset.old_password, password_reset.new_password):
        return {"message": "Password changed successfully"}
    else:
        raise HTTPException(status_code=400, detail="Invalid username or password")
    
# deletes a user from the database
@router.delete("/delete_user",tags=["users"])
def delete_user_route(LoginRequest: LoginRequest):
    if login.delete(LoginRequest.username, LoginRequest.password):
        return {"message": "User deleted successfully"}
    else:
        raise HTTPException(status_code=400, detail="Invalid username or password")


# gets all users with a specific role
@router.get("/users/role/{role}",tags=["users"])
def get_users_by_role(role: str):
    cursor.execute("SELECT * FROM users WHERE role = ?", (role,)) # why (role,) instead of (role)?
    # In Python, when you want to create a tuple with a single element, you need to include a trailing comma after the element. This is because parentheses are also used for grouping expressions, and without the comma, Python would interpret (role) as just the value of role, not a tuple. By adding the comma, you create a tuple with one element, which is what the execute method expects for parameter substitution in the SQL query.
    users = cursor.fetchall()
    return {"users": users}

@router.get("/users/count",tags=["users"])
def get_user_count():
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    return {"user_count": count}

# gets all users from the database
@router.get("/users",tags=["users"])
def get_users():
    cursor.execute("SELECT username FROM users")
    users = cursor.fetchall() # what does fetchall() return?
    #It returns a list of tuples, where each tuple represents a row in the result set. Each tuple contains the values of the columns for that row. In this case, since we are selecting only the username column, each tuple will contain a single value (the username).
    # users = [user[0] for user in users] # extract the usernames from the tuples
    return {"users": users}

# gets a specific user by username
@router.get("/users/{username}",tags=["users"])
def get_user(username: str):
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    if user:
        return {"user": user}
    else:
        raise HTTPException(status_code=404, detail="User not found")
      

