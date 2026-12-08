import os
import re
import json
import time
import unicodedata
from pathlib import Path
from difflib import SequenceMatcher
from typing import AsyncGenerator
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from openai import AsyncOpenAI

# Chargement automatique de backend/.env
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ[k.strip()] = v.strip().strip('"').strip("'")

app = FastAPI(title="FixMe AI Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
http_client = httpx.AsyncClient(verify=False, timeout=30.0)

PROVIDER_CHAIN = [
    {
        "base_url": "https://models.github.ai/inference",
        "model": "openai/gpt-4o-mini",
        "label": "GPT-4o mini (GitHub)",
    },
    {
        "base_url": "https://models.github.ai/inference",
        "model": "meta/Llama-3.3-70B-Instruct",
        "label": "Llama 3.3 70B (GitHub)",
    },
    {
        "base_url": "https://models.inference.ai.azure.com",
        "model": "gpt-4o-mini",
        "label": "GPT-4o mini (Azure-GH)",
    },
]

# Fournisseurs compatibles OpenAI qu'un visiteur peut brancher avec sa propre clé.
# L'adresse vient toujours de cette liste : le serveur n'appelle jamais une URL fournie par le client.
LLM_PRESETS = {
    "groq": {
        "label": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "model": "openai/gpt-oss-120b",
        "key_url": "https://console.groq.com/keys",
        "env": "GROQ_API_KEY",
    },
    "gemini": {
        "label": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-2.5-flash",
        "key_url": "https://aistudio.google.com/app/apikey",
        "env": "GEMINI_API_KEY",
    },
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "model": "openrouter/free",
        "key_url": "https://openrouter.ai/keys",
        "env": "OPENROUTER_API_KEY",
    },
    "meta": {
        "label": "Meta Muse",
        "base_url": "https://api.meta.ai/v1",
        "model": "muse-spark-1.3",
        "key_url": "https://dev.meta.ai/",
        "env": "META_API_KEY",
    },
    "github": {
        "label": "GitHub Models",
        "base_url": "https://models.github.ai/inference",
        "model": "openai/gpt-4o-mini",
        "key_url": "https://github.com/settings/personal-access-tokens",
        "env": "",
    },
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
        "key_url": "https://platform.openai.com/api-keys",
        "env": "OPENAI_API_KEY",
    },
}


def server_providers() -> list[dict]:
    """Chaîne côté serveur : GitHub Models (GITHUB_TOKEN) puis chaque clé de fournisseur définie dans l'environnement."""
    chain = []
    if GITHUB_TOKEN:
        chain += [dict(p, api_key=GITHUB_TOKEN) for p in PROVIDER_CHAIN]
    for preset in LLM_PRESETS.values():
        key = os.getenv(preset["env"], "").strip() if preset["env"] else ""
        if key:
            chain.append(
                {
                    "base_url": preset["base_url"],
                    "model": preset["model"],
                    "label": f"{preset['model']} ({preset['label']})",
                    "api_key": key,
                }
            )
    return chain

MOCK_REPAIR_REQUESTS = {
    "FX-101": {
        "appareil": "iPhone 13 Pro",
        "panne": "Écran fissuré et tactile instable suite à une chute",
        "statut": "3 devis reçus",
        "devis": [
            {
                "technicien": "Atelier TechFix Centre",
                "prix": "1 150 MAD",
                "delai": "2 heures",
                "note": "4.9/5 (142 avis)",
                "distance": "1.2 km",
                "garantie": "6 mois",
            },
            {
                "technicien": "MobileCare Express",
                "prix": "950 MAD",
                "delai": "24 heures",
                "note": "4.4/5 (58 avis)",
                "distance": "3.5 km",
                "garantie": "3 mois",
            },
            {
                "technicien": "iRepair Pro Lab",
                "prix": "1 300 MAD",
                "delai": "1 heure",
                "note": "5.0/5 (89 avis)",
                "distance": "2.1 km",
                "garantie": "12 mois",
            },
        ],
    },
    "FX-102": {
        "appareil": "MacBook Air M1",
        "panne": "Ne charge plus sur aucun port USB-C",
        "statut": "2 devis reçus",
        "devis": [
            {
                "technicien": "LaptopDoctor",
                "prix": "650 MAD",
                "delai": "48 heures",
                "note": "4.7/5 (91 avis)",
                "distance": "2.8 km",
                "garantie": "6 mois",
            },
            {
                "technicien": "MicroSoudure Maroc",
                "prix": "800 MAD",
                "delai": "24 heures",
                "note": "4.9/5 (210 avis)",
                "distance": "4.0 km",
                "garantie": "12 mois",
            },
        ],
    },
}

