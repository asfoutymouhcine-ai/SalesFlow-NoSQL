from pymongo import MongoClient
from dotenv import load_dotenv
from pathlib import Path
import os

# Charger le fichier .env depuis la racine du projet
env_path = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(env_path)

# Recuperer les variables d'environnement
MONGODB_URI = os.environ["MONGODB_URI"]
MONGODB_DB = os.environ["MONGODB_DB"]

# Creer le client MongoDB
client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=5000
)

# Selectionner la base de donnees
db = client[MONGODB_DB]

# Fonction pour tester la connexion
def test_connection():
    client.admin.command("ping")
    return True




# ============================================
# INITIALISATION AUTOMATIQUE DES COLLECTIONS
# ============================================

def initialiser_collections():
    """
    Creer automatiquement les collections
    manquantes au demarrage de FastAPI.

    Les collections existantes et leurs
    donnees sont conservees.
    """

    collections_requises = [
        "produits",
        "sync"
    ]

    # Recuperer les collections deja presentes
    collections_existantes = set(
        db.list_collection_names()
    )

    # Creer uniquement les collections absentes
    for nom in collections_requises:

        if nom not in collections_existantes:
            try:
                db.create_collection(nom)
                print(f"[MongoDB] Collection creee : {nom}")

            except Exception:
                # Une autre instance pourrait avoir
                # cree la collection entre-temps.
                if nom not in db.list_collection_names():
                    raise

        else:
            print(f"[MongoDB] Collection existante : {nom}")
