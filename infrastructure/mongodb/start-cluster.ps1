$ErrorActionPreference = "Stop"

# Se positionner dans le dossier du script
Set-Location $PSScriptRoot

Write-Host "Demarrage du cluster SalesFlow..." -ForegroundColor Cyan

# Fonction pour executer Docker Compose
function Invoke-SalesCompose {
    docker compose @args

    if ($LASTEXITCODE -ne 0) {
        throw "Erreur Docker Compose"
    }
}

# Fonction d'initialisation MongoDB
function Initialize-MongoNode {
    param(
        [string]$service,
        [int]$port
    )

    Write-Host "Configuration de $service..." -ForegroundColor Yellow

    # Attendre que MongoDB soit disponible
    $ready = $false

    for ($i = 0; $i -lt 45; $i++) {

        docker compose exec -T $service mongosh `
            --quiet --port $port `
            --eval "db.adminCommand({ping:1})" *> $null

        if ($LASTEXITCODE -eq 0) {
            $ready = $true
            break
        }

        Start-Sleep -Seconds 2
    }

    if (-not $ready) {
        throw "$service indisponible"
    }

    # Copier le fichier JavaScript dans le conteneur
    Invoke-SalesCompose cp ./init-cluster.js "${service}:/tmp/init-cluster.js"

    # Executer le fichier JavaScript
    Invoke-SalesCompose exec -T -e "SALES_NODE=$service" $service mongosh --quiet --port $port --file /tmp/init-cluster.js

    Write-Host "$service configure avec succes" -ForegroundColor Green
}

# Etape 1 : Demarrer les 7 serveurs
Write-Host "Demarrage des serveurs MongoDB..."

Invoke-SalesCompose up -d configsvr shard1a shard1b shard1c shard2a shard2b shard2c

# Etape 2 : Config Server
Initialize-MongoNode "configsvr" 27019

# Etape 3 : Premier Replica Set
Initialize-MongoNode "shard1a" 27018

# Etape 4 : Deuxieme Replica Set
Initialize-MongoNode "shard2a" 27018

# Etape 5 : Demarrer Mongos
Invoke-SalesCompose up -d mongos

# Etape 6 : Configuration du Sharding
Initialize-MongoNode "mongos" 27017

# Etape 7 : Verification finale
Invoke-SalesCompose ps

Write-Host "====================================" -ForegroundColor Green
Write-Host "CLUSTER SALESFLOW PRET" -ForegroundColor Green
Write-Host "mongodb://127.0.0.1:27020/salesflow"
Write-Host "====================================" -ForegroundColor Green