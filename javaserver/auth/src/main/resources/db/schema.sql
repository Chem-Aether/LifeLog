CREATE TABLE IF NOT EXISTS app_user (
  user_id BIGSERIAL PRIMARY KEY,
  account VARCHAR(50) NOT NULL,
  user_name VARCHAR(50),
  password VARCHAR(100) NOT NULL,
  role VARCHAR(30) NOT NULL DEFAULT 'MEMBER',
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  create_time TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  update_time TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uk_app_user_account UNIQUE (account),
  CONSTRAINT chk_app_user_role CHECK (role IN ('ADMIN', 'MEMBER', 'VISITOR'))
);

CREATE TABLE IF NOT EXISTS auth_session (
  session_id VARCHAR(36) PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_auth_session_user_id ON auth_session(user_id);
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Audit committed row changes for recovery. The audit table itself is not audited.
CREATE TABLE IF NOT EXISTS app_audit_log (
    id BIGSERIAL PRIMARY KEY,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    transaction_id BIGINT NOT NULL,
    table_name TEXT NOT NULL,
    operation TEXT NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    row_key JSONB NOT NULL,
    old_row JSONB,
    new_row JSONB,
    database_user TEXT NOT NULL,
    application_name TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_app_audit_log_row ON app_audit_log(table_name, row_key, id DESC);
CREATE INDEX IF NOT EXISTS idx_app_audit_log_changed_at ON app_audit_log(changed_at DESC);

CREATE OR REPLACE FUNCTION record_app_audit() RETURNS TRIGGER AS $$
DECLARE before_row JSONB;
DECLARE after_row JSONB;
DECLARE key_row JSONB;
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN before_row := to_jsonb(OLD); END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') THEN after_row := to_jsonb(NEW); END IF;
    key_row := CASE WHEN TG_OP = 'DELETE' THEN before_row ELSE after_row END;
    IF TG_TABLE_NAME = 'app_user' THEN
        before_row := before_row - 'password';
        after_row := after_row - 'password';
        key_row := jsonb_build_object('user_id', key_row->'user_id');
    ELSIF TG_TABLE_NAME = 'auth_session' THEN
        key_row := jsonb_build_object('session_id_sha256', encode(digest(key_row->>'session_id', 'sha256'), 'hex'));
        before_row := before_row - 'session_id';
        after_row := after_row - 'session_id';
    ELSE
        key_row := key_row - ARRAY(SELECT jsonb_object_keys(key_row) EXCEPT SELECT a.attname
            FROM pg_index i JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=ANY(i.indkey)
            WHERE i.indrelid=TG_RELID AND i.indisprimary);
    END IF;
    INSERT INTO app_audit_log(transaction_id,table_name,operation,row_key,old_row,new_row,database_user,application_name)
    VALUES (txid_current(),TG_TABLE_NAME,TG_OP,key_row,before_row,after_row,session_user,current_setting('application_name',true));
    RETURN COALESCE(NEW,OLD);
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE audited_table TEXT;
BEGIN
    FOREACH audited_table IN ARRAY ARRAY['app_user','auth_session'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid=audited_table::regclass AND tgname='trg_app_audit') THEN
            EXECUTE format('CREATE TRIGGER trg_app_audit AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION record_app_audit()', audited_table);
        END IF;
    END LOOP;
END;
$$;
