from app.config.mongodb import db
from app.models.categorie import CategorieCreate, CategorieUpdate
from fastapi import HTTPException
from uuid import uuid4


# ==================================================
# COLLECTIONS MONGODB
# ==================================================

collection = db["categories"]
produits_collection = db["produits"]


# ==================================================
# CONVERSION DU DOCUMENT MONGODB
# ==================================================

def format_categorie(categorie):

    return {
        "id": categorie["_id"],
        "nom": categorie["nom"],
        "parentId": categorie.get("parentId")
    }


# ==================================================
# VERIFICATION DU PARENT
# ==================================================

def verifier_parent(parent_id, categorie_id=None):

    if parent_id is None:
        return

    # Interdire une categorie parente d'elle-meme
    if parent_id == categorie_id:
        raise HTTPException(
            status_code=400,
            detail="Une categorie ne peut pas etre son propre parent"
        )

    # Rechercher le parent
    parent = collection.find_one({"_id": parent_id})

    if parent is None:
        raise HTTPException(
            status_code=404,
            detail="Categorie parente introuvable"
        )

    # Interdire un troisieme niveau
    if parent.get("parentId") is not None:
        raise HTTPException(
            status_code=400,
            detail="Troisieme niveau interdit"
        )

    # Interdire de transformer un parent ayant
    # des enfants en sous-categorie
    if categorie_id is not None:

        enfant = collection.find_one({
            "parentId": categorie_id
        })

        if enfant is not None:
            raise HTTPException(
                status_code=400,
                detail="Cette categorie possede des sous-categories"
            )


# ==================================================
# CREATE : AJOUTER UNE CATEGORIE
# ==================================================

def ajouter_categorie(categorie: CategorieCreate):

    # Verification du parent
    verifier_parent(categorie.parentId)

    # Creation du document
    nouvelle_categorie = {
        "_id": str(uuid4()),
        "nom": categorie.nom,
        "parentId": categorie.parentId
    }

    # Insertion dans MongoDB
    collection.insert_one(nouvelle_categorie)

    return format_categorie(nouvelle_categorie)


# ==================================================
# READ : AFFICHER TOUTES LES CATEGORIES
# ==================================================

def afficher_categories():

    categories = collection.find().sort("nom", 1)

    return [
        format_categorie(categorie)
        for categorie in categories
    ]


# ==================================================
# READ : RECHERCHER UNE CATEGORIE PAR ID
# ==================================================

def rechercher_categorie(categorie_id: str):

    categorie = collection.find_one({
        "_id": categorie_id
    })

    if categorie is None:
        raise HTTPException(
            status_code=404,
            detail="Categorie introuvable"
        )

    return format_categorie(categorie)


# ==================================================
# READ : AFFICHER LES CATEGORIES PRINCIPALES
# ==================================================

def afficher_categories_principales():

    categories = collection.find({
        "parentId": None
    }).sort("nom", 1)

    return [
        format_categorie(categorie)
        for categorie in categories
    ]


# ==================================================
# READ : AFFICHER LES SOUS-CATEGORIES
# ==================================================

def afficher_sous_categories(parent_id: str):

    # Verifier que le parent existe
    rechercher_categorie(parent_id)

    categories = collection.find({
        "parentId": parent_id
    }).sort("nom", 1)

    return [
        format_categorie(categorie)
        for categorie in categories
    ]


# ==================================================
# UPDATE : MODIFIER UNE CATEGORIE
# ==================================================

def modifier_categorie(
    categorie_id: str,
    categorie: CategorieUpdate
):

    # Verifier l'existence de la categorie
    rechercher_categorie(categorie_id)

    # Recuperer uniquement les champs envoyes
    modifications = categorie.model_dump(
        exclude_unset=True
    )

    # Verifier que des modifications existent
    if not modifications:
        raise HTTPException(
            status_code=400,
            detail="Aucune modification fournie"
        )

    # Interdire un nom nul
    if "nom" in modifications and modifications["nom"] is None:
        raise HTTPException(
            status_code=400,
            detail="Le nom est obligatoire"
        )

    # Verification du nouveau parent
    if "parentId" in modifications:

        verifier_parent(
            modifications["parentId"],
            categorie_id
        )

    # Mise a jour dans MongoDB
    resultat = collection.update_one(
        {"_id": categorie_id},
        {"$set": modifications}
    )

    if resultat.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Categorie introuvable"
        )

    return rechercher_categorie(categorie_id)


# ==================================================
# DELETE : SUPPRIMER UNE CATEGORIE
# ==================================================

def supprimer_categorie(categorie_id: str):

    # Verifier l'existence
    rechercher_categorie(categorie_id)

    # Verifier les sous-categories
    enfant = collection.find_one({
        "parentId": categorie_id
    })

    if enfant is not None:
        raise HTTPException(
            status_code=409,
            detail="Suppression impossible : sous-categories existantes"
        )

    # Verifier les produits lies
    produit = produits_collection.find_one({
        "categorieId": categorie_id
    })

    if produit is not None:
        raise HTTPException(
            status_code=409,
            detail="Suppression impossible : produits associes"
        )

    # Suppression dans MongoDB
    resultat = collection.delete_one({
        "_id": categorie_id
    })

    if resultat.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Categorie introuvable"
        )

    return {
        "message": "Categorie supprimee avec succes"
    }