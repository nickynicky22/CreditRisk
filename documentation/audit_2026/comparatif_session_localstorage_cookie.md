# Session : `localStorage` contre cookie `HttpOnly` + CSRF

**Date** : 29 octobre 2026
**Constat préalable** : l'énoncé décrit un jeton stocké dans `localStorage`. Le
code actuel ne le fait **plus** : depuis la première passe du LOT 1, `/auth/login`
dépose le jeton dans un cookie `HttpOnly`, `SameSite=Strict`, `Secure` en
production ; le front n'écrit aucun jeton dans le navigateur. Le comparatif est
donc demandé *a posteriori* ; aucun changement de mécanisme n'a été fait ici.

## Comparatif

| Critère | `localStorage` + `Authorization: Bearer` | Cookie `HttpOnly` + `SameSite` + jeton CSRF |
|---|---|---|
| Vol par XSS | **Oui** : `localStorage` est lisible par tout script de la page ; le jeton peut être exfiltré et rejoué hors du navigateur. | **Non** : le cookie n'est pas accessible au JavaScript. Un XSS peut encore agir *dans* la session ouverte, mais ne peut pas emporter le jeton. |
| CSRF | Risque faible si l'API n'accepte que l'en-tête `Authorization` (un formulaire tiers ne peut pas le poser). | Risque réel : le navigateur joint le cookie automatiquement. `SameSite=Strict` le réduit fortement ; un jeton anti-CSRF explicite reste la pratique attendue. |
| Déconnexion / révocation | Suppression locale : le jeton copié reste valable jusqu'à expiration. | Même limite avec un JWT sans état ; une table de sessions permet une révocation immédiate. |
| Clients scriptés / API | Simple : en-tête portable, pas de cookie ni de CORS credentials. | Nécessite `withCredentials`, une origine CORS explicite et la gestion du cookie. |
| Complexité | Faible. | Moyenne : cookie, CORS, CSRF, expiration, tests navigateur. |
| Effort de mise en place | ~0,5 j. | ~2–3 j (dont 0,5–1 j pour le CSRF seul). |

## État réel du dépôt et risque résiduel

- Cookie `HttpOnly` + `SameSite=Strict`, `Secure` forcé en production : la
  protection XSS est acquise.
- Repli `Authorization: Bearer` conservé pour les clients scriptés ; un en-tête
  explicite prime sur le cookie.
- **Pas de jeton CSRF explicite.** `SameSite=Strict` protège tant que le front et
  l'API sont strictement sur le même site. Il ne couvre pas tous les cas
  (sous-domaines, anciens navigateurs, futures intégrations) et ne constitue pas
  une défense en profondeur défendable devant un RSSI.
- Pas de révocation serveur : la déconnexion efface le cookie, un jeton copié
  reste valable jusqu'à son expiration (30 min par défaut).

## Recommandation

**Conserver le cookie `HttpOnly`** (ne jamais revenir à `localStorage`) et ajouter :

1. un jeton anti-CSRF de type double-submit (cookie non `HttpOnly` + en-tête
   `X-CSRF-Token`) sur toutes les requêtes mutantes, ou un contrôle d'origine
   strict (`Origin`/`Referer`) en complément ;
2. une expiration d'inactivité et, à terme, une table de sessions pour révoquer
   immédiatement un jeton (départ d'un agent, incident).

**Effort estimé** : 1 à 2 jours pour le cookie + CSRF complet (déjà à moitié fait
ici), 3 à 5 jours pour la révocation serveur et les tests navigateur associés.
Le retour à `localStorage` n'est pas une option défendable : il échange une
complexité modérée contre un vol de session par XSS.
