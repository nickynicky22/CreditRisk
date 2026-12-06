# Livrable 6 — Wireframes

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.7.

Wireframes basse fidélité : structure, hiérarchie et zones d'action, sans
couleur ni typographie définitive. Les maquettes haute fidélité sont dans le
livrable 7 et le prototype HTML.

Convention : `[ ]` bouton, `( )` champ, `▸` navigation, `▤` tableau,
`◐` indicateur.

---

## 1. Connexion

```
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│   CreditRisk AI                                              │
│   ANALYSE DE RISQUE DE CRÉDIT                                │
│                                                              │
│   ┌────────────────────────────────────────────────────┐     │
│   │  Adresse e-mail                                    │     │
│   │  (______________________________________________)  │     │
│   │                                                    │     │
│   │  Mot de passe                                      │     │
│   │  (______________________________________________)  │     │
│   │                                                    │     │
│   │  [ Se connecter ]                                  │     │
│   │                                                    │     │
│   │  Code de vérification (si MFA)                     │     │
│   │  (______)                                          │     │
│   └────────────────────────────────────────────────────┘     │
│                                                              │
│   Accès réservé. Toute tentative est journalisée.            │
└──────────────────────────────────────────────────────────────┘
```

---

## 2. Tableau de bord

```
┌────────────────────────────────────────────────────────────────────┐
│ CreditRisk AI      ▸Tableau de bord  Clients  Demandes  Rapports   │
│                    Méthode                        analyste  [sortie]│
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  Vue d'ensemble                                   décembre 2026    │
│                                                                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐              │
│  │ ◐ 42     │ │ ◐ 18     │ │ ◐ 3,2 j  │ │ ◐ 61 %   │              │
│  │ en cours │ │ décisions│ │ délai    │ │ accord   │              │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘              │
│                                                                    │
│  Répartition par statut                  Derniers dossiers         │
│  ┌────────────────────────────┐          ┌───────────────────────┐ │
│  │ brouillon      ██          │          │ KOUAME  1,5 M  revue  │ │
│  │ en analyse     █████       │          │ SOTRA   8,0 M  attente│ │
│  │ en revue       ███         │          │ BAKAYO  0,5 M  refusé │ │
│  │ approuvé       ██████      │          │ ...                   │ │
│  └────────────────────────────┘          └───────────────────────┘ │
│                                                                    │
│  [+ Nouveau client]   [+ Nouvelle demande]                         │
└────────────────────────────────────────────────────────────────────┘
```

---

## 3. Liste des clients

```
┌────────────────────────────────────────────────────────────────────┐
│ Clients                                            [+ Nouveau]    │
├────────────────────────────────────────────────────────────────────┤
│ (Rechercher un nom, un identifiant, un RCCM)                       │
│ Type : (Tous ▾)   Agence : (Toutes ▾)                              │
├────────────────────────────────────────────────────────────────────┤
│ Nom                │ Type │ Agence │ Complétude │ Créé le          │
├────────────────────┼──────┼────────┼────────────┼──────────────────┤
│ KOUAME Aya         │ PP   │ ABJ-1  │ ████ 100 % │ 02/12/2026       │
│ SOTRA CI           │ PM   │ ABJ-2  │ ██   60 %  │ 01/12/2026       │
│ BAKAYO Ibrahim     │ PP   │ YAM-1  │ ███  80 %  │ 30/11/2026       │
├────────────────────────────────────────────────────────────────────┤
│ Page 1 sur 12                                       [<] [>]        │
└────────────────────────────────────────────────────────────────────┘
```

---

## 4. Formulaire client (personne morale)

```
┌────────────────────────────────────────────────────────────────────┐
│ ← Clients / Nouveau client                                         │
│                                                                    │
│ Type :  (•) Personne morale   ( ) Personne physique                │
│                                                                    │
│ ▾ Identification                                                   │
│   Raison sociale (____________________)  RCCM (______________)     │
│   Forme juridique (SA ▾)  Secteur (BTP ▾)  Effectif (____)          │
│   Date de création (__/__/____)  Ancienneté calculée : 36 mois      │
│                                                                    │
│ ▾ États financiers                                                 │
│   Exercice (2025)  CA (__________)  EBITDA (________)              │
│   Dette nette (________)  Fonds propres (________)                 │
│   Total bilan (________)  [Ajouter un exercice]                    │
│                                                                    │
│ ▾ Donneurs d'ordre                                                 │
│   Client 1 (____________) part (__ %)  [+ Ajouter]                 │
│                                                                    │
│ ▾ Dirigeants                                                       │
│   Nom (____________)  Fonction (____________)  Part (__ %)         │
│                                                                    │
│   Complétude : ██████░░░░ 60 %                                     │
│   Manque : bilan 2024, 2 donneurs d'ordre                          │
│                                                                    │
│                               [Annuler]  [Enregistrer le client]   │
└────────────────────────────────────────────────────────────────────┘
```

