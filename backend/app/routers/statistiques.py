from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.config.database import get_db

router = APIRouter(prefix="/statistiques", tags=["statistiques"])

STATUTS = ["EN_ATTENTE", "CONFIRMEE", "PAYEE", "ANNULEE", "REMBOURSEE"]


def minuit_utc(jour: date):
    return datetime.combine(jour, time.min, tzinfo=timezone.utc)


@router.get("")
def statistiques(debut: date | None = None, fin: date | None = None, db=Depends(get_db)):
    if debut and fin and debut > fin:
        raise HTTPException(422, "La date de début doit précéder la date de fin")

    # La période porte sur la date de la vente, jour de fin inclus
    periode = {}
    if debut:
        periode["$gte"] = minuit_utc(debut)
    if fin:
        periode["$lt"] = minuit_utc(fin + timedelta(days=1))

    pipeline = [{"$match": {"date": periode}}] if periode else []
    pipeline.append({"$group": {"_id": "$statut", "nombre": {"$sum": 1}}})

    comptes = dict.fromkeys(STATUTS, 0)
    for ligne in db.ventes.aggregate(pipeline):
        comptes[ligne["_id"]] = ligne["nombre"]

    return {
        "source": "MongoDB",
        "periode": {"debut": debut, "fin": fin},
        "ventesParStatut": comptes,
    }
