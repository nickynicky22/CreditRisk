# Livrable 7 — Analyse de faisabilité

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étapes couvertes** : 1.8 contraintes, 1.9 faisabilité technique,
économique et opérationnelle.

---

## 1. Verdict synthétique

| Dimension | Verdict | Justification |
|---|---|---|
| **Technique** | **Faisable — déjà démontré** | Application fonctionnelle, 317 tests, 14 migrations, moteur en 9 étapes |
| **Données** | **Faisable sous condition** | Les données existent chez la banque ; leur qualité et leur accès ne sont pas vérifiés |
| **Économique** | **Plausible, non validé** | Coût de construction faible, marché de niche, prix non testé |
| **Opérationnelle** | **Faisable sous condition** | Nécessite un référent métier côté banque et une homologation |
| **Réglementaire** | **Faisable sous condition** | Usure et loi 2013-450 identifiées ; récépissé ARTCI et conservation à obtenir |
| **Délais** | **Faisable** | 6 à 8 semaines de travail restant, hors dépendances bancaires |

**Conclusion** : le projet n'est pas bloqué par la technique. Il est
conditionné par **cinq livrables de la banque** : politique de crédit,
grille de délégation, définition du défaut, autorisation d'installation,
base légale du traitement.

---

## 2. Faisabilité technique

### 2.1 Ce qui est déjà prouvé

| Élément | Preuve |
|---|---|
| Le backend démarre et sert l'API | `GET /health`, `GET /health/ready` |
| La base se construit par migrations | 14 révisions Alembic, dernière `0014_audit_action_vocabulary` |
| Le moteur de décision fonctionne | 9 étapes journalisées dans `decision_engine_steps` |
| Les calculs sont testés | 317 tests, sortie 0, `AI_MODE=disabled` |
| La sécurité de base est en place | Verrouillage, MFA, rôles, en-têtes, journal chaîné |
| L'interface fonctionne | React/Vite, 11 pages, 5 rôles, build de production |

### 2.2 Points techniques à traiter avant le pilote

| Point | Difficulté | Pourquoi c'est nécessaire |
|---|---|---|
| TEG sur flux datés (XIRR) | Moyenne | Différés et échéances irrégulières des produits PME |
| Machine à états stricte | Moyenne | Une transition libre n'est pas auditable |
| Matrice de délégation | Faible | Sans montant, la délégation n'existe pas |
| Antivirus et limitation de débit | Moyenne | Une pièce déposée est un fichier non fiable ; l'API n'a pas de limite globale |
| Antivirus pièces | Faible | Une pièce déposée est un fichier non fiable |
| Installation sur machine vierge | Faible | Un examinateur doit pouvoir reconstruire l'environnement |
| Test de restauration | Faible | Une sauvegarde non testée n'est pas une sauvegarde |

Aucun de ces points ne remet en cause l'architecture. Ce sont des travaux
d'ingénierie, pas des inconnues.

### 2.3 Limites techniques assumées

| Limite | Effet | Contournement |
|---|---|---|
| BIC simulé | Pas de données de crédit externe réelles | Import manuel d'un rapport, puis API en V1 |
| PD/LGD/EAD non calibrées | Ne peuvent pas être présentées comme des mesures | Retirées de l'affichage décisionnel |
| Aucune connexion core banking | Ressaisie au pilote | Import de fichier en V1 |
| Stockage documentaire local | Sauvegarde et rétention à organiser | Volume dédié, chiffré, sauvegardé |
| Pas de multi-tenant | Une instance par banque | Acceptable, et préférable pour l'ARTCI |

### 2.4 Performance et volumétrie

| Hypothèse | Valeur | Conséquence |
|---|---|---|
| Dossiers par mois, une agence | 50 à 200 | Aucune contrainte technique |
| Utilisateurs simultanés | 10 à 30 | PostgreSQL et un seul processus applicatif suffisent |
| Pièces par dossier | 5 à 15, 5 Mo max | Prévoir 10 à 50 Go par an |
| Durée de conservation | À définir par la banque | Dimensionne le stockage et la purge |

**Conclusion** : le dimensionnement n'est pas un risque au stade du pilote.
Il le deviendra si l'outil est proposé à un groupe bancaire multi-pays, ce qui
n'est pas la cible du MVP.

---

## 3. Faisabilité des données

### 3.1 Données nécessaires

| Catégorie | Source | Disponibilité |
|---|---|---|
| Identité, situation familiale, emploi | Saisie analyste + pièces | Chez la banque |
| Revenus, charges, engagements | Saisie + relevés | Chez la banque |
| États financiers PM | Liasses, bilans | Souvent incomplets (constat de place) |
| Historique de crédit | BIC, centrale des risques | Accessible aux établissements de crédit |
| Résultats observés | Core banking, recouvrement | À organiser, souvent manuel |
| Politique et seuils | Notes internes | **À fournir par la banque** |

