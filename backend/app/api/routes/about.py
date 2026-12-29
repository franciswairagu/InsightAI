from fastapi import APIRouter

router = APIRouter()

@router.get("/about")
def about():
    return {
        "project": "Nexora",
        "purpose": "AI-Powered Data Intelligence",
        "status": "Under Development",
        "developer": "Francis Wairagu"
    }
