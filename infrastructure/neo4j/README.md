# Neo4j

## Installation locale

Installer Neo4j Desktop, puis créer ou démarrer l’instance locale `SalesFlow`.
Ouvrir Query et se connecter à la base `neo4j` sur `bolt://localhost:7687`
avec l’utilisateur `neo4j`.

## Exécution et vérification

Exécuter les instructions de [constraints.cypher](constraints.cypher) dans l’ordre.
Grâce à `IF NOT EXISTS`, les créations peuvent être relancées.

Dans le résultat de `SHOW CONSTRAINTS`, vérifier que `client_id_unique`,
`produit_id_unique`, `categorie_id_unique` et `vente_id_unique` imposent
l’unicité de `id` sur `Client`, `Produit`, `Categorie` et `Vente` respectivement.