### 3.2 Le point dur

Le produit ne peut pas être meilleur que les données qu'on lui donne. Trois
risques :

1. **Seuils non fournis** → l'outil applique des valeurs `draft`, ce qui est
   acceptable en démonstration, pas en production.
2. **États financiers PM incomplets** → l'analyse PM doit afficher une
   non-réponse explicite, jamais une valeur par défaut.
3. **Résultats observés non fiables** → aucun modèle futur n'est possible.

**Mitigation** : au pilote, limiter le périmètre aux dossiers dont les pièces
sont complètes, et mesurer le taux de complétude comme un indicateur de
succès.

---

## 4. Faisabilité économique

### 4.1 Structure de coût (détail dans le livrable 8)

| Poste | Ordre de grandeur |
|---|---|
| Construction déjà réalisée (estimation) | 7 M FCFA |
| Reste à faire avant pilote | 5 M FCFA |
| Pilote 12 semaines | 3 M FCFA |
| Sécurité, juridique, audit | 5 M FCFA |
| Infrastructure année 1 | 3 M FCFA |
| **Total jusqu'à fin de pilote** | **environ 23 M FCFA** (~35 k EUR) |

### 4.2 Recette envisagée

| Scénario | Prix | 3 clients |
|---|---|---|
| Licence annuelle | 12 M FCFA/client/an | 36 M FCFA/an |
| Abonnement utilisateur | 60 000 FCFA/utilisateur/mois, 20 utilisateurs | 14,4 M FCFA/client/an |
| À l'usage | 2 000 FCFA/dossier, 3 000 dossiers | 6 M FCFA/client/an |

**Point d'équilibre** : environ **3 clients** en licence, avec une équipe
réduite (1 développeur, 0,5 chef de projet, support partagé), soit
**20,8 M FCFA** de coûts fixes annuels et une marge brute de 7,5 M FCFA par
client (détail dans le livrable 8).

### 4.3 Ce qui rend l'économie fragile

- Cycle de vente bancaire de 9 à 18 mois.
- Marché de 161 établissements, dont 33 en Côte d'Ivoire.
- Deux concurrents locaux déjà installés.
- Exigence de références que le projet n'a pas encore.

**Conclusion** : l'économie est plausible mais **non validée**. Le projet ne
doit pas être financé comme s'il avait déjà des clients.

---

## 5. Faisabilité opérationnelle

### 5.1 Ce que la banque doit fournir

| Livrable | Délai réaliste | Impact si absent |
|---|---|---|
| Politique de crédit datée | 2 à 4 semaines | Seuils `draft`, pas de production |
| Grille de délégation | 2 à 4 semaines | Décision sans base |
| Définition du défaut | 2 à 6 semaines | Suivi non exploitable |
| Autorisation d'installation (RSSI) | 4 à 8 semaines | Pas de pilote |
| Base légale / récépissé ARTCI | 4 à 12 semaines **[Hypothèse]** | Pas de données réelles |
| Référent métier | Immédiat | Adoption compromise |

### 5.2 Ce que l'éditeur doit fournir

| Livrable | Contenu |
|---|---|
| Installation | Procédure testée sur machine vierge |
| Formation | 2 sessions analystes + 1 session administrateur |
| Documentation | Guide utilisateur, guide admin, runbook |
| Support | Canal unique, délai de réponse contractuel |
| Sauvegarde | Procédure et test de restauration |
| Mise à jour | Procédure de version et retour arrière |

### 5.3 Charge d'exploitation

| Tâche | Fréquence | Charge |
|---|---|---|
| Supervision | Quotidienne | 0,1 ETP |
| Sauvegarde / vérification | Quotidienne | automatisée |
| Test de restauration | Trimestriel | 0,5 j |
| Mise à jour de sécurité | Mensuelle | 0,5 j |
| Support utilisateurs | Continu | 0,3 à 0,5 ETP |

---

## 6. Faisabilité réglementaire

| Sujet | État | Condition |
|---|---|---|
| Plafond d'usure 14 % / 24 % | **Vérifié** dans le dossier d'audit ; date d'entrée en vigueur à confirmer | Attacher la décision et la note de service |
| Loi n°2013-450 (données personnelles) | **Vérifiée** | Identifier le responsable de traitement |
| Transfert hors Côte d'Ivoire (art. 26) | **Principe vérifié** | Aucun LLM externe en production ; autorisation si un jour utilisé |
| Déclaration / autorisation ARTCI | **À obtenir de la banque** | Récépissé daté avant données réelles |
| Conservation | **À définir** | Politique écrite et purge outillée |
| Définition du défaut | **À obtenir** | Préalable à tout suivi statistique |
| Externalisation | **À confirmer** | Instruction BCEAO applicable |

