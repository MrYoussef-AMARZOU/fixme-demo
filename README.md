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
