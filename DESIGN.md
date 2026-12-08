---
name: FixMe
description: Assistant réparation FixMe, démo où chaque réponse porte le tampon du guichet qui l'a traitée.
colors:
  sort: "#F2C230"
  carbon: "#2D4FA3"
  stamp: "#C2361F"
  ink: "#1C2433"
  ink-soft: "#4A5262"
  ink-mute: "#6B7280"
  paper: "#FAFAF9"
  ground: "#C9AE86"
  rule: "#D3D7DD"
  best: "#FCEFC4"
  on-carbon: "#FFFFFF"
typography:
  display:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "0.02em"
  headline:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "26px"
    fontWeight: 700
    lineHeight: 1
    fontFeature: "tnum"
  title:
    fontFamily: "Noto Sans, Noto Sans Arabic, system-ui, sans-serif"
    fontSize: "17px"
    fontWeight: 600
  body:
    fontFamily: "Noto Sans, Noto Sans Arabic, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "14px"
    fontWeight: 600
    letterSpacing: "0.12em"
  label-station:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "15px"
    fontWeight: 600
    letterSpacing: "0.08em"
  label-action:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    letterSpacing: "0.1em"
rounded:
  none: "0px"
spacing:
  sm: "10px"
  md: "14px"
  lg: "20px"
  xl: "28px"
  gutter: "32px"
components:
  top-band:
    backgroundColor: "{colors.sort}"
    textColor: "{colors.ink}"
    height: "64px"
    padding: "0 32px"
  button-send:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sort}"
    typography: "{typography.label-action}"
    rounded: "{rounded.none}"
    padding: "0 30px"
  button-send-hover:
    backgroundColor: "{colors.carbon}"
    textColor: "{colors.on-carbon}"
  button-send-disabled:
    backgroundColor: "{colors.ink-mute}"
    textColor: "{colors.paper}"
  icon-button:
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    size: "38px"
  icon-button-hover:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sort}"
  slip:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "12px 14px"
  slip-tag:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sort}"
    typography: "{typography.label}"
    padding: "3px 8px"
  scenario:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "11px 14px"
  scenario-hover:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
  station:
    textColor: "{colors.ink-mute}"
    typography: "{typography.label-station}"
    padding: "9px 12px"
  station-passed:
    textColor: "{colors.ink}"
  station-active:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sort}"
  message-user:
    backgroundColor: "{colors.carbon}"
    textColor: "{colors.on-carbon}"
    rounded: "{rounded.none}"
    padding: "12px 16px"
  stamp:
    textColor: "{colors.stamp}"
    typography: "{typography.label}"
    padding: "2px 10px"
  input-message:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.none}"
    padding: "18px 20px"
---

# Design System: FixMe

Mis à jour : [2026-12-08]. Relevé sur le code livré (`frontend/index.html`), pas sur le plan initial.

## Overview

**Creative North Star: "Le Bureau de tri"**

FixMe se présente comme un bureau de tri postal. Chaque message est un colis qui passe d'un guichet à l'autre : masquage, périmètre, routeur, cache, modèle. La réponse repart avec le tampon du guichet qui l'a traitée. Le jury voit ainsi le service (diagnostic, comparaison de devis) et l'architecture (quelle étape a répondu, à quel coût) sans qu'un schéma technique soit nécessaire.

Le matériau est celui du bordereau d'expédition : papier presque blanc posé sur un fond kraft, le papier d'emballage des colis, cadres à l'encre de 2px à angles vifs, filets pointillés de détachement, numéros de dossier en capitales condensées et chiffres tabulaires. Le jaune de tri signale ce qui est en cours de traitement, l'encre porte la structure, le bleu carbone est la voix du client et le vermillon sert à marquer. La densité est celle d'un poste de travail lisible à distance : texte courant à 16px, aucun libellé sous 14px sur grand écran, une grille de 400px | reste.

La direction refuse le chat SaaS bleu sur cartes blanches arrondies. Le rendu reste plat : aucun arrondi, aucune ombre. La profondeur vient uniquement des cadres d'encre et des inversions encre/jaune.

