from fastapi import APIRouter

from apis.routes.check_weather import router as check_weather_router
from apis.routes.book_court import router as book_court_router

router = APIRouter()

router.include_router(check_weather_router, prefix="/agent", tags=["agent"])
router.include_router(book_court_router, prefix="/agent", tags=["agent"])
