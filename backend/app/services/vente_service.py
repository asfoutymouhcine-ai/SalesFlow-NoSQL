
"""
SalesFlow-NoSQL - Service Ventes

RG05-RG12 : gestion du cycle de vie.
RG15 : outbox transactionnelle.
"""

from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4

from bson.decimal128 import Decimal128
from fastapi import HTTPException
from pymongo import ReturnDocument

from app.config.mongodb import client, db
from app.models.vente import VenteCreate, VenteUpdate


ventes = db["ventes"]
produits = db["produits"]
clients = db["clients"]
sync = db["sync"]

CENTIME = Decimal("0.01")


def maintenant():
    return datetime.now(timezone.utc)


def argent(valeur):
    """Arrondir un montant en DH."""
    return Decimal(str(valeur)).quantize(
        CENTIME,
        rounding=ROUND_HALF_UP
    )


def erreur(code, message):
    raise HTTPException(
        status_code=code,
        detail=message
    )


def formater_vente(document):
    """Convertir les Decimal128 pour FastAPI."""
    if document is None:
        return None

    resultat = document.copy()

    resultat["montant"] = str(
        resultat["montant"].to_decimal()
    )

    resultat["montantRembourse"] = str(
        resultat["montantRembourse"].to_decimal()
    )

    resultat["lignes"] = [
        {
            **ligne,
            "prixUnitaire": str(
                ligne["prixUnitaire"].to_decimal()
            )
        }
        for ligne in resultat["lignes"]
    ]

    return resultat


def obtenir_vente(vente_id, session=None):
    document = ventes.find_one(
        {"_id": vente_id},
        session=session
    )

    if document is None:
        erreur(404, "Vente introuvable")

    return document


def verifier_client(client_id, session):
    """
    RG05 : le client doit exister.
    Pas de contournement si le module
    Clients n'est pas encore disponible.
    """
    if clients.find_one(
        {"_id": client_id},
        session=session
    ) is None:
        erreur(422, "Client inexistant")


def preparer_lignes(lignes, session):
    """
    RG05 : produits existants.
    RG06 : conserver les prix appliques.
    """
    resultat = []
    total = Decimal("0.00")

    for ligne in lignes:
        if produits.find_one(
            {"_id": ligne.produitId},
            session=session
        ) is None:
            erreur(
                422,
                f"Produit inexistant : {ligne.produitId}"
            )

        prix = argent(ligne.prixUnitaire)

        if prix < 0:
            erreur(422, "Prix negatif interdit")

        total += prix * ligne.quantite

        resultat.append({
            "produitId": ligne.produitId,
            "quantite": ligne.quantite,
            "prixUnitaire": Decimal128(str(prix))
        })

    return resultat, Decimal128(str(argent(total)))


def ajouter_evenement(
    vente_id,
    operation,
    version,
    session
):
    """RG15 : evenement dans la transaction."""
    sync.insert_one(
        {
            "_id": str(uuid4()),
            "typeEntite": "vente",
            "entiteId": vente_id,
            "operation": operation,
            "version": version,
            "etat": "en_attente",
            "dateModification": maintenant()
        },
        session=session
    )


def quantites_cumulees(lignes):
    """RG08 : cumuler les lignes par produit."""
    quantites = defaultdict(int)

    for ligne in lignes:
        quantites[ligne["produitId"]] += ligne["quantite"]

    return dict(quantites)


def changer_stock(lignes, sens, session):
    """
    RG08-RG09 : stock atomique.

    sens = -1 : debit
    sens = +1 : restitution

    Une transaction annule tous les changements
    si une operation echoue.
    """
    quantites = quantites_cumulees(lignes)

    for produit_id in sorted(quantites):
        quantite = quantites[produit_id]
        variation = sens * quantite

        filtre = {"_id": produit_id}

        if sens == -1:
            filtre["stock"] = {"$gte": quantite}

        resultat = produits.update_one(
            filtre,
            {
                "$inc": {
                    "stock": variation,
                    "version": 1
                }
            },
            session=session
        )

        if resultat.matched_count != 1:
            erreur(
                409,
                f"Stock insuffisant ou produit absent : {produit_id}"
            )

        # Le stock modifie doit aussi etre synchronise.
        document = produits.find_one(
            {"_id": produit_id},
            {"version": 1},
            session=session
        )

        sync.insert_one(
            {
                "_id": str(uuid4()),
                "typeEntite": "produit",
                "entiteId": produit_id,
                "operation": "UPDATE",
                "version": document["version"],
                "etat": "en_attente",
                "dateModification": maintenant()
            },
            session=session
        )


def creer_vente(donnees: VenteCreate):
    """Creer une vente en attente."""

    vente_id = str(uuid4())

    def operation(session):
        verifier_client(donnees.clientId, session)

        lignes, montant = preparer_lignes(
            donnees.lignes,
            session
        )

        document = {
            "_id": vente_id,
            "clientId": donnees.clientId,
            "date": maintenant(),
            "statut": "en_attente",
            "montant": montant,
            "datePaiement": None,
            "dateRemboursement": None,
            "montantRembourse": Decimal128("0.00"),
            "retourEnStock": False,
            "lignes": lignes,
            "version": 1
        }

        ventes.insert_one(
            document.copy(),
            session=session
        )

        ajouter_evenement(
            vente_id, "CREATE", 1, session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)


