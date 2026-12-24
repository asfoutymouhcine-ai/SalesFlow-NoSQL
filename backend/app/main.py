from fastapi import FastAPI

app = FastAPI(title="SalesFlow-NoSQL API")

@app.get("/health")
def health():
    return {"status": "ok"}
