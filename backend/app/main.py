from fastapi import FastAPI

from app.routers.analyses_neo4j import router as analyses_router

app = FastAPI(title="SalesFlow-NoSQL API")
app.include_router(analyses_router)

@app.get("/health")
def health():
    return {"status": "ok"}
