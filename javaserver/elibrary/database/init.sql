SELECT 'CREATE DATABASE elibrary WITH ENCODING ''UTF8'''
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'elibrary')
\gexec

\connect elibrary

CREATE TABLE IF NOT EXISTS books (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    description TEXT,
    author TEXT,
    translator TEXT,
    language VARCHAR(16),
    alias TEXT,
    resource_type VARCHAR(20) NOT NULL,
    category TEXT,
    publisher TEXT,
    edition TEXT,
    published_year SMALLINT,
    isbn VARCHAR(20),
    format VARCHAR(20),
    storage_key TEXT NOT NULL,
    cover_key TEXT,
    size_bytes BIGINT NOT NULL CHECK (size_bytes >= 0),
    sha256 CHAR(64),
    read_status VARCHAR(20) NOT NULL DEFAULT 'unread',
    progress_page INTEGER CHECK (progress_page IS NULL OR progress_page >= 0),
    progress_percent NUMERIC(5,2) CHECK (progress_percent IS NULL OR progress_percent BETWEEN 0 AND 100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT books_resource_type_check CHECK (resource_type IN ('book', 'exercise', 'lecture')),
    CONSTRAINT books_read_status_check CHECK (read_status IN ('unread', 'reading', 'completed', 'paused'))
);

ALTER TABLE books DROP COLUMN IF EXISTS original_name;
ALTER TABLE books ADD COLUMN IF NOT EXISTS cover_key TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS uq_books_storage_key ON books (storage_key);
CREATE INDEX IF NOT EXISTS idx_books_title ON books (title);
CREATE INDEX IF NOT EXISTS idx_books_category ON books (category);
CREATE INDEX IF NOT EXISTS idx_books_read_status ON books (read_status);

CREATE TABLE IF NOT EXISTS tags (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS book_tags (
    book_id UUID NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    tag_id UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (book_id, tag_id)
);

CREATE INDEX IF NOT EXISTS idx_book_tags_tag_id ON book_tags (tag_id);
