from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from app.core.config import settings
from app.db.database import engine, Base

# Import all models so Base.metadata knows about them
from app.models import models  # noqa: F401

from app.api import auth, dashboard, contacts, invoices, emails, billing, agent
from app.api import settings as settings_api

# Create database tables
Base.metadata.create_all(bind=engine)

# Create required directories
os.makedirs("./invoices", exist_ok=True)
os.makedirs("./chroma_db", exist_ok=True)

app = FastAPI(
    title="AI Business Automation Agent",
    description="Autonomous AI agent for small business operations",
    version="1.0.0"
)

# CORS
origins = [
    settings.app_url,
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(contacts.router, prefix="/api")
app.include_router(invoices.router, prefix="/api")
app.include_router(emails.router, prefix="/api")
app.include_router(settings_api.router, prefix="/api")
app.include_router(billing.router, prefix="/api")
app.include_router(agent.router, prefix="/api")


# Health check
@app.get("/health")
def health_check():
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/")
def root():
    return {
        "name": "AI Business Automation Agent API",
        "version": "1.0.0",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
