
"""
Service de gestion des produits - SalesFlow NoSQL

Fonctionnalites :
- Creation d'un produit
- Consultation des produits
- Modification d'un produit
- Suppression d'un produit
- Validation de la categorie
- Protection des produits references par des ventes
- Synchronisation via collection sync
- Transactions MongoDB avec retry automatique
"""

from datetime import datetime, timezone
from uuid import uuid4

from bson.decimal128 import Decimal128
from fastapi import HTTPException
from pymongo import ReturnDocument

from app.config.mongodb import client, db

from app.models.produit import (
    ProduitCreate,
    ProduitUpdate,
    produit_vers_mongo,
    produit_depuis_mongo,
)


# ============================================
# COLLECTIONS MONGODB
# ============================================

produits_collection = db["produits"]
categories_collection = db["categories"]
ventes_collection = db["ventes"]
sync_collection = db["sync"]


# ============================================
# CONVERSION DOCUMENT MONGODB
# ============================================

def format_produit(document):
    """
    Convertir un document MongoDB
    vers un format compatible avec FastAPI.
    """
    return produit_depuis_mongo(document)


# ============================================
# VERIFICATION DE LA CATEGORIE
# ============================================

def verifier_categorie(categorie_id, session=None):
    """
    Verifier que la categorie existe.
    """

    categorie = categories_collection.find_one(
        {"_id": categorie_id},
        session=session
    )

    if categorie is None:
        raise HTTPException(
            status_code=422,
            detail="Categorie inexistante"
        )


# ============================================
# SYNCHRONISATION MONGODB -> NEO4J
# ============================================

def ajouter_sync(
    entite_id,
    operation,
    version,
    session
):
    """
    Enregistrer un evenement dans l'outbox.

    L'evenement est cree dans la meme
    transaction que l'operation produit.
    """

    evenement = {
        "_id": str(uuid4()),
        "typeEntite": "produit",
        "entiteId": entite_id,
        "operation": operation,
        "version": version,
        "etat": "en_attente",
        "dateModification": datetime.now(timezone.utc)
    }

    sync_collection.insert_one(
        evenement,
        session=session
    )


# ============================================
# CREATE - AJOUTER UN PRODUIT
# ============================================

def ajouter_produit(produit: ProduitCreate):
    """
    Creer un produit avec un evenement CREATE.

    Transaction MongoDB avec retry automatique.
    """

    document = produit_vers_mongo(produit)
    document["version"] = 1

    def transaction_ajout(session):

        verifier_categorie(
            document["categorieId"],
            session=session
        )

        produits_collection.insert_one(
            document.copy(),
            session=session
        )

        ajouter_sync(
            document["_id"],
            "CREATE",
            document["version"],
            session
        )

    with client.start_session() as session:
        session.with_transaction(transaction_ajout)

    return format_produit(document)


# ============================================
# READ - AFFICHER TOUS LES PRODUITS
# ============================================

def afficher_produits():
    """
    Retourner tous les produits
    tries par nom.
    """

    documents = produits_collection.find().sort(
        "nom",
        1
    )

    return [
        format_produit(document)
        for document in documents
    ]


# ============================================
# READ - RECHERCHER UN PRODUIT
# ============================================

def rechercher_produit(produit_id: str):
    """
    Rechercher un produit par son UUID.
    """

    document = produits_collection.find_one(
        {"_id": produit_id}
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Produit introuvable"
        )

    return format_produit(document)


# ============================================
# UPDATE - MODIFIER UN PRODUIT
# ============================================

def modifier_produit(
    produit_id: str,
    produit: ProduitUpdate
):
    """
    Modifier un produit avec transaction
    et evenement de synchronisation UPDATE.
    """

    modifications = produit.model_dump(
        exclude_unset=True
    )

    if not modifications or any(
        valeur is None
        for valeur in modifications.values()
    ):
        raise HTTPException(
            status_code=422,
            detail="Modifications invalides"
        )

    if "prix" in modifications:
        modifications["prix"] = Decimal128(
            str(modifications["prix"])
        )

    def transaction_modification(session):

        if "categorieId" in modifications:
            verifier_categorie(
                modifications["categorieId"],
                session=session
            )

        document = produits_collection.find_one_and_update(
            {"_id": produit_id},
            {
                "$set": modifications,
                "$inc": {"version": 1}
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Produit introuvable"
            )

        ajouter_sync(
            produit_id,
            "UPDATE",
            document["version"],
            session
        )

        return format_produit(document)

    with client.start_session() as session:
        return session.with_transaction(
            transaction_modification
        )


# ============================================
# DELETE - SUPPRIMER UN PRODUIT
# ============================================

def supprimer_produit(produit_id: str):
    """
    Supprimer un produit uniquement
    s'il n'est reference par aucune vente.

    RG02 : suppression interdite si une vente
    reference le produit, meme annulee.
    """

    def transaction_suppression(session):

        # Rechercher le produit
        document = produits_collection.find_one(
            {"_id": produit_id},
            session=session
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Produit introuvable"
            )

        # Verifier toutes les ventes
        vente_existante = ventes_collection.find_one(
            {"lignes.produitId": produit_id},
            session=session
        )

        if vente_existante is not None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Suppression interdite : "
                    "produit reference par une vente"
                )
            )

        # Supprimer le produit
        produits_collection.delete_one(
            {"_id": produit_id},
            session=session
        )

        # Enregistrer evenement DELETE
        ajouter_sync(
            produit_id,
            "DELETE",
            document["version"] + 1,
            session
        )

    with client.start_session() as session:
        session.with_transaction(
            transaction_suppression
        )

    return None
