"""Recherche vectorielle FixMe : PostgreSQL + pgvector, avec de vrais embeddings.

Actif seulement si DATABASE_URL et un fournisseur d'embeddings sont configurés.
Sinon (ou en cas de panne), app.py garde la recherche par mots-clés et le cache
en mémoire : le chat ne tombe jamais à cause de la base.

Fournisseur d'embeddings, dans cet ordre :
  1. EMBED_BASE_URL + EMBED_MODEL (+ EMBED_API_KEY)  -> n'importe quelle API compatible OpenAI
     (ex. Ollama en local : http://127.0.0.1:11434/v1 + embeddinggemma)
  2. GEMINI_API_KEY  -> gemini-embedding-001 (gratuit)
  3. GITHUB_TOKEN    -> openai/text-embedding-3-small via GitHub Models (gratuit)

Les vecteurs sont ramenés à 768 dimensions (troncature + normalisation, valable pour
ces modèles entraînés « Matryoshka ») pour que la table garde un format fixe.
"""
import asyncio
import hashlib
import logging
import math
import os
import re

from openai import AsyncOpenAI

log = logging.getLogger("fixme.rag")

EMBED_DIM = 768
CACHE_MAX_ROWS = 500

# Seuils de similarité cosinus : chaque modèle a sa propre échelle.
# RAG_MIN_SIM / CACHE_MIN_SIM permettent de les ajuster sans toucher au code.
DEFAULT_MIN_SIM = {
    "gemini-embedding-001": 0.62,
    "openai/text-embedding-3-small": 0.35,
    "embeddinggemma": 0.48,
}
DEFAULT_CACHE_SIM = {
    "gemini-embedding-001": 0.93,
    "openai/text-embedding-3-small": 0.85,
    "embeddinggemma": 0.86,
}

SCHEMA_SQL = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS fixme_meta (
    key   text PRIMARY KEY,
    value text NOT NULL
);
CREATE TABLE IF NOT EXISTS known_issues (
    issue_id    text PRIMARY KEY,
    brand       text NOT NULL,
    device_type text NOT NULL,
    model       text NOT NULL,
    component   text NOT NULL,
    symptom     text NOT NULL,
    source_url  text,
    content     text NOT NULL,
    embedding   vector({EMBED_DIM}) NOT NULL
);
CREATE INDEX IF NOT EXISTS known_issues_embedding_idx
    ON known_issues USING hnsw (embedding vector_cosine_ops);
