BEGIN;
CREATE SCHEMA IF NOT EXISTS monthly_etl;
CREATE TABLE IF NOT EXISTS monthly_etl.report_revision (
    property_code text NOT NULL,
    report_month date NOT NULL CHECK (extract(day FROM report_month) = 1),
    revision integer NOT NULL CHECK (revision > 0),
    billing numeric(16,2) NOT NULL CHECK (billing >= 0),
    collections numeric(16,2) NOT NULL CHECK (collections >= 0),
    closing_arrears numeric(16,2) NOT NULL CHECK (closing_arrears >= 0),
    loaded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (property_code, report_month, revision)
);

CREATE OR REPLACE VIEW monthly_etl.current_report AS
SELECT DISTINCT ON (property_code, report_month) *
FROM monthly_etl.report_revision
ORDER BY property_code, report_month, revision DESC;

CREATE OR REPLACE FUNCTION monthly_etl.load_report(
    p_property text, p_month date, p_revision integer,
    p_billing numeric, p_collections numeric, p_arrears numeric
) RETURNS text LANGUAGE plpgsql AS $$
DECLARE latest monthly_etl.report_revision%ROWTYPE;
BEGIN
    -- Serialize competing uploads for the same property and month.
    PERFORM pg_advisory_xact_lock(hashtext(p_property), p_month - DATE '2000-01-01');
    SELECT * INTO latest FROM monthly_etl.current_report
    WHERE property_code = p_property AND report_month = p_month;
    IF FOUND THEN
        IF p_revision < latest.revision THEN
            RETURN 'stale';
        ELSIF p_revision = latest.revision THEN
            IF ROW(p_billing, p_collections, p_arrears)
                IS NOT DISTINCT FROM ROW(latest.billing, latest.collections, latest.closing_arrears) THEN
                RETURN 'duplicate';
            END IF;
            RAISE EXCEPTION 'Revision % already exists with different values', p_revision;
        END IF;
    END IF;
    INSERT INTO monthly_etl.report_revision
        (property_code, report_month, revision, billing, collections, closing_arrears)
    VALUES (p_property, p_month, p_revision, p_billing, p_collections, p_arrears);
    RETURN CASE WHEN latest.revision IS NULL THEN 'inserted' ELSE 'corrected' END;
END;
$$;
COMMIT;
