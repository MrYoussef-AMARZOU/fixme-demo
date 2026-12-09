# Image unique : FastAPI sert l'API (/chat/stream, /health) et l'interface (/).
FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app.py backend/rag.py backend/prices.py backend/scope.py backend/
COPY backend/data/ backend/data/
COPY frontend/ frontend/
WORKDIR /app/backend
ENV PORT=8000
EXPOSE 8000
# Le token GitHub Models se passe en variable d'environnement GITHUB_TOKEN, jamais dans l'image.
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT}"]
