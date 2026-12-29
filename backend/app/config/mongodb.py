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