# RAG Tutor — Búsqueda semántica en PDFs con pgvector y Ollama

Asistente de estudio basado en RAG (Retrieval-Augmented Generation) para consultar apuntes en PDF. Extrae y fragmenta documentos, genera embeddings, los almacena en PostgreSQL con extensión pgvector y responde preguntas citando la fuente y el fragmento relevante. Stack 100% local con Ollama y Docker Compose.

---

## Casos de uso

- **Tutor de asignatura**: responde dudas citando PDF + página + fragmento
- **Resumen por tema**: «resume el Tema 3 y dime 10 conceptos clave»
- **Buscador semántico**: encuentra conceptos aunque no uses las mismas palabras del PDF

## Stack

| Componente | Tecnología |
|------------|------------|
| API | FastAPI (Python) |
| Base de datos | PostgreSQL 16 + pgvector |
| Embeddings / LLM | Ollama (local) |
| Extracción PDF | PyMuPDF / pipeline propio |
| Infra | Docker Compose |

## Requisitos

- Docker Desktop
- [Ollama](https://ollama.com/) instalado y en ejecución (`ollama serve`)

## Instalación

```bash
git clone https://github.com/yagoalonsodev/study-rag-pgvector.git
cd study-rag-pgvector

cp .env.example .env
```

Instala los modelos de Ollama:

```bash
ollama pull nomic-embed-text
ollama pull llama3.2:3b
```

## Arrancar

```bash
docker compose up --build
```

API disponible en `http://localhost:8000`.

## Ingestar PDFs

1. Copia tus PDFs a `data/raw/`
2. Lanza la ingesta:

```bash
curl -X POST "http://localhost:8000/ingest?path=data/raw"
```

## Preguntar

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question":"Explícame el teorema central y dame un ejemplo.","top_k":5}'
```

## Estructura

```
study-rag-pgvector/
├── app/
│   ├── rag/           # ingest, embeddings, retrieval, LLM, API
│   ├── Dockerfile
│   └── pyproject.toml
├── sql/init.sql       # Schema pgvector
├── docker-compose.yml
├── data/raw/          # PDFs locales (gitignored)
└── .env.example
```

## Variables de entorno

Ver `.env.example` para `DATABASE_URL`, modelos Ollama, `CHUNK_SIZE`, `TOP_K`, etc.

> **Nota:** Si cambias el modelo de embeddings, puede cambiar la dimensión del vector. Ajusta `sql/init.sql` (`vector(768)` por defecto).

## Autor

**Yago Alonso** — Máster en Inteligencia Artificial y Big Data, La Salle Gràcia.
