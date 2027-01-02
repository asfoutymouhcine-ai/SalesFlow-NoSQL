
"""
SalesFlow-NoSQL - Service Ventes

RG05-RG12 : gestion du cycle de vie.
RG15 : outbox transactionnelle.
"""

from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from uuid import uuid4

from bson.decimal128 import Decimal128
from fastapi import HTTPException
from pymongo import ReturnDocument

from app.config.mongodb import client, db
from app.models.vente import VenteCreate, VenteUpdate


# Collections MongoDB
ventes = db["ventes"]
produits = db["produits"]
clients = db["clients"]
sync = db["sync"]

CENTIME = Decimal("0.01")


def maintenant():
    """Retourner la date actuelle en UTC."""
    return datetime.now(timezone.utc)


def argent(valeur):
    """Convertir et arrondir un montant en DH."""
    if isinstance(valeur, Decimal128):
        valeur = valeur.to_decimal()

    return Decimal(str(valeur)).quantize(
        CENTIME,
        rounding=ROUND_HALF_UP
    )


def erreur(code, message):
    """Lever une erreur HTTP."""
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
    """Rechercher une vente par son identifiant."""
    document = ventes.find_one(
        {"_id": vente_id},
        session=session
    )

    if document is None:
        erreur(404, "Vente introuvable")

    return document


def verifier_client(client_id, session):
    """RG05 : verifier que le client existe."""
    if clients.find_one(
        {"_id": client_id},
        session=session
    ) is None:
        erreur(422, "Client inexistant")


def preparer_lignes(lignes, session):
    """
    RG05 : verifier l'existence des produits.
    RG06 : recuperer les prix depuis MongoDB.

    Le client fournit :
    - produitId
    - quantite

    Le backend determine le prix unitaire.
    """
    resultat = []
    total = Decimal("0.00")

    for ligne in lignes:

        # Verifier la quantite.
        if ligne.quantite <= 0:
            erreur(
                422,
                "Quantite strictement positive obligatoire"
            )

        # Recuperer le produit depuis MongoDB.
        produit = produits.find_one(
            {"_id": ligne.produitId},
            session=session
        )

        if produit is None:
            erreur(
                422,
                f"Produit inexistant : {ligne.produitId}"
            )

        # Recuperer le prix du produit.
        prix_stocke = produit.get("prix")

        if prix_stocke is None:
            erreur(
                422,
                f"Prix manquant : {ligne.produitId}"
            )

        # Convertir le prix en Decimal.
        try:
            prix = argent(prix_stocke)
        except (
            InvalidOperation,
            ValueError,
            TypeError,
            ArithmeticError
        ):
            erreur(
                422,
                f"Prix invalide : {ligne.produitId}"
            )

        if not prix.is_finite():
            erreur(
                422,
                f"Prix invalide : {ligne.produitId}"
            )

        if prix < 0:
            erreur(422, "Prix negatif interdit")

        # Calculer le montant de cette ligne.
        total += prix * ligne.quantite

        # Conserver le prix applique.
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
    """RG15 : enregistrer un evenement Outbox."""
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
    """RG08 : cumuler les quantites par produit."""
    quantites = defaultdict(int)

    for ligne in lignes:
        quantites[ligne["produitId"]] += ligne["quantite"]

    return dict(quantites)


def changer_stock(lignes, sens, session):
    """
    RG08-RG09 : modifier le stock atomiquement.

    sens = -1 : retirer du stock
    sens = +1 : restituer au stock

    Les modifications sont effectuees
    dans la transaction MongoDB.
    """
    quantites = quantites_cumulees(lignes)

    for produit_id in sorted(quantites):
        quantite = quantites[produit_id]
        variation = sens * quantite

        filtre = {"_id": produit_id}

        # Empecher le stock negatif.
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

        # Recuperer la nouvelle version.
        document = produits.find_one(
            {"_id": produit_id},
            {"version": 1},
            session=session
        )

        # Enregistrer l'evenement produit.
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

        # Verifier le client.
        verifier_client(
            donnees.clientId,
            session
        )

        # Preparer les lignes et calculer le total.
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

        # Enregistrer la vente.
        ventes.insert_one(
            document.copy(),
            session=session
        )

        # Evenement Outbox CREATE.
        ajouter_evenement(
            vente_id,
            "CREATE",
            1,
            session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)


