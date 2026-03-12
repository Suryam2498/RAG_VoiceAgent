from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from models.schemas import VoiceResponse, VoiceTranscriptionResponse
from rag_pipeline import get_pipeline
from utils.rate_limiter import rate_limit

router = APIRouter(tags=["voice"])


@router.post("/voice-transcribe", response_model=VoiceTranscriptionResponse, dependencies=[Depends(rate_limit)])
async def voice_transcribe(audio: UploadFile = File(...)) -> VoiceTranscriptionResponse:
    pipeline = get_pipeline()
    try:
        transcription = await pipeline.transcribe_audio(audio)
        return VoiceTranscriptionResponse(transcription=transcription)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice transcription failed: {exc}") from exc


@router.post("/voice-question", response_model=VoiceResponse, dependencies=[Depends(rate_limit)])
async def voice_question(audio: UploadFile = File(...)) -> VoiceResponse:
    pipeline = get_pipeline()
    try:
        return await pipeline.voice_question(audio)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice pipeline failed: {exc}") from exc
