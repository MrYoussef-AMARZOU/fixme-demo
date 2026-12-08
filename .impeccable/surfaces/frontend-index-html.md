---
version: 1
slug: "frontend-index-html"
primary_target: "frontend/index.html"
related_targets: []
---

# Surface: frontend/index.html — assistant FixMe (démo)

Mode : Operate. Public : jury / investisseurs qui regardent une démo projetée ; utilisateur mis en scène : particulier marocain avec un appareil en panne. Tâche : diagnostiquer, comparer les devis des dossiers FX-101/FX-102, montrer quelle étape du pipeline a répondu. Contraintes : HTML statique + Tailwind CDN + marked, garder tout le comportement JS (flux SSE, quickSend, case Étapes, barre de config, erreurs 429), texte arabe affiché en RTL.

## Direction contract

THESIS: Chaque message est un colis trié : la réponse porte le tampon du guichet qui l'a traitée. Refuse le chat SaaS bleu sur cartes blanches arrondies.
OWN-WORLD: Bandeau de tri jaune #F2C230 filet encre 3px ; encre #1C2433 ; papier bordereau #FAFAF9 sur fond kraft #C9AE86 (le papier d'emballage des colis au guichet) ; vermillon #C2361F réservé aux tampons (assombri pour 5,2:1 sur papier) [2026-12-08] ; bleu carbone #2D4FA3 pour les messages du client. Cadres encre 2px à angles vifs, pointillés de détachement, Barlow Condensed capitales espacées pour libellés et numéros, Noto Sans (+ Noto Sans Arabic) pour le texte. Aucun arrondi, aucune ombre.
STORY: Le jury comprend que FixMe compare des devis réels et que chaque réponse passe des étapes peu coûteuses avant le modèle ; il clique un dossier ou un scénario et voit le tampon et la ligne de suivi s'allumer.
FIRST VIEWPORT: Bandeau jaune 64px (FixMe + « Assistant réparation » à gauche, case Étapes et réglage à droite). Grille 400px | reste. Gauche : bordereaux FX-101/FX-102 (numéro 26px, étiquette devis inversée), puis 3 scénarios. Droite : panneau chat encadré, ligne de suivi à 5 guichets en tête (Masquage, Périmètre, Routeur, Cache, Modèle ; le guichet actif inversé encre/jaune), messages, saisie pleine largeur avec bouton Envoyer encre/jaune — action principale.
FORM: Bordereau d'expédition, position 4 de la liste ordonnée ; seed:e49fb372be3bfe89. Mouvement signature : le tampon vermillon incliné -2° qui se pose sur chaque réponse, synchronisé avec la ligne de suivi. Raises : colonnes de devis fixes et alignées (tableau à palettes) ; chiffres tabulaires serrés à droite (jaquette) ; tampons à trois valeurs (rail central).
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
