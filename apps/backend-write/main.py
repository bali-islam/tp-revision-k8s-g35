"""backend-write — écriture des articles (FastAPI + PostgreSQL).

Expose /api/write/* : c'est le préfixe routé par l'Ingress vers ce service.
La configuration non sensible vient de la ConfigMap, les identifiants du Secret.
"""
import os
import time

import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DB_DSN = (
    f"host={os.getenv('DB_HOST', 'postgres')} "
    f"port={os.getenv('DB_PORT', '5432')} "
    f"dbname={os.getenv('DB_NAME', 'artik8s')} "
    f"user={os.getenv('DB_USER', 'artik8s')} "
    f"password={os.getenv('DB_PASSWORD', '')}"
)

APP_ENV = os.getenv("APP_ENV", "dev")
SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id          SERIAL PRIMARY KEY,
    titre       TEXT NOT NULL,
    contenu     TEXT NOT NULL,
    auteur      TEXT NOT NULL DEFAULT 'anonyme',
    cree_le     TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

app = FastAPI(title="backend-write", docs_url="/api/write/docs", openapi_url="/api/write/openapi.json")


class ArticleIn(BaseModel):
    titre: str = Field(min_length=3, max_length=200)
    contenu: str = Field(min_length=1)
    auteur: str = Field(default="anonyme", max_length=80)


def connect(retries=1):
    """Connexion PostgreSQL, avec quelques tentatives au démarrage du pod."""
    last = None
    for attempt in range(retries):
        try:
            return psycopg.connect(DB_DSN, connect_timeout=5)
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt + 1 < retries:
                time.sleep(2)
    raise last


@app.on_event("startup")
def init_schema():
    """Crée la table si elle n'existe pas — idempotent, rejouable à chaque démarrage."""
    try:
        with connect(retries=10) as conn, conn.cursor() as cur:
            cur.execute(SCHEMA)
            conn.commit()
        print("[startup] schéma prêt", flush=True)
    except Exception as exc:  # noqa: BLE001
        # On ne bloque pas le démarrage : la readiness probe échouera tant que la base est absente
        print(f"[startup] base indisponible : {exc}", flush=True)


@app.get("/api/write/healthz")
def healthz():
    """Liveness : le process répond, sans dépendance externe."""
    return {"status": "ok", "service": "backend-write", "env": APP_ENV}


@app.get("/api/write/readyz")
def readyz():
    """Readiness : on ne prend du trafic que si PostgreSQL répond."""
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        return {"status": "ready", "database": "up"}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"base injoignable : {exc}")


@app.post("/api/write/articles", status_code=201)
def creer_article(article: ArticleIn):
    """Insère un article et renvoie la ligne créée."""
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO articles (titre, contenu, auteur) VALUES (%s, %s, %s) "
                "RETURNING id, titre, contenu, auteur, cree_le",
                (article.titre, article.contenu, article.auteur),
            )
            row = cur.fetchone()
            conn.commit()
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"insertion impossible : {exc}")

    return {"id": row[0], "titre": row[1], "contenu": row[2], "auteur": row[3], "cree_le": row[4].isoformat()}


@app.delete("/api/write/articles/{article_id}")
def supprimer_article(article_id: int):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM articles WHERE id = %s", (article_id,))
        supprime = cur.rowcount
        conn.commit()
    if not supprime:
        raise HTTPException(status_code=404, detail="article introuvable")
    return {"supprime": article_id}
