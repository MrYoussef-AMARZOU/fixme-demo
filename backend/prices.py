"""Prix de réparation observés au Maroc (MAD) pour le chatbot FixMe.

Source : backend/data/repair_prices.jsonl (généré par scripts/import_prices.py depuis le relevé
public des boutiques : OFON, screen.ma, reparationpc.ma, SOSPhone…). Recherche structurée,
sans token ni base : composant, marque, modèle et type d'appareil filtrent les lignes.
"""
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

PRICES_PATH = Path(__file__).parent / "data" / "repair_prices.jsonl"
# Corrections relevées à la main sur les pages des boutiques (non écrasées par import_prices.py).
MANUAL_PATH = Path(__file__).parent / "data" / "repair_prices_manual.jsonl"

# Composants détectés par app.py -> composants du relevé de prix.
PRICE_COMPONENTS = {
    "display": {"screen", "screen_part", "screen_battery"},
    "touch": {"screen", "screen_part"},
    "battery": {"battery", "screen_battery"},
    "charging": {"charging_port", "charger"},
    "camera": {"camera", "camera_rear", "camera_front", "buttons_camera"},
    "audio": {"speaker", "microphone", "speaker_mic"},
    "keyboard": {"keyboard"},
    "biometrics": {"face_id", "button/fingerprint/flex"},
    "buttons": {"buttons_camera", "button/fingerprint/flex"},
    "power": {"motherboard", "diagnostic", "general_repair"},
    "liquid": {"diagnostic", "motherboard", "general_repair"},
    "thermal": {"thermal_paste_cleaning"},
    "system": {"windows_install", "antivirus_optimization"},
    "performance": {"ssd_install", "ssd_ram_upgrade", "thermal_paste_cleaning"},
    "software": {"windows_install", "antivirus_optimization"},
}
# Pièces que seul le relevé de prix distingue.
EXTRA_PATTERNS = {
    "back_glass": r"\bvitre arriere\b|\bdos\b|\barriere\b",
    "chassis": r"\bcoque\b|\bchassis\b|\bcadre\b",
    "motherboard": r"\bcarte mere\b",
    "data_recovery": r"\brecuper\w*\b.*\bdonnees\b|\bdonnees\b.*\brecuper\w*\b",
    "windows_install": r"\bwindows\b|\bformat\w*\b",
    "ssd_ram_upgrade": r"\bssd\b|\bram\b|\bmemoire\b",
    "thermal_paste_cleaning": r"\bpate thermique\b|\bnettoyage\b",
    "face_id": r"\bface ?id\b",
}
PRICE_INTENT = r"\bprix\b|\bcombien\b|\btarifs?\b|\bcout\w*\b|\bcoute\w*\b|\bdevis\b|\bmad\b|\bdh\b|\bdirhams?\b|بشحال|ثمن|تمن"

BRAND_PATTERNS = [
    (r"\biphone\b|\bipad\b|\bmacbook\b|\bapple\b", "apple"),
    (r"\bsamsung\b|\bgalaxy\b", "samsung"),
    (r"\bxiaomi\b|\bredmi\b|\bpoco\b", "xiaomi"),
    (r"\bhuawei\b", "huawei"), (r"\boppo\b", "oppo"), (r"\binfinix\b", "infinix"),
    (r"\bone ?plus\b", "oneplus"), (r"\brealme\b", "realme"), (r"\bnokia\b", "nokia"),
    (r"\bhonor\b", "honor"), (r"\btecno\b", "tecno"), (r"\bvivo\b", "vivo"),
    (r"\bpixel\b|\bgoogle\b", "google"), (r"\bitel\b", "itel"),
]

COMPONENT_FR = {
    "screen": "écran", "screen_part": "écran", "screen_battery": "écran + batterie",
    "battery": "batterie", "charging_port": "connecteur de charge", "charger": "chargeur",
    "camera": "caméra", "camera_rear": "caméra arrière", "camera_front": "caméra avant",
    "buttons_camera": "boutons / caméra", "speaker": "haut-parleur", "microphone": "micro",
    "speaker_mic": "haut-parleur / micro", "keyboard": "clavier", "face_id": "Face ID",
    "button/fingerprint/flex": "bouton / empreinte", "motherboard": "carte mère",
    "diagnostic": "diagnostic", "general_repair": "réparation générale",
    "thermal_paste_cleaning": "nettoyage + pâte thermique", "windows_install": "installation Windows",
    "antivirus_optimization": "optimisation / antivirus", "ssd_install": "installation SSD",
    "ssd_ram_upgrade": "ajout SSD / RAM", "back_glass": "vitre arrière", "chassis": "châssis",
    "data_recovery": "récupération de données",
}


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def row_brand(brand: str) -> str | None:
    """Marque d'une ligne ; None quand la ligne couvre plusieurs marques (« all », « iPhone/Samsung »…)."""
    low = brand.lower()
    if low.startswith("android"):
        return "android"  # toutes marques sauf Apple
    named = {b for pattern, b in BRAND_PATTERNS if re.search(pattern, low)}
    return named.pop() if len(named) == 1 else None


def detect_brand(norm_msg: str) -> str | None:
    for pattern, brand in BRAND_PATTERNS:
        if re.search(pattern, norm_msg):
            return brand
    return None


