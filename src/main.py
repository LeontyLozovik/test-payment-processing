from fastapi import FastAPI, Security
from src.api.router import api_router
from src.common.auth import verify_api_key

app = FastAPI(dependencies=[Security(verify_api_key)])
app.include_router(api_router)
