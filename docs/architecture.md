# Architecture Notes

## Data Flow
1. Upload PDF into object storage.
2. Ingestion worker extracts text and chunk metadata.
3. Embeddings generated and stored in Qdrant.
4. Chat query retrieves top-k chunks.
5. LLM generates grounded answer with citations.
6. Answer streams to UI over WebSocket.

## Current MVP State
- Chat endpoints are scaffolded.
- Retrieval currently returns placeholder chunks.
- Voice endpoint is a placeholder channel.

## Target Integrations
- Qdrant similarity search in `backend/app/services/rag_service.py`
- Provider-backed generation in `backend/app/services/llm_service.py`
- Duplex STT/TTS pipeline in `backend/app/api/routes/voice.py`
