import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from fastapi.responses import JSONResponse

from routers.admin.auth import router as admin_auth_router
from routers.admin.profile import router as admin_profile_router
from routers.admin.projects import router as admin_projects_router
from routers.admin.certificates import router as admin_certificates_router
from routers.admin.experiences import router as admin_experiences_router
from routers.admin.overview import router as admin_overview_router
from routers.admin.social_links import router as admin_social_links_router
from routers.admin.profile_files import router as admin_profile_files_router
from routers.public.public import router as public_router

from fastapi.staticfiles import StaticFiles
from routers.admin.project_thumbnails import router as admin_project_thumbnails_router
from services.uploads import UPLOAD_DIR

from database import engine

app = FastAPI(
    title="Portfolio API",
    description="Backend mojego portfolio",
    version="1.0.0"
)

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

app.include_router(admin_auth_router)
app.include_router(admin_profile_router)
app.include_router(admin_projects_router)
app.include_router(admin_project_thumbnails_router)
app.include_router(admin_certificates_router)
app.include_router(admin_experiences_router)
app.include_router(admin_overview_router)
app.include_router(admin_social_links_router)
app.include_router(admin_profile_files_router)
app.include_router(public_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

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
        return JSONResponse(status_code=503, content={
                "database": "disconnected",
                "status": "error"
            })