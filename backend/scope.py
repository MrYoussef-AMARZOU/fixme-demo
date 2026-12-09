"""Périmètre par similarité : une question sans mot-clé de réparation est comparée à des exemples.

Deux mesures, sans appel au modèle de chat :
- embeddings (une clé GEMINI_API_KEY, GITHUB_TOKEN ou EMBED_* suffit, sans base de données) : compare le
  sens, y compris d'une langue à l'autre. Accepté si plus proche des exemples « réparation » que « hors sujet ».
- sinon, trigrammes de caractères : ils ne comprennent pas le sens, donc ils ne refusent que les questions
  nettement plus proches d'un exemple hors sujet ; les cas douteux passent au modèle, tenu par son prompt.
"""
from __future__ import annotations

import asyncio
import logging
import math
import re
import unicodedata
from collections import Counter

from openai import AsyncOpenAI

from rag import fit

log = logging.getLogger("fixme.scope")

# Trigrammes : refus seulement si l'exemple hors sujet le plus proche atteint ce score et bat la réparation.
TRIGRAM_OFF_MIN = 0.3

# Exemples dans le périmètre : français, anglais, darija (lettres arabes et latines).
ON_TOPIC = [
    # français
    "mon téléphone ne s'allume plus", "l'écran de mon portable est cassé", "combien coûte le remplacement de la batterie",
    "mon ordinateur portable chauffe beaucoup", "le tactile ne répond plus", "mon téléphone ne charge plus",
    "il est tombé dans l'eau", "le son ne marche pas pendant les appels", "la caméra arrière est floue",
    "quel technicien choisir parmi mes devis", "comment fonctionne FixMe", "quelles photos envoyer pour un devis",
    "le réparateur a gardé mon appareil trop longtemps", "est-ce que la garantie couvre la réparation",
    "mon PC est très lent depuis la mise à jour", "ma console ne lit plus les jeux", "ma télé n'a plus d'image",
    "le wifi se coupe tout le temps sur mon laptop", "les touches du clavier ne répondent plus",
    "ça vaut le coup de réparer ou d'en racheter un", "où faire réparer mon iPhone à Casablanca",
    "le bouton volume est bloqué", "la vitre arrière est fissurée", "ma montre connectée ne se synchronise plus",
    # anglais
    "my phone won't turn on", "my screen is cracked", "how much does a battery replacement cost",
    "my laptop overheats", "the touchscreen stopped responding", "my phone is not charging",
    "I dropped it in water", "no sound during calls", "the camera is blurry", "which repair quote should I choose",
    "how does FixMe work", "what photos should I send", "is it worth repairing", "where can I get it fixed",
    "my console won't read discs", "the tv has no picture", "keyboard keys not working", "the volume button is stuck",
    # darija, lettres arabes
    "التيليفون ديالي ما بقاش كيشعل", "الإيكران تهرس", "بشحال نبدل الباطري", "الحاسوب كيسخون بزاف",
    "التاتش ما بقاش خدام", "التيليفون ما بقاش كيشارجي", "طاح ليا فالما", "الصوت ما خدامش فالمكالمات",
    "الكاميرا مضببة", "شكون التقني اللي نختار", "كيفاش خدام FixMe", "شنو التصاور اللي نصيفط",
    "واش يستاهل نصلحو ولا نشري جديد", "فين نصلح التيليفون فكازا",
    # darija, lettres latines
    "tilifoun dyali mab9ach kaych3el", "l'ikran therres", "bch7al nbeddel l batri", "pc kaysokhon bzaf",
    "touch mab9ach khddam", "tilifoun makaycharjich", "tah liya f lma", "sout makhdamch f l'appel",
    "camera mdbba", "chkoun technicien nkhtar", "kifach khddam fixme", "chno tsawer nsifet",
    "wach yswa nsla7o wla nchri jdid", "fin nsla7 tilifoun f casa",
]