def city_fr(city: str | None) -> str:
    if not city or city.startswith("Morocco"):
        return "en ligne, Maroc" if city and "online" in city else "Maroc"
    return city.split(" (")[0]


def nature(row: dict) -> str:
    kind = (row.get("price_type") or "") + " " + (row.get("price_includes") or "")
    if "part" in kind and "labor" not in kind:
        return "pièce seule, sans main-d'œuvre"
    if "labor_only" in kind:
        return "main-d'œuvre seule"
    if "official" in kind:
        return "service officiel"
    return "réparation"


def is_from(row: dict) -> bool:
    kind = (row.get("price_type") or "") + " " + (row.get("price_includes") or "")
    return "from" in kind or (row.get("price_max_mad") is None and row.get("price_type") != "fixed")


class PriceBook:
    def __init__(self, paths: tuple[Path, ...] = (PRICES_PATH, MANUAL_PATH)) -> None:
        self.rows: list[dict] = []
        for path in paths:
            if not path.exists():
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    row["_brand"] = row_brand(row["brand"])
                    row["_model"] = normalize(row["model"]) if row.get("model") else None
                    self.rows.append(row)
        self.models = sorted({r["_model"] for r in self.rows if r["_model"]}, key=len, reverse=True)
        dates = sorted({r["collected_at"] for r in self.rows if r.get("collected_at")})
        self.date = dates[-1] if dates else ""

    def _models_in(self, norm_msg: str) -> set[str]:
        found: list[str] = []
        for model in self.models:  # du plus long au plus court : « iphone 12 pro max » avant « iphone 12 »
            if re.search(r"(?<!\w)" + re.escape(model) + r"(?!\w)", norm_msg) and not any(model in f for f in found):
                found.append(model)
        return set(found)

    def find(self, message: str, components: set[str], device_type: str | None, limit: int = 8) -> list[dict]:
        norm = normalize(message)
        # « Samsung A54 » / « Samsung S23 » -> nom du relevé « Galaxy A54 ».
        norm = re.sub(r"\bsamsung (?!galaxy)(?=[a-z]\d)", "galaxy ", norm)
        wanted = set().union(*(PRICE_COMPONENTS.get(c, set()) for c in components)) if components else set()
        wanted |= {comp for comp, pat in EXTRA_PATTERNS.items() if re.search(pat, norm)}
        models = self._models_in(norm)
        asks_price = bool(re.search(PRICE_INTENT, norm))
        if not wanted and not (asks_price and models):
            return []
        brand = detect_brand(norm)

        exact, general = [], []
        for row in self.rows:
            if wanted and row["component"] not in wanted:
                continue
            if device_type and row["device_type"] != device_type:
                continue
            if brand and row["_brand"] not in (brand, None) and not (row["_brand"] == "android" and brand != "apple"):
                continue
            if row["_model"] and row["_model"] in models:
                exact.append(row)
            elif models and row["_model"]:
                continue  # un autre modèle que celui demandé
            else:
                general.append(row)

        picked = [self._entry([r], exact=True) for r in exact]
        # Lignes sans modèle précis : on regroupe par boutique et pièce pour donner une fourchette.
        groups: dict[tuple, list[dict]] = defaultdict(list)
        for row in general:
            key = (row["shop"], row.get("city"), row["component"], row["_brand"] or row["brand"], nature(row))
            groups[key].append(row)
        ranked = sorted(groups.values(), key=lambda rows: (rows[0]["_brand"] != brand or brand is None, -len(rows)))
        picked += [self._entry(rows, exact=False) for rows in ranked]
        return picked[:limit]

    @staticmethod
    def _entry(rows: list[dict], exact: bool) -> dict:
        first = rows[0]
        lo = min(r["price_min_mad"] for r in rows)
        hi = max(max(r["price_min_mad"], r.get("price_max_mad") or 0) for r in rows)
        if len(rows) > 1:
            price = f"{lo}–{hi} MAD selon le modèle ({len(rows)} modèles)"
        elif is_from(first) or hi == lo:
            price = f"à partir de {lo} MAD" if is_from(first) else f"{lo} MAD"
        else:
            price = f"{lo}–{hi} MAD"
        brands = {r["brand"] for r in rows}
        label = first["model"] if exact and first.get("model") else (
            first["brand"] if len(brands) == 1 else (first["_brand"] or "toutes marques").capitalize())
        if label.lower() == "all":
            label = "toutes marques"
        return {
            "shop": first["shop"],
            "city": city_fr(first.get("city")),
            "label": label,
            "component": COMPONENT_FR.get(first["component"], first["component"]),
            "price": price,
            "nature": nature(first),
            "source_url": first.get("source_url"),
            "note": first.get("note") if exact else None,
        }

    def format(self, entries: list[dict]) -> str:
        lines = [f"- {e['shop']} ({e['city']}) · {e['label']} · {e['component']} : {e['price']} · {e['nature']}"
                 + (f" ({e['note']})" if e.get('note') else "") for e in entries]
        return (f"\n[PRIX OBSERVÉS AU MAROC (MAD, relevé public de boutiques du {self.date}, indicatifs, pas un devis)]:\n"
                + "\n".join(lines))
