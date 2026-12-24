# SalesFlow-NoSQL

Application de gestion des ventes — React, FastAPI, MongoDB (sharding et réplication), Neo4j.

## Organisation
- `main`: version stable
- `develop`: intégration
- `feature/ventes-cluster`: Mouhcine
- `feature/catalogue`: Saad
- `feature/clients-statistiques`: Karima
- `feature/graphe-sync`: Abdrahmane

## Démarrage backend (squelette uniquement)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Démarrage frontend
```bash
cd frontend
npm install
npm run dev
```

Le cluster MongoDB, le graphe Neo4j, les routes métier et les tests restent à développer.
