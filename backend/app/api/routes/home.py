from fastapi import APIRouter

router = APIRouter()

@router.get("/")
def home():
    return {
        "message": "Welcome to Nexora",
        "description": "Discover what comes next.",
        "version": "0.1.0"
    }