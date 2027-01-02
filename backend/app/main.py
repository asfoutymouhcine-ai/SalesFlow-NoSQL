
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pymongo.errors import PyMongoError
from app.routers.vente_router import router as vente_router
from app.routers import client_router

from app.config.mongodb import (
    db,
    test_connection,
    initialiser_collections
)

from app.routers import categorie_router, produit_router


# ============================================
# INITIALISATION AU DEMARRAGE
# ============================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialiser les collections MongoDB
    avant que FastAPI accepte les requetes.
    """

    print("[FastAPI] Initialisation MongoDB...")

    # Creer les collections manquantes
    initialiser_collections()

    print("[FastAPI] Initialisation terminee")

    # L'application fonctionne normalement
    yield

    print("[FastAPI] Arret de l'application")


# ============================================
# CREATION DE L'APPLICATION
# ============================================

app = FastAPI(
    title="SalesFlow-NoSQL API",
    description="API de gestion des ventes",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================
# ENREGISTREMENT DES ROUTERS
# ============================================

app.include_router(categorie_router.router)
app.include_router(produit_router.router)
app.include_router(vente_router)
app.include_router(client_router.router)


# ============================================
# VERIFICATION DU SERVEUR
# ============================================

@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


# ============================================
# VERIFICATION DE MONGODB
# ============================================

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
