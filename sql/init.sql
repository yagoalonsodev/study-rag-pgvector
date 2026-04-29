CREATE EXTENSION IF NOT EXISTS vector;

-- Tabla de documentos (1 fila por PDF)
CREATE TABLE IF NOT EXISTS documents (
  id BIGSERIAL PRIMARY KEY,
  source TEXT NOT NULL,
  file_name TEXT NOT NULL,
  content_sha256 TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Ajusta DIM si cambias el modelo de embeddings
-- nomic-embed-text -> 768 dims
CREATE TABLE IF NOT EXISTS chunks (
  id BIGSERIAL PRIMARY KEY,
  document_id BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  chunk_index INT NOT NULL,
  content TEXT NOT NULL,
  embedding vector(768) NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS chunks_document_id_idx ON chunks(document_id);

-- Para ivfflat necesitas ANALYZE y un número mínimo de filas; igual lo creamos.
CREATE INDEX IF NOT EXISTS chunks_embedding_ivfflat_cos_idx
  ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

