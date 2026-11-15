# Journal des modifications — Bloc A (hygiène de l'archive et des secrets)

Date : 15 novembre 2026.
Périmètre : bloc A uniquement. Aucune formule financière, aucun calcul de TEG,
aucun schéma de base n'a été modifié.

## 1. Fichiers supprimés

Après vérification qu'aucun test, script ou document ne les référençait
(recherche ciblée sur `backend/app`, `backend/tests`, `backend/scripts`,
`documentation`, `scripts`, `.github` : 0 résultat) :

| Fichier | Motif |
|---|---|
| `backend/aff_test.py` | script de vérification jetable |
| `backend/fix_referential.py` | script de correction ponctuel |
| `backend/fix_statuses.py` | script de correction ponctuel |
| `backend/generate_affordability.py` | générateur de test jetable |
| `backend/run_lot2.py` | lanceur de lot |
| `backend/test_newline.py` | test jetable |
| `backend/build-api.exit` | état de commande |
| `backend/requirements.txt;C/` | dossier vide créé par une redirection erronée |
| `build-api.exit` (racine) | état de commande |
| `creditrisk.db` (racine) | base SQLite locale |
| `backups/` | sauvegarde PostgreSQL et copie de `pg_hba.conf` |
| `deploy/certs/fullchain.pem`, `deploy/certs/privkey.pem` | certificats locaux (régénérables par `deploy/dev-certs.sh`) |

`backend/.env` est conservé localement (demande explicite) : il est ignoré par
Git, exclu de l'archive et n'a jamais été lu par l'outil.

## 2. Fichiers créés

| Fichier | Rôle |
|---|---|
| `scripts/build_clean_archive.py` | produit l'archive livrable et refuse les entrées interdites (`--check`, `--check-only`) |
| `backend/tests/test_p0_hygiene_archive.py` | 17 contrôles : archive, `.env.example`, parasites, allowlist gitleaks |
| `documentation/exploitation/rotation_secrets.md` | procédure de rotation et d'archivage |
| `documentation/audit_2026/journal_bloc_A.md` | présent journal |

## 3. Fichiers modifiés

| Fichier | Modification |
|---|---|
| `.gitleaks.toml` | suppression de l'exemption `(^|/)\.env$` ; ajout de `dist/` aux chemins ignorés |
| `.gitignore` | ajout de `*.zip`, `*.key`, `*.crt`, `dist/`, `logs/`, `storage/`, `venv/`, `.freebuff/`, `.cloud-attachments/` |
| `.github/workflows/ci.yml` | gitleaks sur l'arbre (`dir`) en plus de l'historique (`detect`) ; job `archive-propre` |
| `README.md` | section « Archive livrable propre » |

`backend/.env.example` n'a pas été modifié : le contrôle montre 61 paramètres
déclarés pour 61 clés présentes, sans valeur réelle.

## 4. Tests avant / après

### Avant correction

Commande : `cd backend && ./venv/Scripts/python.exe -m pytest tests/test_p0_hygiene_archive.py -q`

Résultat réel : **15 échecs sur 17** (parasites présents, `backups/` et
certificats présents, allowlist `.env` active, script d'archive absent,
archive impossible à produire). Les deux contrôles déjà verts portaient sur la
complétude de `.env.example` et l'absence d'un parasite.

### Après correction

Commande identique.
Résultat réel : **17 réussis, 0 échec** (`.................  [100%]`).

### Suite complète

| Exécution | Résultat réel |
|---|---|
| sans `AI_MODE` | sortie 0, suite verte (275 tests collectés) |
| avec `AI_MODE=disabled` | sortie 1, **2 échecs** : `test_palier_gratuit_refuse_en_production`, `test_palier_paye_sans_cle_refuse` — défaut connu traité au bloc C |

Build frontend : `npm run build` réussi (avertissement de taille de bundle,
sans erreur).

## 5. gitleaks

| Scan | Résultat réel |
|---|---|
| arbre de travail local | 2 signalements, tous dans `backend/.env` (ligne 4 `JWT_SECRET_KEY`, ligne 10 `GEMINI_API_KEY`) : fichier conservé localement, non livré |
| arbre livré (export `git archive HEAD`) | aucune fuite |
| historique Git (1 commit) | aucune fuite |

Le signalement local confirme la nécessité de révoquer la clé Gemini.

## 6. Archive

Commande :
`python scripts/build_clean_archive.py --output dist/creditrisk-ai-clean.zip --check`

Résultat avant l'ajout de ce journal : **239 fichiers**, aucune entrée
interdite. Contrôle indépendant par motif : `aucun`.

## 7. Ce qui n'a pas pu être vérifié

- La **révocation effective** de la clé Gemini chez le fournisseur : à faire
  dans sa console, avant toute diffusion.
- L'exécution réelle de la CI GitHub (workflow mis à jour, non poussé).
- L'**historique antérieur** à l'initialisation du dépôt local : il n'existe
  pas ; le premier commit ne contient que l'arbre nettoyé.
- Windows ne fournit pas `unzip` : le contrôle d'archive a été rejoué avec le
  module Python `zipfile`, équivalent fonctionnel.

## 8. Décisions prises par hypothèse

- `.env` reste sur le poste, exclu de Git et de l'archive, après rotation.
- Les certificats locaux sont supprimés et régénérables par
  `deploy/dev-certs.sh`.
- Les durées de rotation (90 / 180 jours) sont des hypothèses à valider par la
  banque.
- Le dossier est désormais un dépôt Git local (un commit), sans dépôt distant.

## 9. Commandes à relancer chez vous

```bash
cd backend
./venv/Scripts/python.exe -m pytest tests/test_p0_hygiene_archive.py -q

cd ..
python scripts/build_clean_archive.py --output dist/creditrisk-ai-clean.zip --check
python scripts/build_clean_archive.py --check-only dist/creditrisk-ai-clean.zip
```

Contrôle manuel de l'archive (PowerShell ou Python) :

```bash
python -c "import re,zipfile; n=zipfile.ZipFile('dist/creditrisk-ai-clean.zip').namelist(); print([x for x in n if re.search(r'(^|/)\\.env$|\\.pem$|\\.dump|\\.db$|(^|/)backups/', x)])"
```