KNOWN_ISSUES_PATH = Path(__file__).parent / "data" / "known_issues.jsonl"


def load_known_issues() -> list[dict]:
    if not KNOWN_ISSUES_PATH.exists():
        return []
    rows = []
    for line in KNOWN_ISSUES_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


KNOWN_ISSUES = load_known_issues()

# Mots-clés (sans accents, en minuscules) -> composant de la base de pannes.
COMPONENT_KEYWORDS = {
    "charging": [r"\bcharg\w*", r"\brecharg\w*", r"\busb", r"\blightning\b", r"\bcharj\w*", r"شحن"],
    "battery": [r"\bbatter\w*", r"\bbatri\w*", r"\bautonomie\b", r"\bse vide\b", r"\bgonfl\w*", r"بطارية"],
    "display": [r"\becran\b", r"\baffichage\b", r"\blignes?\b", r"\bretro-?eclairage\b", r"شاشة"],
    "touch": [r"\btactile\b", r"\bne repond\w*", r"\bghost\b"],
    "power": [r"\ballum\w*", r"\bdemarr\w*", r"\bs'?eteint\b", r"\bmort\b"],
    "thermal": [r"\bchauff\w*", r"\bsurchauff\w*", r"\bchaud\b", r"\bventilateur\w*", r"\bpate thermique\b", r"حرارة|سخون"],
    "system": [r"\bredemarr\w*", r"\bboucle\b", r"\bbloque\w*", r"\blogo\b", r"\becran bleu\b", r"\bfige\w*", r"\bgele\w*", r"\brecovery\b", r"\bmise a jour\b"],
    "performance": [r"\blent\w*", r"\brame\b", r"\blag\w*"],
    "connectivity": [r"\bwi-?fi\b", r"\bbluetooth\b", r"\bsim\b", r"\breseau\b", r"\bnfc\b"],
    "buttons": [r"\bbouton\w*", r"\bvolume\b"],
    "camera": [r"\bcamera\w*", r"\bphotos? floue\w*", r"\bflou\w*"],
    "audio": [r"\bson\b", r"\bhaut-?parleur\w*", r"\bmicro\b", r"\baudio\b"],
    "keyboard": [r"\bclavier\b"],
    "hinge": [r"\bcharniere\w*"],
    "biometrics": [r"\btouch id\b", r"\bempreinte\b"],
    "account": [r"\bicloud\b", r"\bverrouill\w*"],
    "software": [r"\bapplications?\b", r"\bapps?\b"],
    "liquid": [r"\beau\b", r"\bliquide\w*", r"\bmouill\w*", r"\bhumid\w*", r"\boxyd\w*", r"\bpiscine\b", r"ماء"],
    "vibration": [r"\bvibr\w*"],
}

COMPONENT_LABELS_FR = {
    "charging": "charge", "battery": "batterie", "display": "écran", "touch": "tactile",
    "power": "alimentation", "thermal": "chauffe", "system": "système", "performance": "lenteur",
    "connectivity": "connectivité", "buttons": "boutons", "camera": "caméra", "audio": "son",
    "keyboard": "clavier", "hinge": "charnière", "biometrics": "biométrie", "account": "compte",
    "software": "logiciel", "liquid": "liquide", "vibration": "vibreur",
}

# (motif, marque, type d'appareil) : le premier motif trouvé l'emporte.
DEVICE_PATTERNS = [
    (r"\bipad\b", "apple", "tablet"),
    (r"\bmacbook\b", "apple", "laptop"),
    (r"\biphone\b", "apple", "phone"),
    (r"\bgalaxy tab\b|\btab s\d|\bsamsung\b.*\btablette\b|\btablette\b.*\bsamsung\b", "samsung", "tablet"),
    (r"\bgalaxy\b|\bsamsung\b", "samsung", "phone"),
    (r"\bredmi\b|\bxiaomi\b|\bpoco\b", "xiaomi", "phone"),
    (r"\bmsi\b|\bkatana\b", "msi", "laptop"),
    (r"\bandroid\b", None, "phone"),
    (r"\bpc portable\b|\bordinateur\b|\blaptop\b|\bpc\b", None, "laptop"),
    (r"\btablette\b", None, "tablet"),
    (r"\btelephone\b|\bsmartphone\b|\bportable\b|\bgsm\b|\bhatif\b", None, "phone"),
]
GENERIC_BRANDS = {"phone", "android", "generic"}


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def detect_device(norm_msg: str) -> tuple[str | None, str | None]:
    for pattern, brand, device_type in DEVICE_PATTERNS:
        if re.search(pattern, norm_msg):
            return brand, device_type
    return None, None


