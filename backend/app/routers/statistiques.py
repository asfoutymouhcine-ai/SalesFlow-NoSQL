from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException

from app.config.database import get_db

router = APIRouter(prefix="/statistiques", tags=["statistiques"])

STATUTS = ["EN_ATTENTE", "CONFIRMEE", "PAYEE", "ANNULEE", "REMBOURSEE"]


def minuit_utc(jour: date):
    return datetime.combine(jour, time.min, tzinfo=timezone.utc)


def sommes_par_mois(db, champ_date, champ_montant, periode):
    """Additionne champ_montant par mois (UTC) de champ_date."""
    pipeline = [
        # $type ignore les ventes dont la date est absente ou nulle
        {"$match": {champ_date: {"$type": "date", **periode}}},
        {
            "$group": {
                "_id": {"$dateToString": {"format": "%Y-%m", "date": f"${champ_date}"}},
                "total": {"$sum": f"${champ_montant}"},
            }
        },
    ]
    # Les montants sont des Decimal128 ($sum renvoie 0 s'il n'y en a aucun)
    return {l["_id"]: Decimal(str(l["total"])) for l in db.ventes.aggregate(pipeline)}


def chiffre_affaires(db, periode):
    encaisse = sommes_par_mois(db, "datePaiement", "montant", periode)
    rembourse = sommes_par_mois(db, "dateRemboursement", "montantRembourse", periode)
    zero = Decimal("0")

    def ligne(entree, sortie):
        return {
            "encaissements": f"{entree:.2f}",
            "remboursements": f"{sortie:.2f}",
            "caNet": f"{entree - sortie:.2f}",
        }

    mois = [
        {"mois": m, **ligne(encaisse.get(m, zero), rembourse.get(m, zero))}
        for m in sorted(encaisse.keys() | rembourse.keys())
    ]
    return mois, ligne(sum(encaisse.values(), zero), sum(rembourse.values(), zero))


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

    ca_mensuel, totaux = chiffre_affaires(db, periode)

    return {
        "source": "MongoDB",
        "periode": {"debut": debut, "fin": fin},
        "ventesParStatut": comptes,
        "caMensuel": ca_mensuel,
        "totaux": totaux,
    }
