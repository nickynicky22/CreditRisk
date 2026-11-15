-- =============================================================================
-- 0004_lot2_doublon_client_rollback.sql — restaure CR-2026-000004
--
-- Reinsère la fiche et ses six lignes filles depuis `backup_lot2_20261101`,
-- telles qu'elles étaient avant 0004. Le schéma de sauvegarde est conservé :
-- il reste la preuve de l'état d'origine.
--
-- Ne fait rien si la fiche existe déjà. Les lignes d'audit de 0004 ne sont pas
-- supprimées : elles racontent une opération qui a bien eu lieu.
-- =============================================================================
BEGIN;

DO $$
DECLARE
    fiche UUID;
    cols  TEXT;
    t     TEXT;
BEGIN
    SELECT id INTO fiche FROM backup_lot2_20261101.customers
    WHERE customer_number = 'CR-2026-000004';

    IF fiche IS NULL THEN
        RAISE NOTICE 'Aucune sauvegarde de CR-2026-000004 : rien à restaurer.';
        RETURN;
    END IF;

    IF EXISTS (SELECT 1 FROM customers WHERE id = fiche) THEN
        RAISE NOTICE 'CR-2026-000004 existe déjà : restauration ignorée.';
        RETURN;
    END IF;

    -- Les colonnes générées (par exemple customer_income.income_gap_fcfa) ne
    -- peuvent pas être insérées : la liste est donc construite sur les seules
    -- colonnes non générées, dans l'ordre de la table.
    SELECT string_agg(quote_ident(column_name), ', ' ORDER BY ordinal_position)
      INTO cols
      FROM information_schema.columns
     WHERE table_schema = 'public' AND table_name = 'customers'
       AND is_generated = 'NEVER';

    EXECUTE format(
        'INSERT INTO customers (%s) SELECT %s FROM backup_lot2_20261101.customers',
        cols, cols
    );

    FOREACH t IN ARRAY ARRAY[
        'customer_addresses', 'customer_employment', 'customer_expenses',
        'customer_household', 'customer_income', 'customer_liabilities'
    ]
    LOOP
        SELECT string_agg(quote_ident(column_name), ', ' ORDER BY ordinal_position)
          INTO cols
          FROM information_schema.columns
         WHERE table_schema = 'public' AND table_name = t
           AND is_generated = 'NEVER';

        EXECUTE format(
            'INSERT INTO %I (%s) SELECT %s FROM backup_lot2_20261101.%I WHERE customer_id = $1',
            t, cols, cols, t
        ) USING fiche;
    END LOOP;
END $$;

COMMIT;