**Key Characteristics:**
- Bandeau jaune de tri de 64px fermé par un filet d'encre de 3px.
- Cadres d'encre de 2px, angles vifs partout, pointillés de 1px pour les détachements.
- Ligne de suivi à cinq guichets numérotés ; le guichet actif s'inverse en encre/jaune.
- Tampon vermillon à double filet, incliné à -2°, qui se pose sur chaque réponse.
- Capitales condensées espacées pour les libellés et les numéros ; Noto Sans (et Noto Sans Arabic) pour le texte.

## Colors

Une palette de bureau de tri : un jaune de signalisation, une encre bleu-nuit, un bleu carbone, un vermillon de tampon, et des neutres de papier et de kraft.

### Primary
- **Jaune de tri** (sort) : le bandeau supérieur, le texte des inversions (guichet actif, étiquette devis, bouton Envoyer), le survol de l'en-tête des bordereaux, la sélection de texte. C'est la couleur du « en cours de traitement ».

### Secondary
- **Bleu carbone** (carbon) : les messages du client, l'anneau de focus clavier, les liens dans les réponses, le survol du bouton Envoyer. Le texte posé dessus est blanc pur (on-carbon).

### Tertiary
- **Vermillon tampon** (stamp) : uniquement les tampons (accueil « Guichet ouvert », masquage, réponse). Le premier rouge que voit le jury est un tampon qui se pose.

