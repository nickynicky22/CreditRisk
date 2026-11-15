-- =============================================================================
-- 0002_lot2_teg_identite_etats.sql — LOT 2 (calculs et cycle de vie)
--
-- Prérequis : 0001_p0_correctifs.sql (fees_fcfa, insurance_fcfa,
-- proposed_taeg_percent, login_attempts). Les ADD COLUMN IF NOT EXISTS ci-dessous
-- tolèrent une base où 0001 aurait été partiellement appliquée.
--
-- Contenu :
--   * loan_applications : commission_fcfa, other_fees_fcfa (le TEG déduit du net
--     tous les frais payés à l'origine) ;
--   * loan_applications.status : passage au vocabulaire canonique (9 statuts) ;
--   * application_status_transitions : journal des changements de statut ;
--   * trg_application_status_guard : refuse tout changement de statut non
--     journalisé et toute modification d'un dossier clos ;
--   * customer_identification : numéro normalisé + unicité (client unique).
--
-- Transactionnel : en cas d'erreur (doublon d'identité, statut inconnu), RIEN
-- n'est appliqué. Retour arrière : 0002_lot2_teg_identite_etats_rollback.sql
--
-- Exécution : psql -U <proprietaire> -d creditrisk_ai \
--                 -f scripts/migrations/0002_lot2_teg_identite_etats.sql
-- =============================================================================
BEGIN;

-- ---------------------------------------------------------------------------
-- 1. Composantes du TEG (frais, commissions, autres frais)
-- ---------------------------------------------------------------------------
ALTER TABLE loan_applications ADD COLUMN IF NOT EXISTS fees_fcfa          NUMERIC(14, 2) NOT NULL DEFAULT 0;
ALTER TABLE loan_applications ADD COLUMN IF NOT EXISTS insurance_fcfa     NUMERIC(14, 2) NOT NULL DEFAULT 0;
ALTER TABLE loan_applications ADD COLUMN IF NOT EXISTS commission_fcfa    NUMERIC(14, 2) NOT NULL DEFAULT 0;
ALTER TABLE loan_applications ADD COLUMN IF NOT EXISTS other_fees_fcfa    NUMERIC(14, 2) NOT NULL DEFAULT 0;
ALTER TABLE loan_applications ADD COLUMN IF NOT EXISTS proposed_taeg_percent NUMERIC(5, 2);

COMMENT ON COLUMN loan_applications.commission_fcfa IS
    'Commissions payées à l''origine (FCFA) — déduites du net pour le calcul du TEG.';
COMMENT ON COLUMN loan_applications.other_fees_fcfa IS
    'Autres frais payés à l''origine (FCFA) — déduits du net pour le calcul du TEG.';

-- ---------------------------------------------------------------------------
-- 2. Statuts : vocabulaire canonique
-- ---------------------------------------------------------------------------
-- Suppression dynamique : le nom de la contrainte dépend de la façon dont la
-- base a été créée (script initial ou create_all).
DO $$
DECLARE c RECORD;
BEGIN
    FOR c IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'loan_applications'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid) ILIKE '%status%'
    LOOP
        EXECUTE format('ALTER TABLE loan_applications DROP CONSTRAINT %I', c.conname);
    END LOOP;
END $$;

UPDATE loan_applications
SET status = CASE status
        WHEN 'submitted'                 THEN 'en_analyse'
        WHEN 'kyc_pending'               THEN 'incomplet'
        WHEN 'kyc_incomplete'            THEN 'incomplet'
        WHEN 'fraud_review'              THEN 'en_revue'
        WHEN 'bic_review'                THEN 'en_revue'
        WHEN 'under_review'              THEN 'en_revue'
        WHEN 'manual_review'             THEN 'en_revue'
        WHEN 'approved'                  THEN 'approuve'
        WHEN 'approved_with_conditions'  THEN 'approuve'
        WHEN 'declined'                  THEN 'refuse'
        WHEN 'fraud_hold'                THEN 'suspendu'
        WHEN 'compliance_hold'           THEN 'suspendu'
        WHEN 'cancelled'                 THEN 'annule'
        ELSE status
    END