def lister_ventes(statut=None, client_id=None):
    filtre = {}

    if statut:
        filtre["statut"] = statut

    if client_id:
        filtre["clientId"] = client_id

    return [
        formater_vente(document)
        for document in ventes.find(filtre).sort("date", -1)
    ]


def consulter_vente(vente_id):
    return formater_vente(obtenir_vente(vente_id))


def modifier_vente(vente_id, donnees: VenteUpdate):
    """RG07 : modification seulement en attente."""

    changements = donnees.model_dump(
        exclude_unset=True
    )

    if not changements or any(
        valeur is None
        for valeur in changements.values()
    ):
        erreur(422, "Modification invalide")

    def operation(session):
        vente = obtenir_vente(vente_id, session)

        if vente["statut"] != "en_attente":
            erreur(409, "Vente non modifiable")

        modifications = {}

        if "clientId" in changements:
            verifier_client(
                donnees.clientId,
                session
            )
            modifications["clientId"] = donnees.clientId

        if "lignes" in changements:
            lignes, montant = preparer_lignes(
                donnees.lignes,
                session
            )
            modifications["lignes"] = lignes
            modifications["montant"] = montant

        document = ventes.find_one_and_update(
            {
                "_id": vente_id,
                "statut": "en_attente"
            },
            {
                "$set": modifications,
                "$inc": {"version": 1}
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            erreur(409, "Vente non modifiable")

        ajouter_evenement(
            vente_id,
            "UPDATE",
            document["version"],
            session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)


def supprimer_vente(vente_id):
    """RG07 : suppression seulement en attente."""

    def operation(session):
        vente = obtenir_vente(vente_id, session)

        if vente["statut"] != "en_attente":
            erreur(409, "Suppression interdite")

        resultat = ventes.delete_one(
            {
                "_id": vente_id,
                "statut": "en_attente"
            },
            session=session
        )

        if resultat.deleted_count != 1:
            erreur(409, "Suppression impossible")

        ajouter_evenement(
            vente_id,
            "DELETE",
            vente["version"] + 1,
            session
        )

    with client.start_session() as session:
        session.with_transaction(operation)


def confirmer_vente(vente_id):
    """RG08-RG09 : debiter le stock une seule fois."""

    def operation(session):
        vente = obtenir_vente(vente_id, session)

        if vente["statut"] != "en_attente":
            erreur(409, "Vente deja traitee")

        changer_stock(
            vente["lignes"],
            -1,
            session
        )

        document = ventes.find_one_and_update(
            {
                "_id": vente_id,
                "statut": "en_attente"
            },
            {
                "$set": {"statut": "confirmee"},
                "$inc": {"version": 1}
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            erreur(409, "Confirmation impossible")

        ajouter_evenement(
            vente_id,
            "UPDATE",
            document["version"],
            session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)


def payer_vente(vente_id):
    """RG10 : payer une vente confirmee."""

    def operation(session):
        document = ventes.find_one_and_update(
            {
                "_id": vente_id,
                "statut": "confirmee",
                "datePaiement": None
            },
            {
                "$set": {
                    "statut": "payee",
                    "datePaiement": maintenant()
                },
                "$inc": {"version": 1}
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            obtenir_vente(vente_id, session)
            erreur(409, "Paiement impossible")

        ajouter_evenement(
            vente_id,
            "UPDATE",
            document["version"],
            session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)


def annuler_vente(vente_id):
    """RG11 : annuler avant paiement."""

    def operation(session):
        vente = obtenir_vente(vente_id, session)

        if vente["statut"] not in (
            "en_attente", "confirmee"
        ):
            erreur(409, "Annulation interdite")

        if vente["statut"] == "confirmee":
            changer_stock(
                vente["lignes"],
                +1,
                session
            )

        document = ventes.find_one_and_update(
            {
                "_id": vente_id,
                "statut": vente["statut"]
            },
            {
                "$set": {"statut": "annulee"},
                "$inc": {"version": 1}
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            erreur(409, "Annulation impossible")

        ajouter_evenement(
            vente_id,
            "UPDATE",
            document["version"],
            session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)


def rembourser_vente(vente_id, retour_en_stock=False):
    """RG12 : remboursement integral une seule fois."""

    def operation(session):
        vente = obtenir_vente(vente_id, session)

        if vente["statut"] != "payee":
            erreur(409, "Remboursement interdit")

        if retour_en_stock:
            changer_stock(
                vente["lignes"],
                +1,
                session
            )

        document = ventes.find_one_and_update(
            {
                "_id": vente_id,
                "statut": "payee"
            },
            {
                "$set": {
                    "statut": "remboursee",
                    "dateRemboursement": maintenant(),
                    "montantRembourse": vente["montant"],
                    "retourEnStock": retour_en_stock
                },
                "$inc": {"version": 1}
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            erreur(409, "Remboursement impossible")

        ajouter_evenement(
            vente_id,
            "UPDATE",
            document["version"],
            session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)
