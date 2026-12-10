from fastapi import APIRouter

router = APIRouter()

@router.get("/about")
def about():
    return {
        "project": "InsightAI",
        "purpose": "Natural Language Business Intelligence",
        "status": "Under Development",
        "developer": "Francis Wairagu"
    }
