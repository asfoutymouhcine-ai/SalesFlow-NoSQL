
from fastapi import APIRouter, status

from app.models.produit import (
    ProduitCreate,
    ProduitUpdate,
    ProduitResponse
)

from app.services import produit_service


# ============================================
# ROUTER PRODUITS
# ============================================

router = APIRouter(
    prefix="/produits",
    tags=["Produits"]
)


# ============================================
# CREATE - Ajouter un produit
# ============================================

@router.post(
    "",
    response_model=ProduitResponse,
    status_code=status.HTTP_201_CREATED
)
def ajouter_produit(produit: ProduitCreate):
    return produit_service.ajouter_produit(produit)


# ============================================
# READ - Afficher tous les produits
# ============================================

@router.get(
    "",
    response_model=list[ProduitResponse]
)
def afficher_produits():
    return produit_service.afficher_produits()


# ============================================
# READ - Rechercher un produit par ID
# ============================================

@router.get(
    "/{produit_id}",
    response_model=ProduitResponse
)
def rechercher_produit(produit_id: str):
    return produit_service.rechercher_produit(produit_id)


# ============================================
# UPDATE - Modifier un produit
# ============================================

@router.patch(
    "/{produit_id}",
    response_model=ProduitResponse
)
def modifier_produit(
    produit_id: str,
    produit: ProduitUpdate
):
    return produit_service.modifier_produit(
        produit_id,
        produit
    )


# ============================================
# DELETE - Supprimer un produit
# ============================================

@router.delete(
    "/{produit_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def supprimer_produit(produit_id: str):
    produit_service.supprimer_produit(produit_id)
    return None
