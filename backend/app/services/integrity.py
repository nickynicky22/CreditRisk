"""
LOT 2.E — Garde-fous d'intégrité en base.

Le déclencheur ``trg_application_status_guard`` refuse :
  * toute modification de ``loan_applications.status`` qui n'a pas, dans la même
    transaction, une ligne de ``application_status_transitions`` visant ce
    nouveau statut (aucun contournement possible du service de transition) ;
  * toute modification des conditions financières d'un dossier clos
    (approuvé, refusé, annulé).

Le DDL est identique à celui de ``scripts/migrations/0002_lot2_teg_identite_etats.sql``
(duplication assumée tant que le projet n'a pas de moteur de migration : la
migration reste la source appliquée en production, ce module sert aux tests et
aux installations créées par ``Base.metadata.create_all``).
"""
from sqlalchemy import text

STATUS_GUARD_DDL = """
CREATE OR REPLACE FUNCTION enforce_application_status_guard() RETURNS trigger AS $$
BEGIN
    IF NEW.status IS DISTINCT FROM OLD.status THEN
        IF NOT EXISTS (
            SELECT 1
            FROM application_status_transitions t
            WHERE t.loan_application_id = NEW.id
              AND t.from_status IS NOT DISTINCT FROM OLD.status
              AND t.to_status = NEW.status
              AND t.transaction_id = txid_current()
        ) THEN
            RAISE EXCEPTION
                'Transition de statut non journalisée (% -> %) : utilisez le service de transition',
                OLD.status, NEW.status
                USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    -- Un dossier clos n'est plus modifiable (conditions, garanties, affectation,
    -- pièces). Seuls le statut (aucune transition sortante n'existe depuis ces
    -- états) et updated_at restent hors du contrôle : comparer les lignes
    -- entières évite d'oublier une colonne ajoutée plus tard.
    --
    -- Exception unique : le rattachement INITIAL d'une agence (NULL -> valeur),
    -- pour les dossiers hérités d'avant le cloisonnement. Déplacer un dossier
    -- déjà rattaché reste interdit : la colonne est exclue de la comparaison
    -- seulement lorsqu'elle était vide.
    IF OLD.status IN ('approuve', 'refuse', 'annule') AND (
           (to_jsonb(NEW) - 'status' - 'updated_at' - 'agency')
           IS DISTINCT FROM (to_jsonb(OLD) - 'status' - 'updated_at' - 'agency')
           OR (OLD.agency IS NOT NULL AND NEW.agency IS DISTINCT FROM OLD.agency)
    ) THEN
        RAISE EXCEPTION
            'Dossier cloture (statut %) : les donnees ne sont plus modifiables',
            OLD.status
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_application_status_guard ON loan_applications;
CREATE TRIGGER trg_application_status_guard
    BEFORE UPDATE ON loan_applications
    FOR EACH ROW EXECUTE FUNCTION enforce_application_status_guard();
"""


def ensure_integrity_guards(engine) -> None:
    """Installe (ou remplace) les garde-fous. Idempotent."""
    raw = engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.execute(STATUS_GUARD_DDL)
        raw.commit()
    finally:
        raw.close()