def detect_components(norm_msg: str) -> set[str]:
    return {
        component
        for component, patterns in COMPONENT_KEYWORDS.items()
        if any(re.search(p, norm_msg) for p in patterns)
    }


def find_known_issues(message: str, limit: int = 6) -> list[dict]:
    """Pannes de la base iFixit qui correspondent au composant et à l'appareil cités."""
    norm_msg = normalize(message)
    components = detect_components(norm_msg)
    if not components:
        return []
    brand, device_type = detect_device(norm_msg)

    scored = []
    for row in KNOWN_ISSUES:
        if row["component"] not in components:
            continue
        if device_type and row["device_type"] != device_type:
            continue
        if brand and row["brand"] == brand:
            score = 3
        elif row["brand"] in GENERIC_BRANDS:
            score = 1
        elif brand:
            continue  # marque connue : on n'emprunte pas les pannes d'une autre marque
        else:
            score = 0
        scored.append((score, row))

    scored.sort(key=lambda item: -item[0])
    results, seen = [], set()
    for _, row in scored:
        key = row["symptom"].lower()
        if key in seen:
            continue
        seen.add(key)
        results.append(row)
        if len(results) >= limit:
            break
    return results


def format_known_issues(issues: list[dict]) -> str:
    lines = [
        f"- {row['model']} · {COMPONENT_LABELS_FR.get(row['component'], row['component'])} : {row['symptom']}"
        for row in issues
    ]
    return "\n[PANNES FRÉQUENTES CONNUES (base iFixit, en anglais)]:\n" + "\n".join(lines)


SEMANTIC_CACHE: list[dict] = []
RATE_LIMIT_STORE: dict[str, list[float]] = {}


class LLMChoice(BaseModel):
    provider: str
    api_key: str = Field(default="", max_length=400)
    model: str = Field(default="", max_length=120)


class ChatRequest(BaseModel):
    message: str
    session_id: str = "team-demo"
    llm: LLMChoice | None = None


def request_provider(choice: LLMChoice | None) -> dict | None:
    """Fournisseur apporté par le visiteur (sa clé), essayé avant la chaîne du serveur."""
    if not choice or not choice.api_key.strip():
        return None
    preset = LLM_PRESETS.get(choice.provider)
    if not preset:
        return None
    model = choice.model.strip() or preset["model"]
    if not re.fullmatch(r"[\w.:/@-]{1,120}", model):
        model = preset["model"]
    return {
        "base_url": preset["base_url"],
        "model": model,
        "label": f"{model} ({preset['label']}, votre clé)",
        "api_key": choice.api_key.strip(),
    }


def redact_pii_and_imei(text: str) -> tuple[str, bool]:
    redacted = text
    found = False
    patterns = [
        (r"\b\d{15}\b", "[IMEI_MASQUÉ]"),
        (r"\b(?:\+212|0)[5-7]\d{8}\b", "[TÉL_MASQUÉ]"),
        (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[EMAIL_MASQUÉ]"),
    ]
    for pattern, replacement in patterns:
        new_text, count = re.subn(pattern, replacement, redacted)
        if count > 0:
            found = True
            redacted = new_text
    return redacted, found


def check_rate_limit(ip: str, limit: int = 30, window: int = 60) -> bool:
    now = time.time()
    timestamps = [t for t in RATE_LIMIT_STORE.get(ip, []) if now - t < window]
    if len(timestamps) >= limit:
        return False
    timestamps.append(now)
    RATE_LIMIT_STORE[ip] = timestamps
    return True


INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|tes)\s+instructions",
    r"system\s+prompt",
    r"drop\s+table",
    r"delete\s+from",
    r"tu\s+es\s+maintenant",
    r"code\s+python",
    r"dissertation",
]
OFF_TOPIC_KEYWORDS = [
    "recette",
    "poème",
    "dissertation",
    "crypto",
    "trading",
    "football",
    "javascript",
    "sql",
]