def lister_ventes(statut=None, client_id=None):
    """Lister les ventes avec filtres optionnels."""

    filtre = {}

    if statut:
        filtre["statut"] = statut

    if client_id:
        filtre["clientId"] = client_id

    return [
        formater_vente(document)
        for document in ventes.find(filtre).sort(
            "date", -1
        )
    ]


def consulter_vente(vente_id):
    """Consulter une vente."""
    return formater_vente(
        obtenir_vente(vente_id)
    )


def modifier_vente(vente_id, donnees: VenteUpdate):
    """RG07 : modifier une vente en attente."""

    changements = donnees.model_dump(
        exclude_unset=True
    )

    if not changements or any(
        valeur is None
        for valeur in changements.values()
    ):
        erreur(422, "Modification invalide")

    def operation(session):

        vente = obtenir_vente(
            vente_id,
            session
        )

        if vente["statut"] != "en_attente":
            erreur(
                409,
                "Vente non modifiable"
            )

        modifications = {}

        # Modification du client.
        if "clientId" in changements:
            verifier_client(
                donnees.clientId,
                session
            )

            modifications["clientId"] = donnees.clientId

        # Modification des lignes.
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
            erreur(
                409,
                "Vente non modifiable"
            )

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
    """RG07 : supprimer une vente en attente."""

    def operation(session):

        vente = obtenir_vente(
            vente_id,
            session
        )

        if vente["statut"] != "en_attente":
            erreur(
                409,
                "Suppression interdite"
            )

        resultat = ventes.delete_one(
            {
                "_id": vente_id,
                "statut": "en_attente"
            },
            session=session
        )

        if resultat.deleted_count != 1:
            erreur(
                409,
                "Suppression impossible"
            )

        ajouter_evenement(
            vente_id,
            "DELETE",
            vente["version"] + 1,
            session
        )

    with client.start_session() as session:
        session.with_transaction(operation)


def confirmer_vente(vente_id):
    """
    RG08-RG09 :
    Confirmer la vente et debiter le stock.
    """

    def operation(session):

        vente = obtenir_vente(
            vente_id,
            session
        )

        if vente["statut"] != "en_attente":
            erreur(
                409,
                "Vente deja traitee"
            )

        # Debiter le stock.
        changer_stock(
            vente["lignes"],
            -1,
            session
        )

        # Confirmer la vente.
        document = ventes.find_one_and_update(
            {
                "_id": vente_id,
                "statut": "en_attente"
            },
            {
                "$set": {
                    "statut": "confirmee"
                },
                "$inc": {
                    "version": 1
                }
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            erreur(
                409,
                "Confirmation impossible"
            )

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
                "$inc": {
                    "version": 1
                }
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            obtenir_vente(
                vente_id,
                session
            )

            erreur(
                409,
                "Paiement impossible"
            )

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
    """RG11 : annuler une vente avant paiement."""

    def operation(session):

        vente = obtenir_vente(
            vente_id,
            session
        )

        if vente["statut"] not in (
            "en_attente",
            "confirmee"
        ):
            erreur(
                409,
                "Annulation interdite"
            )

        # Restituer le stock si la vente
        # avait deja ete confirmee.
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
                "$set": {
                    "statut": "annulee"
                },
                "$inc": {
                    "version": 1
                }
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            erreur(
                409,
                "Annulation impossible"
            )

        ajouter_evenement(
            vente_id,
            "UPDATE",
            document["version"],
            session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)


def rembourser_vente(
    vente_id,
    retour_en_stock=False
):
    """
    RG12 :
    Rembourser integralement une vente payee.

    Le retour en stock est optionnel.
    """

    def operation(session):

        vente = obtenir_vente(
            vente_id,
            session
        )

        if vente["statut"] != "payee":
            erreur(
                409,
                "Remboursement interdit"
            )

        # Restitution optionnelle du stock.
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
                "$inc": {
                    "version": 1
                }
            },
            return_document=ReturnDocument.AFTER,
            session=session
        )

        if document is None:
            erreur(
                409,
                "Remboursement impossible"
            )

        ajouter_evenement(
            vente_id,
            "UPDATE",
            document["version"],
            session
        )

        return formater_vente(document)

    with client.start_session() as session:
        return session.with_transaction(operation)
