
from app.auth.report_routes import router as report_router
from app.auth.user_routes import router as user_router
from app.auth.auth_routes import router as auth_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="MediLens AI",
    description="AI-Powered Medical Report Understanding and Health Information Assistant",
    version="1.0.0"
)

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(report_router)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Upload routes
from app.routes.upload_routes import router as upload_router
app.include_router(upload_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to MediLens AI!",
        "status": "Backend is running"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": "MediLens AI"
    }
