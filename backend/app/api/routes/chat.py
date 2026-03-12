import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.models.schemas import ChatRequest, ChatResponse
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService

router = APIRouter(prefix="/v1", tags=["chat"])

rag_service = RAGService()
llm_service = LLMService()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    session_id = request.session_id or str(uuid.uuid4())
    sources = await rag_service.retrieve(request.message)
    answer = await llm_service.generate_answer(request.message, sources)
    return ChatResponse(session_id=session_id, answer=answer, sources=sources)


@router.websocket("/chat/stream")
async def chat_stream(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            user_message = await websocket.receive_text()
            sources = await rag_service.retrieve(user_message)
            answer = await llm_service.generate_answer(user_message, sources)

            async for token in llm_service.stream_answer(answer):
                await websocket.send_json({"type": "token", "content": token})

            await websocket.send_json(
                {
                    "type": "sources",
                    "sources": [source.model_dump() for source in sources],
                }
            )
            await websocket.send_json({"type": "done"})
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({"type": "error", "error": str(exc)})
