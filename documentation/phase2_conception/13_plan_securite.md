# Livrable 13 — Plan de sécurité préliminaire

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.15.

Ce plan couvre les risques, les données sensibles, les mesures en place, les
écarts et les actions avant pilote. Il ne remplace ni un audit de sécurité ni
un test d'intrusion.

---

## 1. Données sensibles

| Catégorie | Exemples | Sensibilité |
|---|---|---|
| Identité | Nom, date de naissance, pièce, adresse | Élevée |
| Situation financière | Revenus, charges, engagements, incidents | Élevée |
| Données bancaires | Comptes, soldes, transactions | Très élevée |
| Données d'entreprise | RCCM, états financiers, dirigeants | Moyenne à élevée |
| Décisions de crédit | Refus, motifs, scores | Élevée (réputation) |
| Journaux | Connexions, accès, actions | Élevée |
| Secrets | Mots de passe, clés, TOTP | Critique |

**Base légale** : traitement nécessaire à l'exécution d'un contrat de crédit et
au respect d'obligations légales (loi n°2013-450). Le responsable de traitement
est présumé être la banque ; le fournisseur agit comme sous-traitant. Cette
qualification doit être écrite dans le contrat.

---

## 2. Actifs à protéger

1. La base PostgreSQL (données clients et décisions).
2. Les pièces justificatives stockées.
3. Les secrets d'exploitation (`JWT_SECRET_KEY`, mot de passe base, clés TOTP).
4. L'intégrité du journal d'audit.
5. La disponibilité du service pendant les heures d'instruction.

---

## 3. Analyse des menaces (STRIDE)

| Menace | Scénario | Mesure en place | Écart |
|---|---|---|---|
| **Usurpation** | Vol de session, bourrage d'identifiants | Cookie HttpOnly, SameSite strict, verrouillage 5 échecs, MFA | Pas de détection d'anomalie de connexion |
| **Falsification** | Modification d'une décision ou d'un journal | Journal chaîné, privilèges PostgreSQL, audit | Pas de scellement externe |
| **Répudiation** | « Ce n'est pas moi qui ai décidé » | Auteur, rôle, horodatage, `request_id` | Pas de signature électronique |
| **Divulgation** | Lecture hors périmètre, export sauvage | Cloisonnement, 403, journal des refus | Pas de chiffrement au repos applicatif |
| **Déni de service** | Remplissage de pièces, requêtes massives | Limite 5 Mo, validation de format | Pas de limitation de débit générale |
| **Élévation de privilèges** | Admin qui décide, analyste qui approuve | Séparation des tâches, tests dédiés | Rôles français non harmonisés |

---

## 4. Mesures en place

### 4.1 Authentification et sessions

| Mesure | Détail |
|---|---|
| Cookie de session | `HttpOnly`, `SameSite=strict`, `Secure` en production |
| Session serveur | 15 min d'inactivité, 480 min maximum, révocable |
| Verrouillage | 5 échecs → 15 min, message non discriminant |
| MFA | TOTP pour admin, supervisor, pme_director, credit_committee, compliance |
| Politique de mot de passe | 12 caractères minimum, contrôle de robustesse |
| Hachage | bcrypt |
| Jeton | JWT signé, `jti` de session |

**Correction importante** : l'audit d'octobre 2026 signalait un jeton en
`localStorage`. Le code actuel utilise un **cookie HttpOnly** avec session
serveur. Ce point est donc corrigé ; la documentation d'audit n'a pas été
réécrite.

### 4.2 Autorisation

- Contrôle centralisé dans `app/auth/access.py`.
- Périmètre par portefeuille ou agence.
- Refus journalisé avec motif et `request_id`.
- Séparation des tâches : saisisseur, instructeur, décideur.
- Rôles en lecture seule bloqués sur toute mutation.
- `admin` sans accès au contenu.

### 4.3 Protection des échanges

| Mesure | État |
|---|---|
| TLS 1.2+ | À la charge du proxy, à configurer au déploiement |
| HSTS | Ajouté automatiquement en HTTPS |
| CORS explicite | En place, `*` refusé en production |
| En-têtes | `nosniff`, `DENY`, `no-referrer`, COOP, Permissions-Policy, `no-store` |
| `X-Request-ID` | Traçabilité des requêtes |

### 4.4 Intégrité et audit

- Journal `audit_logs` chaîné par empreinte.
- Compte applicatif sans `UPDATE`/`DELETE` sur le journal.
- Horodatage UTC.
- Actions tracées : connexion, création, modification, décision, changement
  de règle, export.

### 4.5 Fichiers

| Mesure | État |
|---|---|
| Formats autorisés | PDF, JPEG, PNG |
| Signature binaire vérifiée | Oui |
| Taille maximale | 5 Mo |
| Nom aléatoire | UUID |
| Hors racine publique | Oui |
| Antivirus | **Absent** |
| Contrôle de périmètre au téléchargement | Oui |

