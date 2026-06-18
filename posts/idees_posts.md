# Idées de posts LinkedIn — Amir Shirali-Pour

---

## 📋 Règles de publication — À lire avant tout envoi

### Fréquence
- **Maximum 2 posts par semaine**, minimum 3 jours entre deux posts carousel/analytiques
- Jours optimaux : **lundi/mardi** (début de semaine) ou **mercredi** (pic d'engagement LinkedIn)
- Éviter vendredi après-midi, samedi, dimanche

### Procédure avant chaque envoi
1. **Vérifier la date du dernier post** via l'API LinkedIn (voir commande ci-dessous)
2. Si moins de 3 jours depuis le dernier post → **alerter l'utilisateur** et ne pas envoyer sans confirmation explicite
3. Afficher : "Dernier post : [date]. Aujourd'hui : [date]. Écart : X jours. [✅ OK / ⚠️ trop tôt]"

### Commande pour lire la date du dernier post
```python
# Dans scripts/linkedin_post.py — ajouter flag --last-post
import json, requests
from pathlib import Path

token_data = json.loads(Path(".linkedin_token.json").read_text())
token = token_data["access_token"]
owner_urn = f"urn:li:person:{token_data['sub']}"

headers = {
    "Authorization": f"Bearer {token}",
    "LinkedIn-Version": "202604",
    "X-Restli-Protocol-Version": "2.0.0",
}
r = requests.get(
    f"https://api.linkedin.com/rest/posts?author={owner_urn}&q=author&count=5&sortBy=LAST_MODIFIED",
    headers=headers, timeout=10,
)
posts = r.json().get("elements", [])
if posts:
    from datetime import datetime, timezone
    ts = posts[0].get("publishedAt") or posts[0].get("lastModifiedAt")
    last = datetime.fromtimestamp(ts / 1000, tz=timezone.utc)
    print(f"Dernier post : {last.strftime('%A %d %B %Y')}")
```

### Note historique
- 18 mai 2026 : deux posts envoyés le même jour (post 1 + post 2) — cas exceptionnel de lancement, ne pas reproduire

---

## ✅ Publiés

| # | Sujet | Dossier | Date |
|---|---|---|---|
| 1 | Marché IT France — Top 5 métiers dans 15 villes | `01_IT_job_market` | Mai 2026 |
| 2 | Métiers Data en France — Offres vs Candidats | `02_data_science` | Mai 2026 |

---

## 🔜 En attente

### 3 — Les vrais emplois "IA" en France en 2026 ⭐ (priorité)
**Angle :** Prompt Engineer, LLM Engineer, MLOps, AI Automation — hype vs réalité du marché.
**Source :** LinkedIn Jobs + Indeed (France Travail n'a pas encore ces codes ROME).
**Pourquoi fort :** Amir est acteur ET analyste de son propre secteur. Continuité du fil "660 offres Ingénieur IA" du post 2.
**Format :** Carousel 3 slides — volume offres / salaires / ratio saturation.

### 4 — France vs voisins : où recrute-t-on le mieux en IT ?
**Angle :** Allemagne, Pays-Bas, Belgique, Suisse vs France — offres, salaires, stabilité.
**Source :** Sources nationales (BMAS Allemagne, CBS Pays-Bas, etc.) + LinkedIn Jobs pour normaliser.
**Pourquoi fort :** Pertinent pour les profils Open to Work Europe. Touche une audience plus large.
**Difficulté :** Comparaison approximative (sources hétérogènes).
**Format :** Carousel 3-4 slides — un slide par pays + slide de synthèse.

### 5 — Remote IT en France : qui propose vraiment le télétravail ?
**Angle :** % d'offres en remote total/partiel par métier et par ville.
**Source :** France Travail (filtre modalité de travail) ou scraping LinkedIn Jobs.
**Pourquoi utile :** Très engageant, pratique, différenciant.
**Format :** Carousel 2-3 slides.

---

## 💡 Idées en vrac (à creuser)

- **Freelance vs CDI en IT** : quel métier offre le meilleur équilibre stabilité/rémunération ?
- **Cybersécurité** : 95% CDI mais 1 750 offres — marché de niche ou opportunité cachée ?
- **Le marché DevOps/MLOps en 2026** : convergence des rôles, salaires, demande réelle.
- **Junior vs Senior** : l'écart salarial IT en France ville par ville.
