import os
from fastapi import FastAPI
from sqlalchemy import create_engine, text

app = FastAPI(title="Fleet Management API")

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)


@app.get("/health")
def health_check():
    """Confirms the API is running and can talk to MySQL."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "degraded", "database": f"error: {str(e)}"}