**Point à ne pas masquer** : l'application traite des données de solvabilité,
donc des données personnelles sensibles dans leur usage. Le statut de
sous-traitant doit être écrit dans le contrat. Un outil « techniquement
conforme » sans base légale n'est pas déployable.

---

## 7. Faisabilité de sécurité

| Exigence | État | Reste à faire |
|---|---|---|
| Authentification | Sessions, verrouillage, MFA | Cookie HttpOnly |
| Habilitations | 5 rôles, périmètre d'agence | Revue périodique des accès |
| Traçabilité | Journal chaîné | Export scellé, rétention |
| Chiffrement en transit | TLS à configurer au déploiement | Certificat, HSTS |
| Chiffrement au repos | Dépend de l'infrastructure | Disque chiffré, sauvegardes chiffrées |
| Secrets | `.env` | Coffre ou secret d'orchestrateur |
| Fichiers | Contrôle de signature | Antivirus |
| Vulnérabilités | Non testé | Pentest avant pilote |
| Sauvegarde | Procédure écrite | Test de restauration |

---

## 8. Faisabilité des délais

| Phase | Durée | Dépendances |
|---|---|---|
| Validation utilisateurs (10–15 entretiens) | 3 semaines | Accès aux banques |
| Sécurité + gouvernance | 4 semaines | Aucune |
| Import + recette + documentation | 3 semaines | Politique de crédit |
| Homologation / pentest | 4 à 8 semaines | RSSI, prestataire |
| Pilote | 12 semaines | Autorisation, données |
| Bilan et décision | 2 semaines | Mesures du pilote |
| **Total** | **6 à 8 mois** | |

Le chemin critique n'est pas le développement : c'est **l'homologation et la
fourniture des documents par la banque**.

---

## 9. Registre des risques

| N° | Risque | Prob. | Impact | Mitigation | Responsable |
|---|---|---|---|---|---|
| R1 | Politique de crédit non fournie | Moyenne | Élevé | Seuils `draft`, refus en production | Banque |
| R2 | Récépissé ARTCI absent | Moyenne | Élevé | Pas de données réelles avant obtention | Banque |
| R3 | Homologation repoussée | Élevée | Élevé | Dossier RSSI dès la semaine 1 | Éditeur + banque |
| R4 | Concurrence installée (EDANE, SCORE360) | Élevée | Moyen | Différenciation sur la preuve, pas le score | Éditeur |
| R5 | Cycle de vente long | Élevée | Élevé | Pilote court, prix d'entrée | Éditeur |
| R6 | Données de pilote insuffisantes | Moyenne | Moyen | Périmètre limité, objectif 100 dossiers | Banque |
| R7 | Dérive du périmètre | Élevée | Élevé | Critères A1–A12 contractuels | Éditeur |
| R8 | Départ de la personne qui connaît le code | Moyenne | Élevé | Documentation, tests, revue | Éditeur |
| R9 | Vulnérabilité critique découverte | Faible | Élevé | Pentest, correctifs, plan de réponse | Éditeur |
| R10 | Modèle statistique promis trop tôt | Moyenne | Élevé | Interdiction explicite dans l'offre | Éditeur |

---

## 10. Conditions de passage (go / no-go)

Le projet passe en pilote si **les six conditions** sont réunies :

| N° | Condition | Vérification |
|---|---|---|
| C1 | 3 institutions acceptent un entretien de validation | Comptes rendus datés |
| C2 | 1 banque fournit sa politique et sa grille de délégation | Documents reçus |
| C3 | 1 banque accepte le principe d'installation | Courrier ou compte rendu |
| C4 | Le dossier ARTCI est engagé | Récépissé ou attestation de dépôt |
| C5 | Les 4 critères MVP partiels sont fermés | Recette |
| C6 | Le budget de 12 mois est couvert | Décision de financement |

Si C2 ou C4 manque, le projet peut continuer en **démonstration**, pas en
pilote.

---

## 11. Conclusion

Le projet est **techniquement faisable et déjà largement réalisé**. Il est
**économiquement plausible** mais sans preuve de demande solvable, et
**réglementairement conditionné** par des documents que seule la banque peut
fournir.

La décision raisonnable n'est ni « arrêter » ni « industrialiser », mais :

> **Valider les besoins par des entretiens, fermer les quatre critères MVP
> partiels, et obtenir les cinq documents bancaires — avant d'engager un
> pilote.**
