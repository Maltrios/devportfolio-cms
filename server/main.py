from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from routers.admin.auth import router as admin_auth_router
from routers.admin.profile import router as admin_profile_router

from database import engine

app = FastAPI(
    title="Portfolio API",
    description="Backend mojego portfolio",
    version="1.0.0"
)

app.include_router(admin_auth_router)
app.include_router(admin_profile_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "message": "Portfolio API działa!"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "ok"
    }

@app.get("/api/db-health")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "database": "connected",
            "status": "ok"
        }

    except SQLAlchemyError:
        return {
            "database": "disconnected",
            "status": "error"
        }