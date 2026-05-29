from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine
from app.routers import customers, locations

app = FastAPI(title="Fleet Management API")

app.include_router(customers.router)
app.include_router(locations.router)


@app.get("/health")
def health_check():
    """Confirms the API is running and can talk to MySQL."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "degraded", "database": f"error: {str(e)}"}