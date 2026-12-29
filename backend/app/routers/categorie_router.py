from fastapi import APIRouter, status

from app.models.categorie import (
    CategorieCreate,
    CategorieUpdate,
    CategorieResponse
)

from app.services import categorie_service


router = APIRouter(
    prefix="/categories",
    tags=["Categories"]
)


# CREATE - Ajouter une categorie
@router.post(
    "",
    response_model=CategorieResponse,
    status_code=status.HTTP_201_CREATED
)
def ajouter_categorie(categorie: CategorieCreate):
    return categorie_service.ajouter_categorie(categorie)


# READ - Afficher toutes les categories
@router.get("", response_model=list[CategorieResponse])
def afficher_categories():
    return categorie_service.afficher_categories()


# READ - Categories principales
@router.get(
    "/principales",
    response_model=list[CategorieResponse]
)
def afficher_categories_principales():
    return categorie_service.afficher_categories_principales()


# READ - Afficher les sous-categories
@router.get(
    "/{categorie_id}/sous-categories",
    response_model=list[CategorieResponse]
)
def afficher_sous_categories(categorie_id: str):
    return categorie_service.afficher_sous_categories(categorie_id)


# READ - Rechercher par ID
@router.get(
    "/{categorie_id}",
    response_model=CategorieResponse
)
def rechercher_categorie(categorie_id: str):
    return categorie_service.rechercher_categorie(categorie_id)


# UPDATE - Modifier une categorie
@router.patch(
    "/{categorie_id}",
    response_model=CategorieResponse
)
def modifier_categorie(
    categorie_id: str,
    categorie: CategorieUpdate
):
    return categorie_service.modifier_categorie(
        categorie_id,
        categorie
    )


# DELETE - Supprimer une categorie
@router.delete("/{categorie_id}")
def supprimer_categorie(categorie_id: str):
    return categorie_service.supprimer_categorie(categorie_id)