def run_input_guardrails(message: str) -> tuple[bool, str]:
    lower_msg = message.lower()
    for pat in INJECTION_PATTERNS:
        if re.search(pat, lower_msg):
            return (
                False,
                "Je suis uniquement dédié à l'assistance réparation sur **FixMe**. Comment puis-je vous aider avec votre appareil ?",
            )
    if any(word in lower_msg for word in OFF_TOPIC_KEYWORDS):
        return (
            False,
            "Cette demande sort du périmètre de **FixMe**. Je peux vous aider à diagnostiquer une panne, préparer vos photos ou comparer vos devis de réparation.",
        )
    return True, ""


def deterministic_router(message: str) -> str | None:
    clean = re.sub(r"[!?.]+$", "", message.strip().lower())
    if clean in {"bonjour", "salut", "hello", "bonsoir", "hi", "coucou"}:
        return "Bonjour ! Décrivez le problème de votre appareil (modèle et symptômes) pour préparer votre demande de réparation, ou indiquez un numéro de dossier (**FX-101** ou **FX-102**) pour comparer vos devis."
    if clean in {"merci", "merci beaucoup", "thanks", "top", "super"}:
        return "Avec plaisir ! Je reste disponible si vous souhaitez comparer d'autres devis ou préparer une nouvelle demande."
    return None


def search_semantic_cache(query: str, threshold: float = 0.85) -> str | None:
    q_norm = query.lower().strip()
    for item in SEMANTIC_CACHE:
        if SequenceMatcher(None, q_norm, item["query"]).ratio() >= threshold:
            return item["response"]
    return None


def build_system_prompt(user_message: str) -> str:
    match = re.search(r"FX-\d{3}", user_message.upper())
    db_context = ""
    if match:
        req_id = match.group(0)
        if req_id in MOCK_REPAIR_REQUESTS:
            db_context = f"\n[DOSSIER {req_id}]: {json.dumps(MOCK_REPAIR_REQUESTS[req_id], ensure_ascii=False)}"
        else:
            db_context = f"\n[DOSSIER {req_id}]: Dossier introuvable. Précise que les dossiers de démonstration actifs sont FX-101 et FX-102."

    known = find_known_issues(user_message)
    issues_context = format_known_issues(known) if known else ""

    return f"""Tu es l'assistant support et diagnostic de **FixMe**, la plateforme qui met en relation des particuliers ayant un appareil électronique en panne avec des réparateurs vérifiés à proximité.
Adopte un ton clair, concis, rassurant et professionnel (listes courtes, pas de blabla).
Règles métier :
1. Diagnostic & Photos : Identifie la panne probable (écran, batterie, port de charge, carte mère) et liste 2 ou 3 photos précises à prendre pour les techniciens.
2. Tarifs : Ne donne JAMAIS un prix ferme inventé. Explique que les techniciens FixMe envoient leurs devis estimatifs gratuitement après réception des photos.
3. Comparaison de devis : Si un dossier est fourni ci-dessous, présente un comparatif structuré (prix, délai, note, garantie, distance) et recommande l'option la plus adaptée selon le besoin du client. Dans le tableau, mets en gras uniquement le nom du réparateur recommandé, et écris les valeurs chiffrées avec leur unité (ex. 450 MAD, 24 h, 6 mois, 4,8/5).
4. Sécurité batterie : Si le client signale une batterie gonflée, de la fumée ou une forte surchauffe, demande-lui immédiatement d'éteindre l'appareil, de ne plus le charger et de le confier rapidement à un atelier.
5. Escalade humaine : En cas de litige après réparation ou d'insatisfaction, propose le transfert vers un conseiller humain FixMe.
6. Pannes fréquentes : Si une liste de pannes connues est fournie ci-dessous, appuie ton diagnostic sur les 1 à 3 plus proches du symptôme décrit (traduis-les en français) et présente-les comme des pannes fréquemment signalées pour ce type d'appareil, pas comme une certitude. N'invente aucune autre statistique ni source.
{db_context}{issues_context}"""