### Neutral
- **Encre de nuit** (ink) : tout le texte principal, tous les cadres et filets, le fond des inversions (bouton Envoyer, guichet actif, étiquette devis, barre de configuration).
- **Encre délavée** (ink-soft) : texte secondaire (description de panne) et poignée de défilement.
- **Encre éteinte** (ink-mute) : attente « Tri en cours… », texte indicatif, bouton désactivé. Les guichets non atteints sont en encre délavée (ink-soft), lisibles au projecteur.
- **Papier bordereau** (paper) : surface de tous les bordereaux, scénarios, du panneau de conversation et du champ de saisie.
- **Fond kraft** (ground) : fond de page sous les papiers, comme le papier d'emballage sur le comptoir du guichet.
- **Filet de tableau** (rule) : séparateurs de lignes dans les tableaux de devis.
- **Surlignage devis** (best) : ligne du réparateur recommandé, marquée en permanence (fond surligné, filets d'encre 2px, texte en 600).

### Named Rules
**The Ink Frame Rule.** Toute surface papier est tenue par un cadre d'encre de 2px. Pas de surface flottante sans cadre, pas de bordure grise de remplacement.

**The Stamp Marks Rule.** Le vermillon est réservé aux tampons ; erreurs, puces et curseur restent à l'encre. Il ne sert jamais de fond ni de couleur d'action.

**The Inversion Rule.** L'état actif ou principal s'exprime par l'inversion encre/jaune (fond encre, texte jaune), jamais par une nouvelle couleur.

## Typography

**Display Font:** Barlow Condensed (repli Arial Narrow)
**Body Font:** Noto Sans, avec Noto Sans Arabic pour l'arabe et la darija (repli system-ui)

**Character:** Le condensé en capitales espacées est la voix du guichet : numéros, libellés, étapes, tampons. Le Noto Sans est la voix de l'assistant et du client, posée et lisible, avec un vrai support de l'écriture arabe.

### Hierarchy
- **Display** (700, 30px, interligne 1) : le nom FixMe dans le bandeau, uniquement.
- **Headline** (700, 26px, interligne 1, chiffres tabulaires) : les numéros de dossier (FX-101, FX-102).
- **Title** (Noto Sans 600, 17px) : le nom de l'appareil sur un bordereau. Les intertitres dans les réponses passent en condensé 700, 17px, capitales, espacement 0.06em.
- **Body** (400, 16px, interligne 1.55) : messages et réponses ; la réponse de l'assistant est limitée à 72ch.
- **Label** (600, 14px, espacement 0.12em, capitales) : titres de groupe, étiquettes devis, tampons, interrupteur Étapes. Les guichets utilisent 16px à 0.08em, leur numéro 14px à 0.14em ; les en-têtes de tableau 14px à 0.1em. Aucun libellé sous 14px au-dessus de 640px.
- **Action** (700, 18px, espacement 0.1em, capitales) : le bouton Envoyer.

### Named Rules
**The Counter Voice Rule.** Le condensé capital est réservé à ce que dit le bureau (numéros, étapes, tampons, libellés) ; une phrase de conversation ne passe jamais en capitales.

**The Tabular Figures Rule.** Les numéros de dossier et les cellules de devis utilisent des chiffres tabulaires, pour que les colonnes de prix s'alignent.

## Layout

Page en colonne : bandeau de 64px, barre de configuration repliable, puis une zone principale centrée de 1440px maximum, avec 28px de marge verticale et 32px de gouttière latérale. La zone principale est une grille à deux colonnes : 400px pour les dossiers et scénarios, le reste pour le panneau de conversation, séparés de 28px. Le panneau occupe la hauteur de la fenêtre moins le bandeau (520px minimum) et fait défiler uniquement la conversation.

Rythme d'espacement : 10px entre scénarios, 14px entre bordereaux et en marge interne des bordereaux, 20px en tablette, 28px entre groupes et autour de la conversation, 24px entre messages.

Responsive : sous 1024px, la grille passe à une colonne, la colonne gauche devient deux colonnes (dossiers | scénarios), la conversation fait 78vh. Sous 640px, la conversation passe en premier, le sous-titre du bandeau disparaît, les marges tombent à 14px, les guichets se resserrent (13px, numéro 12px, espacement 0.04em), le texte indicatif du champ se raccourcit et le message client monte à 85% de largeur.

## Elevation & Depth

Système entièrement plat : aucune ombre portée. La profondeur se lit par l'empilement papier sur fond kraft, les cadres d'encre et les inversions encre/jaune. Seul le bordereau se soulève de 2px au survol (translation, pas d'ombre), comme un papier qu'on soulève du tas.

### Named Rules
**The Flat Desk Rule.** Aucune ombre, aucun flou. Un élément se distingue par son cadre, son inversion ou son tampon.

## Shapes

Angles vifs partout (0px). Cadres pleins d'encre de 2px pour les surfaces, filet de 3px sous le bandeau, filets de 1px entre guichets. Le pointillé de 1px est le trait de détachement, sous l'en-tête des bordereaux. Le tampon est la seule forme non orthogonale : cadre vermillon de 2px doublé d'un filet de 1px décalé de 2px, incliné à -2°. Les icônes sont des tracés SVG à extrémités carrées.

## Components

### Buttons
Francs et typographiques, sans arrondi.
- **Shape:** angles vifs (0px).
- **Primary (Envoyer):** fond encre, texte jaune de tri, condensé 700 18px capitales, 30px de marge horizontale, collé à droite du champ de saisie sur toute sa hauteur.
- **Hover / Focus:** passe en bleu carbone, texte blanc ; focus clavier par anneau carbone de 2px décalé de 2px.
- **Disabled:** fond encre éteinte, texte papier, curseur d'attente.
- **Icon button:** carré de 38px, cadre encre 2px, fond transparent ; au survol et quand le panneau est ouvert, inversion encre/jaune.

### Chips
- **Étiquette devis:** pastille inversée encre/jaune, label 14px, marge 3px 8px, placée dans l'en-tête du bordereau (« 3 devis reçus »).
- **Interrupteur Étapes:** cadre encre 2px, label 14px, case cochée teintée encre ; inversion encre/jaune au survol.

### Cards / Containers
- **Corner Style:** angles vifs (0px).
- **Background:** papier bordereau sur fond kraft.
- **Shadow Strategy:** aucune (voir Elevation & Depth).
- **Border:** encre 2px.
- **Internal Padding:** 12px 14px pour le corps d'un bordereau, 10px 14px pour son en-tête.

### Inputs / Fields
- **Style:** champ sans bordure, fond papier, 18px 20px de marge, posé sur le filet d'encre de 2px qui ferme le panneau.
- **Focus:** anneau carbone de 2px rentré de 4px ; curseur de saisie vermillon.
- **Config:** dans la barre encre, champ papier de 300px, sans bordure.

### Navigation
- **Bandeau de tri:** fond jaune, 64px, filet d'encre 3px en bas ; FixMe en display à gauche avec « Assistant réparation » en label, interrupteur Étapes et réglage à droite. En mobile, il passe à la ligne et masque le sous-titre.

### Bordereau de dossier (signature)
Bouton pleine largeur traité en bordereau d'expédition : en-tête avec numéro de dossier (headline) et étiquette devis inversée, trait pointillé de détachement, puis appareil (title) et panne (encre délavée, 14px). Au survol, l'en-tête passe au jaune de tri et le bordereau monte de 2px (0.18s, cubic-bezier(.16,1,.3,1)).

### Ligne de suivi (signature)
Bande de cinq guichets égaux en tête du panneau : Masquage, Périmètre, Routeur, Cache, Modèle, chacun numéroté 01 à 05. Les guichets non atteints sont en encre délavée, les guichets franchis en encre, le guichet qui a répondu en inversion encre/jaune (transition 0.2s). Le message passe de guichet en guichet, 150ms par guichet de 01 jusqu'à celui qui répond, et le tampon ne se pose qu'à l'arrivée ; instantané si l'utilisateur réduit les mouvements. L'interrupteur Étapes masque la ligne et les tampons ensemble.

### En-tête de dossier
Quand un message cite un numéro FX-xxx, le dossier monte en tête du panneau de conversation comme une étiquette de suivi : libellé « Dossier », numéro en headline 26px, appareil et panne, étiquette devis inversée à droite, trait pointillé de détachement dessous. Le bordereau correspondant garde son en-tête jaune tant qu'il est actif. Sous 640px, seuls le numéro, l'appareil et l'étiquette restent. [2026-12-08]

### Tampon de réponse (signature)
Posé au-dessus de chaque réponse : label vermillon 14px dans un double cadre, incliné à -2°. Il arrive en 0.32s depuis -6° et une échelle de 1.35, avec la courbe cubic-bezier(.16,1,.3,1), en même temps que la ligne de suivi s'allume. Chaque tampon porte l'étape, son détail et l'heure (« Traité · GPT-4o mini · 14:32 »). Le masquage reste visible : quand un message est masqué, un second tampon se pose à côté. Au repos, l'accueil porte un tampon « Guichet ouvert · heure » pour que la thèse soit visible avant le premier clic. Sans animation si l'utilisateur réduit les mouvements.

### Messages
- **Client:** bloc bleu carbone, texte blanc, aligné à droite, 62% de largeur au plus (560px), sans arrondi.
- **Assistant:** texte sur le papier, sans bulle, aligné à gauche, 72ch au plus ; sens de lecture automatique pour l'arabe. Tableaux de devis avec en-têtes condensés sur filet d'encre 2px, lignes séparées par le filet de tableau, chiffres (MAD, h, mois, notes) alignés à droite en chiffres tabulaires, ligne du réparateur recommandé (en gras dans la réponse) marquée en permanence.

## Do's and Don'ts

### Do:
- **Do** tenir chaque surface papier par un cadre d'encre de 2px à angles vifs (0px).
- **Do** exprimer l'état actif ou l'action principale par l'inversion encre/jaune de tri.
- **Do** réserver le vermillon aux tampons.
- **Don't** poser une petite catégorie en capitales au-dessus d'un intitulé : la catégorie devient une étiquette après le texte (scénarios).
- **Do** composer numéros, étapes, tampons et libellés en Barlow Condensed capital espacé, et le texte de conversation en Noto Sans / Noto Sans Arabic.
- **Do** utiliser des chiffres tabulaires pour les numéros de dossier et les prix.
- **Do** laisser le sens de lecture s'adapter (`dir="auto"`) pour tout texte saisi ou généré.
- **Do** couper le tampon et les transitions quand l'utilisateur demande moins de mouvement.

### Don't:
- **Don't** arrondir un angle ni poser une ombre portée.
- **Don't** utiliser le vermillon comme fond ou comme couleur de bouton.
- **Don't** revenir au chat SaaS bleu sur cartes blanches arrondies (refus de la direction).
- **Don't** mettre une phrase de conversation en capitales condensées.
