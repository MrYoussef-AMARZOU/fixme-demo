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
