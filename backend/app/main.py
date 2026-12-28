from fastapi import FastAPI
from contextlib import asynccontextmanager
from backend.app.api.documents import router as documents_router
from backend.app.database import initialize_database

@asynccontextmanager
async def lifespan (app : FastAPI) :
    initialize_database()
    yield

app = FastAPI(
    title = 'Financial Research',
    description = 'AI-powered financial document intelligence platform',
    version = '1.0.0',
    lifespan = lifespan
)

app.include_router(documents_router)

@app.get("/")
def root():
    return {
        "message" : "Financial Research API is running."
    }

@app.get("/health")
def health_check():
    return {
        "status" : "healthy",
        "service" : "backend"
    }

# print("MAIN.PY LOADED SUCCESSFULLY")
# print("REGISTERED ROUTES :")

# for route in app.routes :
#     print(route.path)