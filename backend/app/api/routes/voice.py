from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(prefix="/v1", tags=["voice"])


@router.websocket("/voice/stream")
async def voice_stream(websocket: WebSocket) -> None:
    """Placeholder duplex channel for upcoming STT/TTS streaming integration."""
    await websocket.accept()
    try:
        while True:
            payload = await websocket.receive_text()
            await websocket.send_json(
                {
                    "type": "voice-event",
                    "content": f"Voice pipeline placeholder received: {payload}",
                }
            )
    except WebSocketDisconnect:
        return
