import sqlite3
from routers import login
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

router = APIRouter()

class User(BaseModel):
    username: str
    password: str
    role: str 

class LoginRequest(BaseModel):
    username: str|None = None
    password: str|None = None
    token: str

class ChangePasswordRequest(BaseModel):
    username: str|None = None
    old_password: str|None = None
    new_password: str


@router.get("/users/{username}")
def get_user(username: str):
    users = sqlite3.connect('data/hotel.db')
    cursor = users.cursor()
    try:
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        if user:
            return {"user": user}
        else:
            raise HTTPException(status_code=404, detail="User not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {e}")
    finally:
        users.close()
      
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
def login(loginrequest: LoginRequest):
    if loginrequest.token and login.verify_login(loginrequest.token):
        return {"message": "Login successful"}
    elif login.password_checker(loginrequest.username, loginrequest.password):
        token = login.generate_secure_token_with_expiry(loginrequest.username)
        response = Response()
        login.save_session(response, token) # saves the token in the user's browser as a cookie
        return {"message": "Login successful", "token": token} # showing the token to the user so that they can use it for subsequent requests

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
        login.delete_session(LoginRequest.token) # deletes the token from the user's browser as a cookie
        return {"message": "User deleted successfully"}
    else:
        raise HTTPException(status_code=400, detail="Invalid username or password")




