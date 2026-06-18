# Changelog

## [Unreleased]

### Posts
- `04_sejour_master_france` — Guide étranger diplômé → RECE/APS/salarié/Talent pour profils informatique. Trilingue FR+EN+FA : carrousels (19 slides, fusionnés en `carousel.pdf` 57 p. pour un post unique) + guides longue version (`guide.*.pdf`, thème A4 `guide`, avec texte intégral des articles CESEDA vérifiés sur Légifrance). À jour au 19 juin 2026, chaque chiffre daté et sourcé (SMIC juin 2026 = 1 867,02 €/mois ; seuil salarié 2 800,53 €/mois ; Talent 39 582 €/an). Correction juridique : seuil 1,5×SMIC propre à la voie diplôme (L421-4) seulement — voie métier en tension (L414-13) n'exige que le SMIC. Tableau complet des 4 familles FAP informatique (M2Z90/91/92, M1Z80) par région métropolitaine, extrait de l'arrêté du 21 mai 2025 (JORFTEXT000051643488), avec codes ROME. Liens Légifrance vérifiés (L422-10 à 14, Code civil art. 21-18). Sources `.md` gitignorées — seuls les PDF sont publiés.
- `03_amir_apply` — Présentation de l'outil amir-apply (text-only)
- `02_data_science` — Les métiers Data en France, offres vs candidats (carousel PDF)
- `01_IT_job_market` — Marché IT France, top 5 métiers dans 15 grandes villes (carousel PDF)

### Features
- LinkedIn connector: PDF carousel, video, and text-only post support
- LinkedIn OAuth2 flow (`linkedin auth`)
- Telegram & Bale download connectors
- SQLite catalog for download tracking
