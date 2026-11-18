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
