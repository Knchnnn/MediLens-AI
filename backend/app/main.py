from dotenv import load_dotenv
load_dotenv()
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.auth.database import db, create_indexes
from app.auth.auth_routes import router as auth_router
from app.auth.user_routes import router as user_router
from app.auth.report_routes import router as report_router
from app.routes.ask_routes import router as ask_router

@asynccontextmanager
async def lifespan(app):
    create_indexes()
    yield

app = FastAPI(title="MediLens AI", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])
for r in (auth_router, user_router, report_router, ask_router): app.include_router(r)

@app.get("/api/health")
def health():
    newest = db.medical_sources.find_one(sort=[("fetched_at", -1)])
    return {"status": "healthy", "sources": db.medical_sources.count_documents({}),
            "knowledge_updated": newest["fetched_at"][:10] if newest else None}
