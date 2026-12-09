# FixMe — Assistant réparation (démo)

Une seule application : FastAPI sert l'API (`/chat/stream`, `/health`) et l'interface (`/`).

## Lancer en local

```bash
cd backend
python -m venv venv && venv/Scripts/pip install -r requirements.txt
echo GITHUB_TOKEN=... > .env   # token GitHub Models, jamais commité
venv/Scripts/uvicorn app:app --port 8000
```

Puis ouvrir http://localhost:8000.

## Docker

```bash
docker build -t fixme .
docker run -p 8000:8000 -e GITHUB_TOKEN=... fixme
```

L'hébergeur peut imposer son port via la variable `PORT`.

## Azure App Service (offre gratuite F1)

Déploiement du code Python, sans Docker. Commande de démarrage :

```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --app-dir backend
```

Le token se règle dans Azure (Configuration > Paramètres d'application), variable `GITHUB_TOKEN`.

## Render (offre gratuite)

Le fichier `render.yaml` décrit le service. Sur render.com : New > Blueprint, choisir ce dépôt,
puis saisir `GITHUB_TOKEN` quand Render le demande. Le service s'endort après 15 min sans visite
et met environ une minute à se réveiller.

## Brancher un autre modèle (clé d'API)

Bouton Réglages en haut à droite : choisir un fournisseur et coller sa clé, puis « Tester la connexion ».
Gratuits avec clé : Groq, Gemini, GitHub Models, OpenRouter, Cohere, OpenCode Zen, Z.ai, Zhipu, NVIDIA NIM,
ModelScope, AxForge, Runcrate, Gonka, Aion Labs. Gratuits sans clé : Kilo Code, OVHcloud, LLM7.io.
Payants : Meta Muse, OpenAI. Chaque fournisseur propose plusieurs modèles ; si celui choisi échoue,
deux autres du même fournisseur sont essayés, puis la chaîne du serveur.
Sans aucune clé, le serveur se rabat sur les modèles gratuits sans clé (Kilo, OVH, LLM7) ;
`KEYLESS_FALLBACK=0` désactive ce secours.
« Adresse personnalisée » accepte toute API compatible OpenAI en https (les adresses privées ou locales sont refusées).
La clé reste dans le navigateur (localStorage) et n'est utilisée que pour appeler ce fournisseur.
Côté serveur, on peut aussi définir `GROQ_API_KEY`, `GEMINI_API_KEY`, `META_API_KEY`, `OPENROUTER_API_KEY` ou `OPENAI_API_KEY`
(sur Render : Environment) ; ils s'ajoutent à la chaîne de secours après `GITHUB_TOKEN`.

## Recherche vectorielle (pgvector + embeddings)

Optionnelle : sans base, l'app garde la recherche par mots-clés et le cache en mémoire.
Avec `DATABASE_URL`, les 121 pannes iFixit sont transformées en vecteurs au démarrage
(une seule fois, puis seulement si le modèle ou les données changent) et rangées dans
PostgreSQL avec l'extension **pgvector** (index HNSW, distance cosinus).

À chaque question (après masquage, guardrail et routeur) :
1. la question devient un vecteur (un seul appel d'embedding) ;
2. **cache sémantique** : si une question de même sens a déjà été répondue, la réponse
   est renvoyée sans appeler le LLM (0 token) ;
3. sinon, les **6 pannes les plus proches par le sens** vont dans le prompt
   (« l'écran ne s'allume plus » trouve « Black screen » même sans mot commun).

Variables :

| Variable | Rôle |
|---|---|
| `DATABASE_URL` | `postgresql://…` d'une base avec pgvector (Neon ou Supabase gratuits) |
| `GEMINI_API_KEY` | embeddings `gemini-embedding-001` (gratuit) — prioritaire |
| `GITHUB_TOKEN` | sinon `openai/text-embedding-3-small` via GitHub Models |
| `EMBED_BASE_URL`, `EMBED_MODEL`, `EMBED_API_KEY` | n'importe quelle API d'embeddings compatible OpenAI (ex. Ollama : `http://127.0.0.1:11434/v1` + `embeddinggemma`) |
| `RAG_MIN_SIM`, `CACHE_MIN_SIM` | seuils de similarité (défauts par modèle dans `backend/rag.py`) |

Les vecteurs sont ramenés à 768 dimensions. `GET /health` → `vector_search` indique si
la recherche est prête, le modèle utilisé et le nombre de pannes indexées.

Base gratuite : créer un projet sur [neon.tech](https://neon.tech), copier la chaîne de
connexion (avec `?sslmode=require`) dans Render → Environment → `DATABASE_URL`.
L'extension `vector` est créée automatiquement au démarrage.

## Prix de réparation observés (Maroc, MAD)

`backend/data/repair_prices.jsonl` contient 1 090 prix vérifiés relevés le 2026-12-08 sur des boutiques publiques
(OFON, screen.ma, reparationpc.ma, SOSPhone, Samsung service officiel…). `backend/prices.py` les filtre par pièce,
marque, modèle et type d'appareil (0 token, sans base) et ajoute au prompt les 8 lignes les plus proches.
Le modèle les cite comme ordre de grandeur, jamais comme un devis FixMe ; sans ligne pertinente, il ne donne aucun chiffre.

Mettre à jour le relevé (nécessite pandas + pyarrow) :

```
python backend/scripts/import_prices.py "<chemin>/prices_checked.parquet"
```
