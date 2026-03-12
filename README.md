# Enterprise RAG System

Production-style Retrieval Augmented Generation system with document upload, vector indexing, text and voice question support, and Groq-based summarized answers.

## Stack

- Backend: FastAPI (Python)
- Frontend: React (Next.js) + Tailwind UI + Axios
- LLM: Groq (`llama3-70b-8192`)
- Embeddings: `BAAI/bge-small-en-v1.5`
- Vector DB: Qdrant
- Speech-to-Text: faster-whisper
- Caching + rate control: Redis

## Backend Structure

```text
backend/
├── main.py
├── config.py
├── rag_pipeline.py
├── groq_client.py
├── embeddings.py
├── vector_store.py
├── chunker.py
├── document_loader.py
├── routes/
│   ├── upload.py
│   ├── ask.py
│   └── voice.py
├── models/
│   └── schemas.py
└── utils/
	├── logging.py
	└── rate_limiter.py
```

## Frontend Structure

```text
frontend/
├── app/
│   ├── layout.tsx
│   ├── page.tsx
│   └── globals.css
├── components/
│   ├── Upload.tsx
│   ├── QuestionBox.tsx
│   ├── VoiceInput.tsx
│   └── AnswerPanel.tsx
└── lib/
	├── api.ts
	└── types.ts
```

## APIs

- `POST /upload`: Upload PDF, DOCX, TXT and index to Qdrant.
- `POST /ask`: Text question to RAG pipeline.
- `POST /voice-question`: Audio question -> transcription -> RAG.
- `GET /documents`: Indexed document summary.
- `GET /healthz`: Health check.

## RAG Workflow

1. Upload document.
2. Extract text (PyMuPDF / python-docx / TXT parser).
3. Chunk with `chunk_size=800`, `chunk_overlap=150`.
4. Generate embeddings (`BAAI/bge-small-en-v1.5`, vector size 384).
5. Upsert to Qdrant collection `enterprise_rag_docs`.
6. Ask question by text or voice.
7. Retrieve top-5 chunks from Qdrant.
8. Prompt Groq model `llama3-70b-8192` for concise summarized answer.

## Local Run

### 1) Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn main:app --reload --port 8000
```

### 2) Frontend

```powershell
cd frontend
copy .env.local.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`.

## Environment

Set these in `backend/.env`:

```env
GROQ_API_KEY=your_key
GROQ_MODEL=llama3-70b-8192
EMBEDDING_MODEL_NAME=BAAI/bge-small-en-v1.5
QDRANT_COLLECTION=enterprise_rag_docs
```

Optional tuning:

- `TOP_K=5`
- `CHUNK_SIZE=800`
- `CHUNK_OVERLAP=150`
- `RATE_LIMIT_PER_MINUTE=60`
