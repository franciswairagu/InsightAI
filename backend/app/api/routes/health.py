from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "InsightAI",
        "message": "InsighAI backend is running successfully"
    }