---

## 5. Écarts à traiter avant pilote

| N° | Écart | Risque | Action | Effort |
|---|---|---|---|---|
| S1 | Pas d'antivirus sur les pièces | Malware | Scanner avant stockage | 2 j |
| S2 | Chiffrement au repos non outillé | Divulgation disque | Disque chiffré + sauvegardes chiffrées | 1 j |
| S3 | Secrets dans `.env` | Fuite | Coffre ou secret d'orchestrateur | 2 j |
| S4 | Pas de test d'intrusion | Vulnérabilité inconnue | Pentest externe | 5 j |
| S5 | Pas de limitation de débit générale | Déni de service | Limite par IP sur endpoints coûteux | 3 j |
| S6 | Pas de test de restauration tracé | Perte de données | Test trimestriel documenté | 2 j |
| S7 | Dépendances non auditées en CI | Composant vulnérable | `pip-audit`, `npm audit` | 1 j |
| S8 | Pas de WAF | Attaques applicatives | À évaluer avec la DSI | — |
| S9 | Rôles français incohérents | Élévation involontaire | Harmoniser le vocabulaire | 1 j |
| S10 | Pas d'alerte sur accès refusés répétés | Intrusion lente | Règle de supervision | 2 j |

---

## 6. Sécurité de l'exploitation

| Sujet | Exigence |
|---|---|
| Environnements | Développement, recette, production séparés ; jamais de copie de production en clair |
| Migrations | Compte distinct, journalisées, réversibles |
| Sauvegardes | Quotidiennes, chiffrées, conservées hors site, restauration testée |
| Supervision | Disponibilité, erreurs 5xx, refus 403, échecs de connexion |
| Journalisation | Centralisée, rétention définie, accès restreint |
| Correctifs | Mensuels pour les dépendances, immédiats pour une faille critique |
| Accès administrateur | Nominatif, MFA, journalisé |
| Arrêt d'urgence | Procédure écrite, décision de la banque |

---

## 7. Conformité et données personnelles

| Obligation | État | Action |
|---|---|---|
| Responsable de traitement identifié | À formaliser | Clause contractuelle |
| Registre des traitements | Modèle fourni (`documentation/exploitation/registre_traitements.md`) | À compléter par la banque |
| Récépissé / autorisation ARTCI | À obtenir | Blocant avant données réelles |
| Transfert hors Côte d'Ivoire | Aucun par défaut | Aucun LLM externe en production |
| Durées de conservation | Non définies | Politique + purge outillée |
| Droits des personnes | Export DSAR | Procédure à écrire |
| Violation de données | Non outillée | Procédure de notification |

---

## 8. Réponse à incident

| Étape | Action | Responsable |
|---|---|---|
| 1 | Détecter (alerte, signalement) | Supervision / utilisateur |
| 2 | Qualifier (confidentialité, intégrité, disponibilité) | RSSI |
| 3 | Contenir (révoquer sessions, isoler le service) | Exploitation |
| 4 | Corriger | Éditeur |
| 5 | Notifier la banque et, si requis, l'ARTCI | Banque |
| 6 | Capitaliser (post-mortem, test de non-régression) | Éditeur |

Délais : qualification sous 4 h ouvrées, notification à la banque sous 24 h
**[Hypothèse à contractualiser]**.

---

## 9. Plan de test de sécurité

| Test | Quand | Par qui |
|---|---|---|
| Revue de code sécurité | Avant pilote | Interne |
| Test d'intrusion applicatif | Avant pilote | Prestataire agréé |
| Test des permissions (matrice) | À chaque version | Automatisé |
| Test de verrouillage et MFA | À chaque version | Automatisé |
| Test de restauration | Avant pilote puis trimestriel | Exploitation |
| Scan de dépendances | À chaque build | CI |
| Test de montée en charge | Avant généralisation | Interne |

**Critère de sortie** : aucune vulnérabilité critique ou élevée non corrigée,
et les vulnérabilités moyennes acceptées par écrit par la banque.

---

## 10. Checklist avant pilote

- [ ] Pentest réalisé et corrections vérifiées.
- [ ] Antivirus actif sur les pièces.
- [ ] Chiffrement disque et sauvegardes.
- [ ] Secrets hors du dépôt et rotation documentée.
- [ ] Test de restauration daté.
- [ ] Rôles et habilitations revus par la banque.
- [ ] Récépissé ARTCI ou base légale écrite.
- [ ] Registre des traitements complété.
- [ ] Procédure d'incident signée.
- [ ] Supervision et alertes actives.
- [ ] Journal d'audit exporté et vérifié.
- [ ] Formation des utilisateurs terminée.

Tant que cette liste n'est pas complète, le pilote reste une démonstration.
