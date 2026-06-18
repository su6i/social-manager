# PROMPT — Générateur de carrousel LinkedIn (PDF, bilingue, brandé)

> Prompt réutilisable. Remplir le bloc VARIABLES, puis donner le tout à un assistant capable d'exécuter du code (HTML/CSS → PDF).
> Conçu pour produire un carrousel comme `carrousel.linkedin.pdf` : carré 1080×1080, sobre, professionnel, scroll-friendly.

---

## VARIABLES À REMPLIR

- **SUJET** : {{ex. : passage du titre étudiant au titre salarié/talent en France}}
- **PUBLIC** : {{ex. : diplômé·es étranger·ères + services RH}}
- **LANGUE PRINCIPALE / SECONDAIRE** : {{ex. : FR (titres) + EN (résumé)}}
- **TROISIÈME LANGUE (slide finale seulement)** : {{ex. : فارسی}}
- **COULEUR DE MARQUE (navy)** : {{ex. : #1b3a6b}}
- **LIEN CANONIQUE (auto-suffisant)** : {{ex. : github.com/<user>/<repo>/tree/main/<dossier>}}
- **AUTEUR / SIGNATURE** : {{ex. : Amir Shirali Pour · Su6iant}}
- **SOURCES À CITER** : {{ex. : CESEDA, Légifrance, service-public.fr}}

---

## CONSIGNE

Tu es un designer de contenu LinkedIn. Produis un **carrousel au format PDF**, **une slide par page**, à partir du SUJET ci-dessus.

### 0. Exactitude d'abord
Si le sujet est factuel/juridique/chiffré : **vérifie chaque donnée à la source officielle AVANT de rédiger**. Aucune donnée approximative. Chaque chiffre clé doit être rattachable à une source.

### 1. Format technique
- Pages **carrées 1080×1080 px**, marge 0, une slide par page (`@page { size: 1080px 1080px; margin: 0 }`).
- Rendu via **HTML/CSS → PDF** (WeasyPrint ou équivalent). Police **sans-serif** (ex. Liberation Sans / DejaVu Sans).
- **N'utilise PAS de glyphes emoji** dans le rendu (les polices emoji cassent l'affichage des chiffres). Utilise des signes typographiques : `→`, `✓`, barres de couleur, gros chiffres.
- Liens en texte clair (le PDF LinkedIn s'affiche en images, non cliquable).

### 2. Système de design (tokens)
- navy = COULEUR DE MARQUE · navy2 = `#2e5596` · **amber = `#b45309`** (chiffres clés) · ink = `#1f2733` · muted = `#5b6b82`.
- **Slides de contenu** : fond blanc. **Cover + CTA** : fond navy, texte blanc.
- Tailles indicatives : titre cover ~70px · titre FR slide ~50px · sous-titre EN ~27px (italique, muted) · puces ~30px · eyebrow ~23px (gras, navy2, MAJUSCULES) · gist EN ~23px.
- Chaque slide de contenu : petite **barre d'accent** navy (64×8px, radius 4) sous l'eyebrow.
- **Puces** : préfixe `→` en navy2. **Chiffres clés en amber + gras**, sans séparateur de milliers (`39582`, `2800,53 €`).
- **Pied de page** discret : marque à gauche, `n / total` à droite.

### 3. Structure (viser 13–15 slides ; 1 idée par slide)
1. **Cover** (navy) : titre accrocheur en LANGUE PRINCIPALE + traduction LANGUE SECONDAIRE dessous ; une phrase de promesse bilingue ; tag « Guide … 2026 » ; `→` pour inviter au swipe ; signature + sources en pied.
2. **~10–12 slides de contenu**, chacune :
   - eyebrow bilingue (ex. `Étape 3 / Step 3`) ;
   - **titre en LANGUE PRINCIPALE** (grand) ;
   - **titre en LANGUE SECONDAIRE** (plus petit, muted, italique) — pour qu'un lecteur non-francophone saisisse l'idée ;
   - 2–4 puces très courtes en LANGUE PRINCIPALE (chiffres clés en amber) ;
   - **une ligne de synthèse en LANGUE SECONDAIRE** en bas (`EN — …`), rattachée à la source/article.
3. **CTA finale** (navy) : « le guide complet est gratuit » (3 langues) ; 3 pastilles de langues ; **le LIEN CANONIQUE affiché en clair** (auto-suffisant, car le PDF circule hors LinkedIn) ; « Enregistrez · Partagez · lien aussi en commentaire ↓ » ; signature + mention « document informatif ».

### 4. Principes éditoriaux
- **1 idée = 1 slide.** Si une slide déborde, scinde-la.
- **Accroche** sur la cover (un risque, un enjeu, une question), pas un titre plat.
- **Concision > exhaustivité** : le carrousel est l'hameçon ; la profondeur est dans le guide lié. Pas de slide FAQ/glossaire/sources exhaustive (ça fatigue et fait chuter le taux de complétion).
- **Bilingue** pour que l'audience internationale comprenne chaque slide.
- **Auto-suffisant** : le lien canonique doit figurer sur la slide finale (le PDF est partagé hors plateforme).

### 5. Livrable
Un fichier `carrousel.linkedin.pdf` + un aperçu des slides clés (cover, une slide de contenu, CTA) pour validation visuelle.
