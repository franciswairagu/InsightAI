from fastapi import APIRouter

router = APIRouter()

@router.get("/")
def home():
    return {
        "message": "Welcome to InsightAI",
        "description": "Ask your business data anything",
        "version": "0.1.0"
    }