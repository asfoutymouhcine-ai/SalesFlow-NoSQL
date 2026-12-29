from fastapi import FastAPI, HTTPException
from pymongo.errors import PyMongoError

from app.config.mongodb import db, test_connection
from app.routers import categorie_router


# Creation de l'application FastAPI
app = FastAPI(
    title="SalesFlow-NoSQL API",
    description="API de gestion des ventes",
    version="1.0.0"
)


# Enregistrement des routes
app.include_router(categorie_router.router)


# Verification du serveur
@app.get("/health", tags=["Health"])
def health():

    return {"status": "ok"}


# Verification de MongoDB
@app.get("/health/mongodb", tags=["Health"])
def health_mongodb():

    try:

        test_connection()

        return {
            "status": "success",
            "message": "Connexion MongoDB reussie",
            "database": db.name,
            "collections": db.list_collection_names()
        }

    except PyMongoError:

        raise HTTPException(
            status_code=503,
            detail="MongoDB indisponible"
        )