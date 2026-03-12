# Chatbot + Voice Assistant Technical Stack (RAG from PDF)

## 1) Core Product Goal
Build a chat + voice assistant that can:
- ingest PDF documents,
- retrieve relevant chunks (RAG),
- generate grounded answers with citations,
- support text chat and voice conversation.

## 2) Recommended Stack (Production-Ready)

### Frontend
- Framework: Next.js (React + TypeScript)
- UI: Tailwind CSS + shadcn/ui
- Realtime transport: WebSocket (for streaming tokens + voice events)
- Audio handling: Web Audio API + MediaRecorder

Why: fast development, strong ecosystem, easy streaming UX.

### Backend API
- Runtime: Python 3.11+
- Framework: FastAPI
- Server: Uvicorn + Gunicorn (production)
- Async tasks: Celery + Redis (or FastAPI BackgroundTasks for MVP)

Why: best ecosystem for AI/RAG, simple API design, high performance for inference orchestration.

### LLM + Orchestration
- Orchestration: LangChain or LlamaIndex (pick one; avoid mixing both deeply)
- Model provider abstraction: LiteLLM
- Primary model choices:
  - OpenAI: gpt-4.1 / gpt-4o-mini (cost/performance balance)
  - Groq: llama-3.3-70b-versatile (fast inference)

Why: provider abstraction avoids lock-in and enables cost/performance routing.

### RAG Retrieval Layer
- Document parsing: PyMuPDF + Unstructured
- Text chunking: RecursiveCharacterTextSplitter (LangChain)
- Embeddings:
  - OpenAI text-embedding-3-large or
  - BAAI/bge-large-en-v1.5 (self-hosted)
- Vector DB:
  - Managed: Pinecone (easy production)
  - Self-hosted: Qdrant (best control/cost)
- Reranker: Cohere Rerank or bge-reranker-large

Why: retrieval quality is mostly chunking + reranking + strong embeddings.

### Voice Stack
- Speech-to-Text (STT):
  - Cloud: Deepgram / OpenAI Realtime STT
  - Self-hosted: faster-whisper
- Text-to-Speech (TTS):
  - Cloud: ElevenLabs / OpenAI TTS
  - Self-hosted: Coqui TTS
- Voice transport: WebRTC for low-latency duplex voice, fallback to WebSocket.

Why: voice UX quality depends on low latency and streaming support.

### Database + State
- Relational DB: PostgreSQL (chat history, users, sessions)
- Cache/session: Redis (conversation state, rate limits, queues)
- Object storage: S3-compatible (MinIO/AWS S3) for PDFs and artifacts

### Auth + Security
- Auth: Clerk/Auth0/Supabase Auth (pick one)
- API auth: JWT + refresh tokens
- Secrets: Doppler or cloud secret manager
- Guardrails:
  - prompt injection checks,
  - PII redaction,
  - response safety moderation.

### Observability
- Logs: structured JSON logs (loguru or structlog)
- Metrics/Tracing: OpenTelemetry + Prometheus + Grafana
- LLM tracing: Langfuse or Helicone
- Error monitoring: Sentry

### DevOps + Deployment
- Containers: Docker + Docker Compose (MVP)
- Orchestration (scale): Kubernetes (later stage)
- CI/CD: GitHub Actions
- Deployment targets:
  - Frontend: Vercel
  - API + workers: Railway/Render/Fly.io/AWS ECS
  - Vector DB: Pinecone managed or self-hosted Qdrant

## 3) Reference Architecture
1. User uploads PDF.
2. Ingestion worker extracts text, chunks, embeds, and stores vectors.
3. User asks question via chat or voice.
4. Retriever fetches top-k chunks, reranker refines to top-n.
5. LLM generates answer using retrieved context only.
6. API returns streamed answer + source citations.
7. Voice mode converts response to TTS and streams audio back.

## 4) Suggested MVP Tech Choices (Simple + Strong)
- Frontend: Next.js + Tailwind
- Backend: FastAPI
- LLM: OpenAI or Groq via LiteLLM
- Embeddings: OpenAI text-embedding-3-large
- Vector DB: Qdrant
- DB: PostgreSQL
- Cache/Queue: Redis
- STT/TTS: Deepgram + ElevenLabs
- Observability: Langfuse + Sentry
- Deployment: Vercel (frontend) + Render/Railway (backend)

## 5) Project Folder Blueprint

```text
V1/
  frontend/                # Next.js app
  backend/
    app/
      api/                 # FastAPI routes
      services/            # LLM, retrieval, voice services
      rag/                 # chunking, embedding, retriever
      models/              # pydantic schemas
      workers/             # async ingestion jobs
    tests/
  infra/
    docker/
    compose/
  docs/
    architecture.md
    api-spec.md
```

## 6) API Endpoints (Minimum)
- POST /v1/documents/upload
- POST /v1/documents/{id}/index
- POST /v1/chat
- GET  /v1/chat/{session_id}/history
- WS   /v1/chat/stream
- WS   /v1/voice/stream

## 7) Non-Functional Targets
- P95 chat response start latency: < 2.0s
- Voice round-trip latency: < 1.2s
- Citation precision: > 85% on eval set
- Uptime target: 99.9%

## 8) Evaluation Checklist
- Retrieval recall@k on your PDF corpus
- Groundedness score (answer must map to retrieved chunks)
- Hallucination rate
- Voice latency under load
- Cost per 1,000 queries

## 9) Phase Plan
- Phase 1 (Week 1-2): text chat RAG MVP
- Phase 2 (Week 3): PDF ingestion pipeline + citations + eval
- Phase 3 (Week 4): voice STT/TTS streaming
- Phase 4: auth, observability, security hardening, scaling

## 10) Notes for Your Current Workspace
- You currently have an empty V1 project folder.
- Start by scaffolding backend FastAPI + frontend Next.js first, then add RAG and voice features incrementally.
