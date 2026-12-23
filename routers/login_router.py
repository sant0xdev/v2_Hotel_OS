from db_connection import connect
from routers import login as login_service
from fastapi import APIRouter, HTTPException, Response, Request, Cookie
from pydantic import BaseModel, Field
import token_service

router = APIRouter()

class User(BaseModel):
    username: str
    password: str
    # role: str = Field(default="receptionist", description="Role of the user, default is 'receptionist'")

class LoginRequest(BaseModel):
    username: str|None = Field(default=None)
    password: str|None = Field(default=None)

class ChangePasswordRequest(BaseModel):
  username: str | None = Field(default=None)
  old_password: str | None = Field(default=None)
  new_password: str

@router.get("/users/{username}")
def get_user(username: str):
    with connect('data/hotel.db') as (users, cursor):
        cursor.execute("SELECT username FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        if user:
            return {"user": user}
        else:
            raise HTTPException(status_code=404, detail="User not found")
       
# creates a new user in the database
@router.post("/users")
def create_user(user: User):
    if login_service.user_exists(user.username):
        raise HTTPException(status_code=400, detail="User already exists. Please choose a different username.")
    if login_service.add_user(user.username, user.password, "receptionist"):
        return {"message": "User created successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to create user")

@router.get("/profile")
def profile(request: Request):
    token = request.cookies.get("session_token")
    return {"token_received": token, "is_logged_in": login_service.verify_login(token)}

# logs in a user
@router.post("/login")
def login(loginrequest: LoginRequest, request: Request, response: Response):
  token = request.cookies.get("session_token")
  print(f"Token received: {token}")

  if token and login_service.verify_login(token):
    return {"message": "Login successful"}
  elif loginrequest.username and loginrequest.password and login_service.password_checker(
      loginrequest.username, loginrequest.password
  ):
    user_id = login_service.find_user_id_by_username(loginrequest.username)
    token = token_service.generate_secure_token_with_expiry(
        user_id
    )
    print(f"Generated token: {token}")
    login_service.save_session(
        response, token
    )  # <-- Changed from `request` to `response`
    return {"message": "Login successful", "token": token}
  else:
    raise HTTPException(status_code=401, detail="Invalid username or password")


    
# changes a user's password
@router.post("/change_password")
def change_password(password_reset: ChangePasswordRequest,token: str | None = Cookie(default=None, alias="session_token") ):
    if login_service.update_user(password_reset.username, password_reset.old_password, password_reset.new_password):
        return {"message": "Password changed successfully"}
    else:
        raise HTTPException(status_code=400, detail="Invalid username or password")
    
# deletes a user from the database
@router.get("/logout")
def logout(token: str | None = Cookie(default=None, alias="session_token")):
    if token and token_service.verify_token(token):
        return {"message": "Logout successful"}
    else:
        raise HTTPException(status_code=400, detail="Invalid token or user not logged in")

@router.get("/delete_user/")
def delete_user(username: str, token: str | None = Cookie(default=None, alias="session_token")):
    if not token or not login_service.verify_login(token):
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid or missing token")

    if login_service.delete_user(username):
        return {"message": "User deleted successfully"}
    else:
        raise HTTPException(status_code=400, detail="Failed to delete user")
    