CREATE TABLE IF NOT EXISTS answer_cache (
    id         bigserial PRIMARY KEY,
    query      text NOT NULL,
    response   text NOT NULL,
    embedding  vector({EMBED_DIM}) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS answer_cache_embedding_idx
    ON answer_cache USING hnsw (embedding vector_cosine_ops);
"""


def embed_configs() -> list[dict]:
    """Toutes les sources d'embeddings disponibles, dans l'ordre de préférence."""
    out = []
    base_url = os.getenv("EMBED_BASE_URL", "").strip()
    model = os.getenv("EMBED_MODEL", "").strip()
    if base_url and model:
        out.append({"base_url": base_url, "model": model, "api_key": os.getenv("EMBED_API_KEY", "").strip() or "none"})
    gemini = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini:
        out.append({"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
                    "model": "gemini-embedding-001", "api_key": gemini})
    github = os.getenv("GITHUB_TOKEN", "").strip()
    if github:
        out.append({"base_url": "https://models.github.ai/inference",
                    "model": "openai/text-embedding-3-small", "api_key": github})
    return out


def embed_config() -> dict | None:
    base_url = os.getenv("EMBED_BASE_URL", "").strip()
    model = os.getenv("EMBED_MODEL", "").strip()
    if base_url and model:
        return {"base_url": base_url, "model": model,
                "api_key": os.getenv("EMBED_API_KEY", "").strip() or "none"}
    gemini = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini:
        return {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
                "model": "gemini-embedding-001", "api_key": gemini}
    github = os.getenv("GITHUB_TOKEN", "").strip()
    if github:
        return {"base_url": "https://models.github.ai/inference",
                "model": "openai/text-embedding-3-small", "api_key": github}
    return None


def issue_text(row: dict) -> str:
    """Texte embarqué pour une panne : appareil, composant et symptôme."""
    return f"{row['model']} ({row['device_type']}) · {row['component']} · {row['symptom']}"


def to_literal(vec: list[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


def fit(vec: list[float]) -> list[float]:
    if len(vec) < EMBED_DIM:
        raise ValueError(f"le modèle renvoie {len(vec)} dimensions, il en faut au moins {EMBED_DIM}")
    cut = vec[:EMBED_DIM]
    norm = math.sqrt(sum(x * x for x in cut)) or 1.0
    return [x / norm for x in cut]


class Rag:
    def __init__(self) -> None:
        self.db_url = os.getenv("DATABASE_URL", "").strip()
        self.cfg = embed_config()
        self.pool = None
        self.client = None
        self.ready = False
        self.rows = 0
        self.error = ""
        model = self.cfg["model"] if self.cfg else ""
        self.min_sim = float(os.getenv("RAG_MIN_SIM") or DEFAULT_MIN_SIM.get(model, 0.5))
        self.cache_sim = float(os.getenv("CACHE_MIN_SIM") or DEFAULT_CACHE_SIM.get(model, 0.92))

    @property
    def enabled(self) -> bool:
        return bool(self.db_url and self.cfg)

    def status(self) -> dict:
        return {
            "enabled": self.enabled,
            "ready": self.ready,
            "rows": self.rows,
            "embed_model": self.cfg["model"] if self.cfg else None,
            "error": self.error or None,
        }

    def _clean(self, e: Exception) -> str:
        """Message d'erreur court, sans URL de base ni clé."""
        text = f"{type(e).__name__}: {e}"
        text = re.sub(r"postgres(?:ql)?://\S+", "postgresql://***", text)
        if self.cfg and self.cfg["api_key"] not in ("", "none"):
            text = text.replace(self.cfg["api_key"], "***")
        return text[:200]

    # ---------- base (psycopg synchrone dans un thread : marche aussi sous Windows) ----------

    def _run(self, sql: str, params=None, fetch: str = "none"):
        with self.pool.connection() as conn:
            cur = conn.execute(sql, params)
            if fetch == "all":
                return cur.fetchall()
            if fetch == "one":
                return cur.fetchone()
            return None

    async def _db(self, sql: str, params=None, fetch: str = "none"):
        return await asyncio.wait_for(asyncio.to_thread(self._run, sql, params, fetch), timeout=15)

    # ---------- embeddings ----------

    async def embed(self, texts: list[str]) -> list[list[float]]:
        resp = await self.client.embeddings.create(model=self.cfg["model"], input=texts)
        if isinstance(resp, str):
            raise RuntimeError("réponse inattendue du fournisseur d'embeddings")
        data = sorted(resp.data, key=lambda d: d.index)
        return [fit(d.embedding) for d in data]

    # ---------- démarrage : schéma + indexation des pannes ----------

    async def start(self, issues: list[dict]) -> None:
        if not self.enabled:
            return
        try:
            from psycopg_pool import ConnectionPool

            self.client = AsyncOpenAI(base_url=self.cfg["base_url"], api_key=self.cfg["api_key"],
                                      timeout=60.0, max_retries=1)
            self.pool = ConnectionPool(self.db_url, min_size=0, max_size=4, open=False,
                                       kwargs={"autocommit": True, "connect_timeout": 10})
            await asyncio.to_thread(self.pool.open, True, 20.0)
            await self._db(SCHEMA_SQL)
            await self._index(issues)
            self.ready = True
            self.error = ""
            log.info("pgvector prêt : %s pannes indexées avec %s", self.rows, self.cfg["model"])
        except Exception as e:
            self.error = self._clean(e)
            log.warning("pgvector désactivé : %s", self.error)

    async def _index(self, issues: list[dict]) -> None:
        embed_id = f"{self.cfg['model']}@{self.cfg['base_url']}#{EMBED_DIM}"
        texts = [issue_text(r) for r in issues]
        data_hash = hashlib.sha256("\n".join(r["issue_id"] + "|" + t for r, t in zip(issues, texts)).encode()).hexdigest()

        meta = dict(await self._db("SELECT key, value FROM fixme_meta", fetch="all"))
        if meta.get("embed_id") == embed_id and meta.get("data_hash") == data_hash:
            self.rows = (await self._db("SELECT count(*) FROM known_issues", fetch="one"))[0]
            return

        if meta.get("embed_id") != embed_id:
            # Autre modèle : les anciens vecteurs ne sont pas comparables, on repart de zéro.
            await self._db("TRUNCATE known_issues, answer_cache")

        vectors: list[list[float]] = []
        for i in range(0, len(texts), 50):
            vectors += await self.embed(texts[i:i + 50])

        rows = [
            (r["issue_id"], r["brand"], r["device_type"], r["model"], r["component"], r["symptom"],
             r.get("source_url"), t, to_literal(v))
            for r, t, v in zip(issues, texts, vectors)
        ]

        def write() -> None:
            with self.pool.connection() as conn, conn.transaction():
                with conn.cursor() as cur:
                    cur.executemany(
                        """INSERT INTO known_issues
                           (issue_id, brand, device_type, model, component, symptom, source_url, content, embedding)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
                           ON CONFLICT (issue_id) DO UPDATE SET
                             brand = EXCLUDED.brand, device_type = EXCLUDED.device_type, model = EXCLUDED.model,
                             component = EXCLUDED.component, symptom = EXCLUDED.symptom,
                             source_url = EXCLUDED.source_url, content = EXCLUDED.content,
                             embedding = EXCLUDED.embedding""",
                        rows,
                    )
                    cur.execute("DELETE FROM known_issues WHERE NOT (issue_id = ANY(%s))",
                                ([r["issue_id"] for r in issues],))
                    for key, value in (("embed_id", embed_id), ("data_hash", data_hash)):
                        cur.execute(
                            "INSERT INTO fixme_meta (key, value) VALUES (%s, %s) "
                            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                            (key, value),
                        )

        await asyncio.wait_for(asyncio.to_thread(write), timeout=60)
        self.rows = len(rows)

    # ---------- requêtes du chat ----------

    async def query_vector(self, text: str) -> list[float] | None:
        if not self.ready:
            return None
        try:
            return (await asyncio.wait_for(self.embed([text]), timeout=10))[0]
        except Exception as e:
            log.warning("embedding de la question impossible : %s", self._clean(e))
            return None

    async def search_issues(self, qvec: list[float], brand: str | None, device_type: str | None,
                            generic_brands: set[str], limit: int = 6) -> list[dict] | None:
        """Pannes les plus proches du sens de la question ; None si la base ne répond pas."""
        lit = to_literal(qvec)
        try:
            found = await self._db(
                """SELECT model, brand, device_type, component, symptom,
                          1 - (embedding <=> %(v)s::vector) AS sim
                   FROM known_issues
                   WHERE (%(dt)s::text IS NULL OR device_type = %(dt)s)
                     AND (%(br)s::text IS NULL OR brand = %(br)s OR brand = ANY(%(gen)s))
                   ORDER BY embedding <=> %(v)s::vector
                   LIMIT 20""",
                {"v": lit, "dt": device_type, "br": brand, "gen": list(generic_brands)},
                fetch="all",
            )
        except Exception as e:
            log.warning("recherche pgvector impossible : %s", self._clean(e))
            return None
        results, seen = [], set()
        for model, br, dt, component, symptom, sim in found:
            if sim < self.min_sim or symptom.lower() in seen:
                continue
            seen.add(symptom.lower())
            results.append({"model": model, "brand": br, "device_type": dt,
                            "component": component, "symptom": symptom, "sim": round(float(sim), 3)})
            if len(results) >= limit:
                break
        return results

    async def cache_lookup(self, qvec: list[float]) -> str | None:
        try:
            row = await self._db(
                """SELECT response, 1 - (embedding <=> %(v)s::vector) AS sim
                   FROM answer_cache ORDER BY embedding <=> %(v)s::vector LIMIT 1""",
                {"v": to_literal(qvec)}, fetch="one",
            )
        except Exception as e:
            log.warning("cache pgvector illisible : %s", self._clean(e))
            return None
        if row and row[1] >= self.cache_sim:
            return row[0]
        return None

    async def cache_store(self, query: str, response: str, qvec: list[float]) -> None:
        try:
            await self._db(
                "INSERT INTO answer_cache (query, response, embedding) VALUES (%s, %s, %s::vector)",
                (query, response, to_literal(qvec)),
            )
            await self._db(
                """DELETE FROM answer_cache WHERE id NOT IN
                   (SELECT id FROM answer_cache ORDER BY id DESC LIMIT %s)""",
                (CACHE_MAX_ROWS,),
            )
        except Exception as e:
            log.warning("écriture du cache pgvector impossible : %s", self._clean(e))
