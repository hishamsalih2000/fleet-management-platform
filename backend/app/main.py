from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine
from app.routers import (
    customers, 
    locations, 
    device_types, 
    devices,
    device_interfaces,
    device_modules,
    services,
    auth,
    users
)

app = FastAPI(title="Fleet Management API")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(customers.router)
app.include_router(locations.router)
app.include_router(device_types.router)
app.include_router(devices.router)
app.include_router(device_interfaces.router)
app.include_router(device_modules.router)
app.include_router(services.router)

@app.get("/health")
def health_check():
    """Confirms the API is running and can talk to MySQL."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "degraded", "database": f"error: {str(e)}"}