WHERE status NOT IN (
    'brouillon', 'incomplet', 'en_analyse', 'en_revue', 'en_attente_validation',
    'approuve', 'refuse', 'suspendu', 'annule'
);

DO $$
DECLARE restant RECORD;
BEGIN
    SELECT status, count(*) AS n INTO restant
    FROM loan_applications
    WHERE status NOT IN (
        'brouillon', 'incomplet', 'en_analyse', 'en_revue', 'en_attente_validation',
        'approuve', 'refuse', 'suspendu', 'annule'
    )
    GROUP BY status LIMIT 1;
    IF FOUND THEN
        RAISE EXCEPTION 'Statut inconnu en base : % (%). Corrigez ces dossiers avant migration.',
            restant.status, restant.n;
    END IF;
END $$;

ALTER TABLE loan_applications
    ADD CONSTRAINT ck_loan_applications_status CHECK (status IN (
        'brouillon', 'incomplet', 'en_analyse', 'en_revue', 'en_attente_validation',
        'approuve', 'refuse', 'suspendu', 'annule'
    ));

COMMENT ON COLUMN loan_applications.status IS
    'Statut du dossier — vocabulaire fermé, transitions contrôlées par application_status_transitions.';

-- ---------------------------------------------------------------------------
-- 3. Journal des transitions
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS application_status_transitions (
    id                  BIGSERIAL PRIMARY KEY,
    loan_application_id UUID        NOT NULL REFERENCES loan_applications (id) ON DELETE CASCADE,
    from_status         VARCHAR(30),
    to_status           VARCHAR(30) NOT NULL,
    actor_id            UUID        NOT NULL REFERENCES users (id),
    reason              TEXT        NOT NULL,
    request_id          VARCHAR(64),
    transaction_id      BIGINT      NOT NULL,
    occurred_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_status_transitions_application
    ON application_status_transitions (loan_application_id, occurred_at DESC);

COMMENT ON TABLE application_status_transitions IS
    'Journal des changements de statut (qui, quand, motif). Une ligne par transition, écrite dans la même transaction que la mise à jour.';

-- Droits du rôle applicatif : table et séquence créées APRÈS grants.sql. Sans
-- eux, toute transition de statut échoue en « permission denied » et le
-- déclencheur transforme l'échec en refus de transition non journalisée.
DO $$
BEGIN
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'creditrisk_app') THEN
        EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON application_status_transitions TO creditrisk_app';
        EXECUTE 'GRANT USAGE, SELECT ON SEQUENCE application_status_transitions_id_seq TO creditrisk_app';
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 4. Garde-fous
-- ---------------------------------------------------------------------------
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

-- ---------------------------------------------------------------------------
-- 5. Client unique : clé d'identité normalisée
-- ---------------------------------------------------------------------------
ALTER TABLE customer_identification
    ADD COLUMN IF NOT EXISTS document_number_normalized VARCHAR(80)
    GENERATED ALWAYS AS (upper(regexp_replace(document_number, '[^A-Za-z0-9]', '', 'g'))) STORED;

-- Aucune fiche ne doit être perdue : les doublons sont signalés et bloquent la
-- migration. La fusion de fiches est une décision métier, pas une opération SQL.
DO $$
DECLARE doublon RECORD;
BEGIN
    SELECT document_type, document_number_normalized, count(*) AS n
    INTO doublon
    FROM customer_identification
    GROUP BY document_type, document_number_normalized
    HAVING count(*) > 1
    LIMIT 1;

    IF FOUND THEN
        RAISE EXCEPTION
            'Doublon de pièce détecté : type % numéro normalisé « % » (% fiches). Fusionnez ces fiches avant la migration.',
            doublon.document_type, doublon.document_number_normalized, doublon.n;
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_identification_document
    ON customer_identification (document_type, document_number_normalized);

COMMIT;