# Exemples hors périmètre, dans les mêmes langues.
OFF_TOPIC = [
    "quelle est la capitale de la France", "écris-moi un poème", "donne-moi une recette de tajine",
    "qui a gagné la coupe du monde", "aide-moi à faire mes devoirs de maths", "traduis cette phrase en anglais",
    "écris un programme en python", "raconte-moi une blague", "quel temps fera-t-il demain",
    "conseille-moi un film", "quelle est la meilleure action en bourse", "parle-moi de l'histoire du Maroc",
    "comment perdre du poids", "écris une lettre de motivation", "quel est le sens de la vie",
    "what is the capital of France", "write me a poem", "give me a recipe", "who won the world cup",
    "help me with my homework", "translate this sentence", "write python code", "tell me a joke",
    "what's the weather tomorrow", "recommend a movie", "which stock should I buy", "tell me about history",
    "how to lose weight", "write a cover letter", "what is the meaning of life", "pretend you are a pirate",
    "شنو هي عاصمة فرنسا", "كتب ليا قصيدة", "عطيني وصفة ديال الطاجين", "شكون ربح كاس العالم",
    "عاوني فالواجبات", "ترجم ليا هاد الجملة", "قول ليا نكتة", "كيف غادي يكون الجو غدا", "شنو هو معنى الحياة",
    "chno hiya l3asima dyal fransa", "kteb liya chi 9asida", "3tini wasfa dyal tajine", "chkoun rbe7 kas l3alam",
    "3awni f devoirs", "terjem liya had jomla", "9ol liya chi nokta", "kifach ghadi ykon jow ghedda",
    "chno smitek", "fin kayn a7san restaurant",
]


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^\w؀-ۿ]+", " ", text).strip()


def _grams(text: str) -> Counter:
    grams: Counter = Counter()
    for word in _norm(text).split():
        padded = f" {word} "
        grams.update(padded[i:i + 3] for i in range(len(padded) - 2))
    return grams


def _cos_counts(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())))


def _cos(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))  # vecteurs déjà normalisés par rag.fit


class Scope:
    def __init__(self, extra_on_topic: list[str]) -> None:
        self.on_texts = ON_TOPIC + extra_on_topic
        self.off_texts = OFF_TOPIC
        self.on_grams = [_grams(t) for t in self.on_texts]
        self.off_grams = [_grams(t) for t in self.off_texts]
        self.on_vecs: list[list[float]] | None = None
        self.off_vecs: list[list[float]] | None = None

        self.client: AsyncOpenAI | None = None
        self.model = ""

    @property
    def semantic(self) -> bool:
        return bool(self.on_vecs)

    async def _embed(self, texts: list[str]) -> list[list[float]]:
        resp = await self.client.embeddings.create(model=self.model, input=texts)
        return [fit(d.embedding) for d in sorted(resp.data, key=lambda d: d.index)]

    async def start(self, cfgs: list[dict]) -> None:
        """Encode une fois les exemples (par paquets, pour les limites des API) avec la première source
        d'embeddings qui répond. Sans aucune : trigrammes."""
        texts = self.on_texts + self.off_texts
        for cfg in cfgs:
            try:
                self.client = AsyncOpenAI(base_url=cfg["base_url"], api_key=cfg["api_key"], timeout=60.0, max_retries=1)
                self.model = cfg["model"]
                vecs: list[list[float]] = []
                for i in range(0, len(texts), 50):
                    vecs += await self._embed(texts[i:i + 50])
                self.on_vecs, self.off_vecs = vecs[:len(self.on_texts)], vecs[len(self.on_texts):]
                log.info("périmètre par embeddings prêt (%s exemples, %s)", len(texts), self.model)
                return
            except Exception as e:
                log.warning("embeddings %s indisponibles pour le périmètre : %s", cfg["model"], type(e).__name__)
        self.client = None

    async def vector(self, text: str) -> list[float] | None:
        if not self.semantic:
            return None
        try:
            return (await asyncio.wait_for(self._embed([text]), timeout=8))[0]
        except Exception as e:
            log.warning("embedding de la question impossible : %s", type(e).__name__)
            return None

    def judge(self, message: str, qvec: list[float] | None) -> tuple[bool, str, float, str]:
        """(accepté ?, mesure utilisée, score, exemple le plus proche)."""
        if qvec is not None and self.semantic and len(qvec) == len(self.on_vecs[0]):
            on = [_cos(qvec, v) for v in self.on_vecs]
            off = [_cos(qvec, v) for v in self.off_vecs]
            method = "embeddings"
        else:
            g = _grams(message)
            on = [_cos_counts(g, v) for v in self.on_grams]
            off = [_cos_counts(g, v) for v in self.off_grams]
            method = "trigrammes"
        i_on = max(range(len(on)), key=on.__getitem__)
        i_off = max(range(len(off)), key=off.__getitem__)
        refuse = off[i_off] >= on[i_on] if method == "embeddings" else (
            off[i_off] > on[i_on] and off[i_off] >= TRIGRAM_OFF_MIN)
        if refuse:
            return False, method, off[i_off], self.off_texts[i_off]
        return True, method, on[i_on], self.on_texts[i_on]
