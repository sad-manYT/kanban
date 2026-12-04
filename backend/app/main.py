"""Точка входа бэкенда: создаёт приложение, подключает CORS и роутеры."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routers import audit, auth, boards, cards, columns, permissions

app = FastAPI(title="Канбан-доски: API")

# CORS: браузер разрешает фронтенду (ВМ 1) обращаться к API на другом адресе (ВМ 2)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth.router, boards.router, columns.router, cards.router, permissions.router, audit.router):
    app.include_router(r)


@app.get("/health", tags=["service"])
def health():
    return {"status": "ok"}
