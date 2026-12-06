# Modèle de déclaration d'un traitement de données

Date : 27 novembre 2026.
Statut : **modèle à compléter par la banque**. Aucune base légale, aucune durée et
aucun destinataire ne sont affirmés ici : les champs marqués `[…]` doivent être
renseignés par le responsable de traitement. Ce document ne remplace ni le
récépissé ARTCI, ni l'avis du délégué à la protection des données.

Référence : loi n°2013-450 du 19 juin 2013 relative à la protection des données à
caractère personnel **[Vérifié]**. Le régime applicable (déclaration ou
autorisation) et le récépissé correspondant sont **à produire par la banque**.

---

## 1. Responsable du traitement

| Champ | Valeur |
|---|---|
| Raison sociale | `[…]` |
| Siège | `[…]` |
| Représentant légal | `[…]` |
| Contact protection des données | `[…]` |
| Récépissé / autorisation ARTCI | `[…]` (numéro, date) |

## 2. Traitement déclaré

| Champ | Valeur |
|---|---|
| Intitulé | Instruction et suivi des demandes de crédit |
| Finalité principale | Évaluer la capacité de remboursement, instruire, décider et suivre un crédit |
| Finalités secondaires | Lutte contre la fraude et le blanchiment, reporting de pilotage, audit interne |
| Base légale | `[…]` (obligation légale, exécution du contrat, intérêt légitime — **à trancher par la banque**) |
| Caractère obligatoire ou facultatif des réponses | `[…]` |
| Conséquences d'un refus de répondre | `[…]` |

## 3. Personnes concernées

- Clients personnes physiques (`[…]` majeurs, représentants légaux).
- Dirigeants et bénéficiaires effectifs de personnes morales.
- Garants et cautions.
- Agents de la banque (données de connexion et d'audit).

## 4. Catégories de données

| Catégorie | Exemples présents dans l'application | Sensibilité |
|---|---|---|
| Identification | nom, prénom, date et lieu de naissance, nationalité, pièce d'identité | élevée |
| Coordonnées | téléphone, email, adresses | moyenne |
| Situation professionnelle et revenus | emploi, revenus mensuels, revenus variables, moyenne 12 mois | élevée |
| Situation financière | charges, crédits en cours, incidents, engagements | élevée |
| Composition du foyer | personnes à charge, taille du foyer | moyenne |
| Données de crédit | montant, durée, taux, TAEG, garanties, décision, motif de refus | élevée |
| Données d'entreprise | RCCM, NIF, états financiers, top clients | moyenne à élevée |
| Données de connexion et d'audit | identifiant de compte, horodatage, action, adresse IP (`[…]` selon configuration) | moyenne |
| Données sensibles | **aucune** n'est demandée par l'application ; `is_pep` est une donnée de vigilance LBC-FT, `[…]` à qualifier | à qualifier |

## 5. Destinataires

| Destinataire | Rôle | Base |
|---|---|---|
| Agence et instruction | analyse du dossier | besoin d'en connaître |
| Comité de crédit / superviseur | décision | besoin d'en connaître |
| Conformité et audit | contrôle, export de dossier | mission légale |
| Back-office | suivi de remboursement | besoin d'en connaître |
| Prestataire d'hébergement | hébergement | `[…]` contrat de sous-traitance |
| Fournisseur de modèle externe (si activé) | assistance à l'analyse | `[…]` — **transfert hors Côte d'Ivoire, autorisation préalable requise** |
| Autorités | communication légale | `[…]` |

## 6. Transferts hors du pays

| Question | Réponse |
|---|---|
| Un transfert existe-t-il ? | `[…]` (oui si `AI_MODE=gemini` ou hébergement hors Côte d'Ivoire) |
| Pays de destination | `[…]` |
| Niveau de protection | `[…]` (loi n°2013-450, art. 26) |
| Autorisation ARTCI | `[…]` (numéro, date) |

## 7. Durées de conservation

Les durées ci-dessous sont celles **codées dans l'application** et doivent être
remplacées par la politique de la banque.

| Catégorie | Durée codée | Durée retenue par la banque |
|---|---|---|
| Dossier accordé | durée du prêt + 10 ans | `[…]` |
| Dossier refusé | 5 ans | `[…]` |
| Autres statuts | 3 ans | `[…]` |
| Données de connexion | `[…]` | `[…]` |
| Journal d'audit | `[…]` | `[…]` |

## 8. Droits des personnes

| Droit | Modalité prévue | État |
|---|---|---|
| Accès | export de dossier (`GET /customers/{id}/export`), réservé à la conformité et à l'audit | **existe** |
| Rectification | via la fiche client, tracée en audit | **existe** |
| Opposition | `[…]` | à définir |
| Effacement | `[…]` — contredit la conservation obligatoire, à arbitrer | à définir |
| Intervention humaine sur une décision | décision prononcée par un rôle habilité, l'outil ne décide pas seul | **existe par conception** |

## 9. Mesures de sécurité

| Mesure | État |
|---|---|
| Contrôle d'accès par dossier, agence et rôle | **existe** |
| Séparation des tâches à la décision | **existe** |
| Double authentification des rôles privilégiés | **existe** |
| Session expirant après 15 minutes d'inactivité | **existe** |
| Journal d'audit chaîné (détection d'altération) | **existe** |
| Journal d'audit append-only (déclencheurs, droits restreints) | **non appliqué** |
| Chiffrement au repos et en transit | `[…]` (HTTPS à partir de la version déployée) |
| Sauvegarde chiffrée | **non pris en charge par le script** |
| Journalisation sans donnée personnelle | **existe** (référence de compte hachée, pas d'email ni d'IP) |
| Test d'intrusion | **non réalisé** |

## 10. Analyse d'impact

| Question | Réponse |
|---|---|
| Une analyse d'impact est-elle requise ? | `[…]` (à trancher par la banque : profilage, décision de crédit, volume) |
| Risques identifiés | voir `registre_risques_residuels.md` |
| Mesures de réduction | mêmes documents |

## 11. Validation

| Rôle | Nom | Date | Visa |
|---|---|---|---|
| Responsable de traitement | `[…]` | `[…]` | `[…]` |
| Délégué à la protection des données | `[…]` | `[…]` | `[…]` |
| Conformité | `[…]` | `[…]` | `[…]` |
| RSSI | `[…]` | `[…]` | `[…]` |

**Avertissement** : ce modèle décrit ce que le code contient au 27 novembre 2026.
Il ne constitue ni une déclaration, ni un avis juridique. Tant que les champs
`[…]` ne sont pas renseignés et le récépissé obtenu, le traitement n'est pas
déclaré.
