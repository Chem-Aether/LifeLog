CREATE TABLE IF NOT EXISTS bill_account (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(40),
    opening_balance NUMERIC(14, 2) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bill_category (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    parent_id BIGINT REFERENCES bill_category(id) ON DELETE RESTRICT,
    sort_order INTEGER NOT NULL DEFAULT 0,
    icon TEXT NOT NULL DEFAULT '🏷️',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_bill_category_root ON bill_category(name) WHERE parent_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_bill_category_child ON bill_category(parent_id, name) WHERE parent_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS bill_transaction (
    id BIGSERIAL PRIMARY KEY,
    occurred_at TIMESTAMP NOT NULL,
    amount NUMERIC(14,2) NOT NULL CHECK (amount > 0),
    from_account_id BIGINT REFERENCES bill_account(id) ON DELETE RESTRICT,
    to_account_id BIGINT REFERENCES bill_account(id) ON DELETE RESTRICT,
    counterparty VARCHAR(200) NOT NULL DEFAULT '',
    description VARCHAR(500) NOT NULL DEFAULT '',
    category_id BIGINT REFERENCES bill_category(id) ON DELETE RESTRICT,
    remark TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_bill_flow CHECK ((from_account_id IS NOT NULL OR to_account_id IS NOT NULL) AND (from_account_id IS NULL OR to_account_id IS NULL OR from_account_id <> to_account_id))
);
CREATE INDEX IF NOT EXISTS idx_bill_transaction_occurred_at ON bill_transaction(occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_bill_transaction_from_account ON bill_transaction(from_account_id);
CREATE INDEX IF NOT EXISTS idx_bill_transaction_to_account ON bill_transaction(to_account_id);
CREATE INDEX IF NOT EXISTS idx_bill_transaction_category ON bill_transaction(category_id);

-- Keep the previous row for every committed change so accidental edits and deletes can be reconstructed.
CREATE TABLE IF NOT EXISTS bill_audit_log (
    id BIGSERIAL PRIMARY KEY,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    transaction_id BIGINT NOT NULL,
    table_name TEXT NOT NULL,
    operation TEXT NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    row_id BIGINT NOT NULL,
    old_row JSONB,
    new_row JSONB,
    database_user TEXT NOT NULL,
    application_name TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bill_audit_log_row ON bill_audit_log(table_name, row_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_bill_audit_log_changed_at ON bill_audit_log(changed_at DESC);

CREATE OR REPLACE FUNCTION record_bill_audit() RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO bill_audit_log(transaction_id, table_name, operation, row_id,
                               old_row, new_row, database_user, application_name)
    VALUES (txid_current(), TG_TABLE_NAME, TG_OP,
            CASE WHEN TG_OP = 'DELETE' THEN OLD.id ELSE NEW.id END,
            CASE WHEN TG_OP IN ('UPDATE', 'DELETE') THEN to_jsonb(OLD) ELSE NULL END,
            CASE WHEN TG_OP IN ('INSERT', 'UPDATE') THEN to_jsonb(NEW) ELSE NULL END,
            session_user, current_setting('application_name', true));
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE audited_table TEXT;
BEGIN
    FOREACH audited_table IN ARRAY ARRAY['bill_account', 'bill_category', 'bill_transaction'] LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid = audited_table::regclass AND tgname = 'trg_bill_audit'
        ) THEN
            EXECUTE format('CREATE TRIGGER trg_bill_audit AFTER INSERT OR UPDATE OR DELETE ON %I '
                        || 'FOR EACH ROW EXECUTE FUNCTION record_bill_audit()', audited_table);
        END IF;
    END LOOP;
END;
$$;
