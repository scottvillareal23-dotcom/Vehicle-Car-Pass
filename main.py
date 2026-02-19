from fastapi import FastAPI, Request, Form, Depends, HTTPException, status, Response, Cookie
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import OAuth2PasswordBearer
from datetime import timedelta
from database import (
    retrieve_vehicle,
    add_access_log,
    retrieve_logs,
    retrieve_all_vehicles,
    get_user,
    create_user,
    retrieve_all_users,
    update_vehicle_location_status
)
from auth import (
    Token, User, verify_password, create_access_token, get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES, verify_password, get_password_hash
)
from datetime import datetime
import uvicorn

app = FastAPI()

@app.exception_handler(status.HTTP_401_UNAUTHORIZED)
async def unauthorized_exception_handler(request: Request, exc: HTTPException):
    return RedirectResponse(url="/login")

@app.exception_handler(status.HTTP_403_FORBIDDEN)
async def forbidden_exception_handler(request: Request, exc: HTTPException):
    return HTMLResponse("<h1>403 Forbidden: You do not have permission to access this page.</h1><a href='/guard'>Go Back to Guard Station</a>", status_code=403)



app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Auth Routes
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login", response_class=HTMLResponse)
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    user = await get_user(username)
    if not user or not verify_password(password, user['hashed_password']):
        return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user['username'], "role": user['role']}, expires_delta=access_token_expires
    )
    
    response = RedirectResponse(url="/guard" if user['role'] == 'guard' else "/admin", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True)
    return response

@app.get("/logout")
async def logout(request: Request):
    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie("access_token")
    return response

# Dependency to get current user from cookie
async def get_current_user_from_cookie(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    
    try:
        scheme, _, param = token.partition(" ")
        return await get_current_user(token=param)
    except Exception:
         raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

# Debug Route (Protected)
@app.get("/debug_scanner", response_class=HTMLResponse)
async def debug_scanner(request: Request, user=Depends(get_current_user_from_cookie)):
    return templates.TemplateResponse("debug_scanner.html", {"request": request})

# Guard Dashboard Routes
@app.get("/guard", response_class=HTMLResponse)
async def read_guard(request: Request, user=Depends(get_current_user_from_cookie)):
    # Fetch full user details to get full_name
    db_user = await get_user(user.username)
    return templates.TemplateResponse("guard.html", {"request": request, "user": db_user})

@app.post("/guard", response_class=HTMLResponse)
async def scan_vehicle(
    request: Request,
    plate_number: str = Form(...),
    mode: str = Form(...),
    user=Depends(get_current_user_from_cookie)
):
    vehicle = await retrieve_vehicle(plate_number)
    
    timestamp = datetime.now()
    # Normalize mode to ensure it's ENTRY or EXIT, default to ENTRY if manipulated
    action_mode = mode if mode in ["ENTRY", "EXIT"] else "ENTRY"

    log_data = {
        "timestamp": timestamp,
        "plate": plate_number,
        "guard_username": user.username
    }

    if vehicle and vehicle['status'] == 'Active':
        log_data["action"] = action_mode
        log_data["status"] = "AUTHORIZED"
        # Set Location field based on action
        log_data["location"] = "INSIDE" if action_mode == "ENTRY" else "OUTSIDE"
        await add_access_log(log_data)
        
        # Update Presence (keeping this in backend for future use, even if not shown)
        new_location = "INSIDE" if action_mode == "ENTRY" else "OUTSIDE"
        await update_vehicle_location_status(plate_number, new_location)

        return templates.TemplateResponse("guard.html", {
            "request": request,
            "vehicle": vehicle,
            "access_granted": True,
            "message": "ACCESS GRANTED",
            "user": user,
            "mode": action_mode
        })
    else:
        log_data["action"] = action_mode + " ATTEMPT"
        log_data["status"] = "DENIED"
        await add_access_log(log_data)
        return templates.TemplateResponse("guard.html", {
            "request": request,
            "plate_number": plate_number,
            "access_granted": False,
            "message": "ACCESS DENIED",
            "user": user,
            "mode": action_mode
        })

# Admin Dashboard Routes
@app.get("/admin", response_class=HTMLResponse)
async def read_admin(request: Request, user=Depends(get_current_user_from_cookie)):
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admins only")
    
    logs = await retrieve_logs(20)
    vehicles = await retrieve_all_vehicles()
    users = await retrieve_all_users()

    return templates.TemplateResponse("admin.html", {
        "request": request,
        "logs": logs,
        "vehicles": vehicles,
        "users": users,
        "user": user
    })

@app.post("/admin/create_user", response_class=RedirectResponse)
async def create_user_endpoint(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    full_name: str = Form(...),
    contact_number: str = Form(...),
    user=Depends(get_current_user_from_cookie)
):
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admins only")
    
    existing_user = await get_user(username)
    if existing_user:
        return RedirectResponse(url="/admin?error=UserExists", status_code=303)
    
    hashed_password = get_password_hash(password)
    user_data = {
        "username": username,
        "hashed_password": hashed_password,
        "role": "guard",
        "full_name": full_name,
        "contact_number": contact_number
    }
    await create_user(user_data)
    return RedirectResponse(url="/admin?success=UserCreated", status_code=303)

@app.get("/admin/api/logs")
async def get_logs_api(user=Depends(get_current_user_from_cookie)):
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admins only")
    
    logs = await retrieve_logs(20)
    return logs

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
