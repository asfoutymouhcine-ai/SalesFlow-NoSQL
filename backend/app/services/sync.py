"""Version provisoire : à remplacer par la fonction commune d'Abdrahmane."""
from datetime import datetime, timezone


def mettre_en_file(db, type_entite, entite_id, operation, session=None):
    dernier = db.sync.find_one(
        {"typeEntite": type_entite, "entiteId": entite_id},
        sort=[("version", -1)],
        session=session,
    )
    db.sync.insert_one(
        {
            "typeEntite": type_entite,
            "entiteId": entite_id,
            "operation": operation,  # CREATE, UPDATE ou DELETE
            "version": dernier["version"] + 1 if dernier else 1,
            "etat": "EN_ATTENTE",
            "dateModification": datetime.now(timezone.utc),
        },
        session=session,
    )
