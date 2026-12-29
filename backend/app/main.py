from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import clients, statistiques

app = FastAPI(title="SalesFlow-NoSQL API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(clients.router)
app.include_router(statistiques.router)


@app.get("/health")
def health():
    return {"status": "ok"}
