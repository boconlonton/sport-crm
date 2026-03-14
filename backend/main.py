from fastapi import FastAPI

from apis.router import router

app = FastAPI(title="Court Booking Agent")

app.include_router(router, prefix="/api")
