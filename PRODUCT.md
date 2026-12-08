# Product

<!-- impeccable:product-schema 1 -->

Mis à jour : [2026-12-08]

## Platform

web

## Users

Public principal de cette démo : un jury, des investisseurs ou des recruteurs à qui l'on présente FixMe et son architecture IA. Ils regardent une démonstration en direct (souvent projetée ou partagée à l'écran) et doivent comprendre en quelques minutes le produit et la manière dont l'assistant traite chaque message.

Utilisateur final mis en scène dans la démo : un particulier au Maroc dont l'appareil électronique (smartphone, ordinateur portable) est en panne, qui veut un diagnostic, savoir quelles photos envoyer et comparer les devis reçus.

## Product Purpose

FixMe met en relation des particuliers ayant un appareil en panne avec des réparateurs vérifiés à proximité. L'assistant aide à diagnostiquer la panne, prépare les photos à envoyer aux techniciens et compare les devis reçus (prix, délai, note, garantie, distance). La démo réussit si le jury voit à la fois un service utile et une architecture IA sobre et maîtrisée.

## Positioning

L'assistant ne passe au modèle de langage qu'en dernier recours : masquage des données personnelles (IMEI, téléphone, email), filtre de périmètre, réponses fixes, cache, puis chaîne de modèles avec repli. Chaque réponse indique l'étape qui l'a produite (« badges architecture »), ce qui rend le coût et la sécurité visibles.

## Operating Context

- Démo en direct : dossiers fictifs FX-101 (iPhone 13 Pro, écran) et FX-102 (MacBook Air M1, charge USB-C) cliquables, trois scénarios de test rapide (sécurité batterie + masquage IMEI, FAQ/cache, tentative hors sujet).
- Backend FastAPI local (`backend/app.py`) en flux SSE ; frontend en une seule page statique (`frontend/index.html`).
- Prix en MAD, marché marocain.

## Capabilities and Constraints

- Frontend : HTML statique, Tailwind via CDN, `marked` pour le Markdown ; pas d'outil de build.
- Langues : français et arabe/darija. Les messages en arabe doivent s'afficher correctement (droite à gauche). Une traduction complète de l'interface en arabe n'est pas encore décidée.
- Ne jamais afficher de prix ferme inventé : les devis viennent des techniciens.
- Undecided : logo, nom de domaine, mentions légales.

## Brand Commitments

Seul le nom **FixMe** est imposé. Aucun logo, couleur ou police n'existe encore.

## Evidence on Hand

Uniquement les données de démonstration de `backend/app.py` (dossiers FX-101 et FX-102, réparateurs et avis fictifs). Aucun témoignage, client, chiffre d'usage ou partenaire réel : ne pas en inventer.

## Product Principles

1. Utile d'abord : diagnostic, photos et comparaison de devis passent avant la démonstration technique.
2. Architecture visible mais discrète : les badges expliquent sans encombrer.
3. Confiance : données personnelles masquées, pas de prix inventé, escalade vers un humain.
4. Lisible à distance : la démo est souvent projetée.

## Accessibility & Inclusion

Prise en charge du texte arabe (sens de lecture droite à gauche) en plus du français.
