"""Après npm run build, lancer python -m pytest tests/dashboard_e2e.py depuis backend.
Prérequis : Playwright, Edge et Uvicorn.
"""
from pathlib import Path
from threading import Thread
import socket
import time

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import sync_playwright, expect

from app.main import app
from app.routers.analyses_neo4j import transaction


def test_dashboard(graphe, monkeypatch):
    tx, k = graphe
    tx.run("""
        MATCH (p:Produit {id:$k+'1'}), (m:Produit {id:$k+'2'})
        CREATE (c:Categorie {id:$k+'R',nom:'Informatique'}),
               (s:Categorie {id:$k+'B',nom:'Accessoires'}),
               (s)-[:SOUS_CATEGORIE_DE]->(c),
               (p)-[:APPARTIENT_A]->(c), (m)-[:APPARTIENT_A]->(s)
    """, k=k).consume()
    # La transaction de test est partagée : sérialiser les lectures HTTP.
    from threading import Lock
    lock = Lock()
    def lecture():
        with lock:
            yield tx
    monkeypatch.setitem(app.dependency_overrides, transaction, lecture)
    site = FastAPI()
    site.mount("/api", app)
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    site.mount("/", StaticFiles(directory=dist, html=True))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(site, log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets":[sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.05)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page()
                page.set_default_timeout(8000)
                errors = []
                page.on("pageerror", lambda err: errors.append(err.name))
                page.goto("http://127.0.0.1:" + str(sock.getsockname()[1]))
                page.get_by_role("combobox", name="Client", exact=True).select_option(k+"S")
                expect(page.get_by_text("Score · 1", exact=True)).to_be_visible()
                page.get_by_role("combobox", name="Catégorie", exact=True).select_option(k+"R")
                expect(page.get_by_text("PC + Souris", exact=True)).to_be_visible()
                page.get_by_role("combobox", name="Sous-catégorie").select_option(k+"B")
                expect(page.get_by_text("Aucune paire pour ces filtres.")).to_be_visible()
                page.set_viewport_size({"width":375, "height":800})
                page.get_by_role("combobox", name="Client", exact=True).select_option(k+"A")
                page.locator("summary").click()
                expect(page.get_by_text("Souris · 2 × 150.00 DH")).to_be_visible()
                expect(page.get_by_text("2 unités", exact=True)).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                # Reproduire l'état synchronisé après remboursement, sans lancer le worker.
                with lock:
                    tx.run("""
                        MATCH (a:Client {id:$k+'A'})-[:EFFECTUE]->(v:Vente)
                        MATCH (a)-[r:ACHETE]->(:Produit)
                        SET v.statut='Remboursée', v.montantRembourse=v.montant
                        DELETE r
                    """, k=k).consume()
                page.get_by_text("Actualiser").click()
                expect(page.get_by_text("Remboursée", exact=True)).to_be_visible()
                page.get_by_role("combobox", name="Client", exact=True).select_option(k+"S")
                expect(page.get_by_text("Aucune recommandation disponible.")).to_be_visible()
                page.route("**/api/analyses/options", lambda route: route.fulfill(status=503))
                page.get_by_text("Actualiser").click()
                expect(page.get_by_role("alert")).to_have_text("Neo4j est temporairement indisponible.")
                assert not errors
                browser.close()
        finally:
            server.should_exit = True
            thread.join(5)