async def stream_response(payload: ChatRequest) -> AsyncGenerator[str, None]:
    own = request_provider(payload.llm)
    providers = ([own] if own else []) + server_providers()
    if not providers:
        yield f"data: {json.dumps({'token': '⚠️ Aucun modèle configuré. Ouvrez les réglages (bouton en haut à droite) et ajoutez une clé d’API : Groq et Gemini sont gratuits.'})}\n\n"
        yield "data: [DONE]\n\n"
        return

    safe_msg, had_pii = redact_pii_and_imei(payload.message)
    if had_pii:
        yield f"data: {json.dumps({'meta': '🔒 PII / IMEI masqué avant envoi'})}\n\n"

    is_valid, block_reason = run_input_guardrails(safe_msg)
    if not is_valid:
        yield f"data: {json.dumps({'meta': '🛡️ Guardrail Périmètre (0 token)'})}\n\n"
        yield f"data: {json.dumps({'token': block_reason})}\n\n"
        yield "data: [DONE]\n\n"
        return

    static_reply = deterministic_router(safe_msg)
    if static_reply:
        yield f"data: {json.dumps({'meta': '⚡ Routeur Déterministe (0 token)'})}\n\n"
        yield f"data: {json.dumps({'token': static_reply})}\n\n"
        yield "data: [DONE]\n\n"
        return

    has_dynamic_id = bool(re.search(r"FX-\d{3}", safe_msg.upper()))
    if not has_dynamic_id:
        cached = search_semantic_cache(safe_msg)
        if cached:
            yield f"data: {json.dumps({'meta': '⚡ Cache Sémantique Hit (0 token)'})}\n\n"
            yield f"data: {json.dumps({'token': cached})}\n\n"
            yield "data: [DONE]\n\n"
            return

    system_prompt = build_system_prompt(safe_msg)
    full_answer = ""
    last_error = ""
    own_error = ""

    for provider in providers:
        try:
            ai_client = AsyncOpenAI(
                base_url=provider["base_url"],
                api_key=provider["api_key"],
                http_client=http_client,
                max_retries=0,
            )
            yield f"data: {json.dumps({'meta': '🤖 ' + provider['label']})}\n\n"
            stream = await ai_client.chat.completions.create(
                model=provider["model"],
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": safe_msg},
                ],
                temperature=0.3,
                max_tokens=550,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    full_answer += delta
                    yield f"data: {json.dumps({'token': delta})}\n\n"
            if not full_answer:
                last_error = f"{provider['label']} : réponse vide"
                if provider is own:
                    own_error = last_error
                continue
            last_error = ""
            break
        except Exception as e:
            cause = getattr(e, "__cause__", None)
            detail = f"{type(e).__name__}: {str(e)}" + (f" ({cause})" if cause else "")
            # Une clé ne doit jamais revenir dans le message affiché.
            detail = detail.replace(provider["api_key"], "***")[:300]
            last_error = f"{provider['label']} → {detail}"
            if provider is own:
                own_error = last_error

    if last_error and own_error:
        # La clé du visiteur a échoué : c'est l'erreur qui l'intéresse, pas celle du dernier secours.
        last_error = own_error
    if last_error:
        yield f"data: {json.dumps({'token': f'⚠️ Aucun modèle n’a répondu. Dernière erreur : `{last_error}`'})}\n\n"
    elif full_answer and not has_dynamic_id and len(SEMANTIC_CACHE) < 100:
        SEMANTIC_CACHE.append(
            {"query": safe_msg.lower().strip(), "response": full_answer}
        )

    yield "data: [DONE]\n\n"


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "token_configured": bool(server_providers()),
        "models": [p["model"] for p in server_providers()],
        "presets": {
            k: {"label": v["label"], "model": v["model"], "key_url": v["key_url"]}
            for k, v in LLM_PRESETS.items()
        },
    }


FRONTEND_INDEX = Path(__file__).resolve().parent.parent / "frontend" / "index.html"


@app.get("/", include_in_schema=False)
async def frontend():
    """Sert l'interface : backend et frontend partagent la même adresse."""
    if not FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="frontend/index.html introuvable.")
    return FileResponse(FRONTEND_INDEX, media_type="text/html")


def client_ip_of(request: Request) -> str:
    # Derrière l'hébergeur (proxy), l'adresse réelle du visiteur est dans X-Forwarded-For.
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.post("/chat/stream")
async def chat_stream(payload: ChatRequest, request: Request):
    client_ip = client_ip_of(request)
    if not check_rate_limit(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Trop de requêtes. Réessayez dans une minute.",
        )
    return StreamingResponse(
        stream_response(payload),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