---

## 5. Détail du dossier — synthèse

```
┌────────────────────────────────────────────────────────────────────┐
│ ← Demandes / SOTRA CI                          [en revue]          │
│ Crédit d'investissement · 8 000 000 FCFA · 36 mois                 │
├────────────────────────────────────────────────────────────────────┤
│  ◐ DTI 0,29     ◐ PTI 0,22     ◐ DSCR 1,41     ◐ TAEG 12,8 %       │
│                                                                    │
│  ▸Synthèse  Étapes  Règles  Dérogations  Garanties  Historique     │
├────────────────────────────────────────────────────────────────────┤
│  Décision du moteur                                                │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │ 12 règles évaluées · 11 conformes · 1 non bloquante          │  │
│  │ Concentration clients : 54 % > 50 %        [signal]          │  │
│  │ Version : PM-2026.1 · approuvée le — (draft)                 │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  Points d'attention                                                │
│  • Deux exercices fournis sur trois demandés                       │
│  • Garantie : nantissement de matériel, expertise du 12/11/2026    │
│                                                                    │
│  [Transmettre au comité]   [Demander une dérogation]               │
└────────────────────────────────────────────────────────────────────┘
```

---

## 6. Panneau de décision (comité)

```
┌────────────────────────────────────────────────────────────────────┐
│ Décision du comité                                                 │
├────────────────────────────────────────────────────────────────────┤
│  (•) Approuver      ( ) Approuver sous conditions                  │
│  ( ) Refuser        ( ) Renvoyer pour complément                   │
│                                                                    │
│  Motif / justification *                                           │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                                                              │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  Code de refus * (obligatoire si refus)                            │
│  (R01 ▾)  Endettement excessif (DTI > seuil)                       │
│                                                                    │
│  Contrôles avant enregistrement :                                  │
│  ✓ Vous n'êtes pas le saisisseur                                   │
│  ✓ Vous n'êtes pas l'instructeur                                   │
│  ✓ Dossier dans votre agence                                       │
│  ✓ TAEG 12,8 % ≤ plafond 14 %                                      │
│                                                                    │
│                              [Annuler]  [Enregistrer la décision]  │
└────────────────────────────────────────────────────────────────────┘
```

---

## 7. Journal / audit

```
┌────────────────────────────────────────────────────────────────────┐
│ Historique du dossier                                              │
├────────────────────────────────────────────────────────────────────┤
│ Date        │ Acteur        │ De            │ Vers          │ Motif│
├─────────────┼───────────────┼───────────────┼───────────────┼──────┤
│ 02/12 09:12 │ analyste.ci   │ brouillon     │ en_analyse    │ —    │
│ 02/12 09:40 │ moteur        │ en_analyse    │ en_revue      │ 9 ét.│
│ 03/12 11:05 │ superviseur   │ en_revue      │ attente_valid.│ —    │
│ 03/12 11:20 │ comite        │ attente_valid.│ approuve      │ —    │
├────────────────────────────────────────────────────────────────────┤
│ Chaîne d'audit : ✓ 1 248 entrées vérifiées                         │
│ Version appliquée : PM-2026.1 · instantané du 02/12/2026           │
└────────────────────────────────────────────────────────────────────┘
```

---

## 8. Principes de structure

| Principe | Application |
|---|---|
| Une action principale par écran | Bouton primaire unique |
| Contexte toujours visible | Bandeau client / dossier |
| Chiffres en police tabulaire | Montants, ratios, dates |
| Erreur au bon endroit | Message sous le champ, pas en haut de page |
| Pas de modale pour une décision | Panneau latéral ou section dédiée |
| Accessibilité | Contraste AA, focus visible, libellés explicites |
| Densité | Tableaux compacts, pas de cartes décoratives |
