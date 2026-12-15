"""backend-read — lecture des articles (FastAPI + PostgreSQL).

Expose /api/read/* : préfixe routé par l'Ingress vers ce service.
Contient aussi /api/read/load, utilisé pour faire monter le CPU et démontrer le HPA.
"""
import os
import socket
import time

import psycopg
from fastapi import FastAPI, HTTPException, Query

DB_DSN = (
    f"host={os.getenv('DB_HOST', 'postgres')} "
    f"port={os.getenv('DB_PORT', '5432')} "
    f"dbname={os.getenv('DB_NAME', 'artik8s')} "
    f"user={os.getenv('DB_USER', 'artik8s')} "
    f"password={os.getenv('DB_PASSWORD', '')}"
)

APP_ENV = os.getenv("APP_ENV", "dev")
PAGE_SIZE = int(os.getenv("PAGE_SIZE", "20"))

app = FastAPI(title="backend-read", docs_url="/api/read/docs", openapi_url="/api/read/openapi.json")


def connect():
    return psycopg.connect(DB_DSN, connect_timeout=5)


@app.get("/api/read/healthz")
def healthz():
    return {"status": "ok", "service": "backend-read", "env": APP_ENV, "pod": socket.gethostname()}


@app.get("/api/read/readyz")
def readyz():
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        return {"status": "ready", "database": "up"}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"base injoignable : {exc}")


@app.get("/api/read/articles")
def lister_articles(limite: int = Query(default=None, ge=1, le=200)):
    """Liste les articles, du plus récent au plus ancien."""
    limite = limite or PAGE_SIZE
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, titre, contenu, auteur, cree_le FROM articles "
                "ORDER BY cree_le DESC LIMIT %s",
                (limite,),
            )
            lignes = cur.fetchall()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"lecture impossible : {exc}")

    return {
        "pod": socket.gethostname(),          # visible dans l'UI : montre la répartition de charge
        "total": len(lignes),
        "articles": [
            {"id": r[0], "titre": r[1], "contenu": r[2], "auteur": r[3], "cree_le": r[4].isoformat()}
            for r in lignes
        ],
    }


@app.get("/api/read/articles/{article_id}")
def lire_article(article_id: int):
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id, titre, contenu, auteur, cree_le FROM articles WHERE id = %s",
            (article_id,),
        )
        r = cur.fetchone()
    if not r:
        raise HTTPException(status_code=404, detail="article introuvable")
    return {"id": r[0], "titre": r[1], "contenu": r[2], "auteur": r[3], "cree_le": r[4].isoformat()}


@app.get("/api/read/load")
def charge_cpu(ms: int = Query(default=200, ge=1, le=5000)):
    """Consomme du CPU pendant `ms` millisecondes — sert à déclencher le HPA en TP."""
    fin = time.time() + ms / 1000
    boucles = 0
    while time.time() < fin:
        boucles += 1
        _ = sum(i * i for i in range(1000))
    return {"pod": socket.gethostname(), "ms": ms, "boucles": boucles}
