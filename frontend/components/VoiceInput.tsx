"use client";

import { useRef, useState } from "react";

type VoiceInputProps = {
  isProcessing: boolean;
  onAudioReady: (file: File) => Promise<string>;
  onTranscriptReady: (transcript: string) => void;
};

type SpeechResult = {
  transcript: string;
};

type SpeechRecognitionLike = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: { results: ArrayLike<ArrayLike<SpeechResult>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
};

type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;

declare global {
  interface Window {
    SpeechRecognition?: SpeechRecognitionConstructor;
    webkitSpeechRecognition?: SpeechRecognitionConstructor;
  }
}

export default function VoiceInput({ isProcessing, onAudioReady, onTranscriptReady }: VoiceInputProps) {
  const [isRecording, setIsRecording] = useState(false);
  const [status, setStatus] = useState("Click microphone to ask by voice");
  const [isVoiceSupported, setIsVoiceSupported] = useState(true);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);

  const resolveMimeType = () => {
    const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/wav"];
    for (const candidate of candidates) {
      if (MediaRecorder.isTypeSupported(candidate)) {
        return candidate;
      }
    }
    return "";
  };

  const mimeTypeToExtension = (mimeType: string) => {
    if (mimeType.includes("webm")) {
      return "webm";
    }
    if (mimeType.includes("mp4")) {
      return "mp4";
    }
    if (mimeType.includes("wav")) {
      return "wav";
    }
    return "bin";
  };

  const startSpeechRecognition = () => {
    const Recognition = window.SpeechRecognition ?? window.webkitSpeechRecognition;
    if (!Recognition) {
      return false;
    }

    const recognition = new Recognition();
    recognition.lang = "en-US";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .flatMap((result) => Array.from(result))
        .map((result) => result.transcript)
        .join(" ")
        .trim();

      if (!transcript) {
        setStatus("No speech detected. Try again.");
        return;
      }

      onTranscriptReady(transcript);
      setStatus(`Recognized: ${transcript}`);
    };

    recognition.onerror = (event) => {
      setStatus(`Speech recognition error: ${event.error}`);
    };

    recognition.onend = () => {
      recognitionRef.current = null;
      setIsRecording(false);
    };

    recognitionRef.current = recognition;
    recognition.start();
    setIsRecording(true);
    setStatus("Listening... speak now");
    return true;
  };

  const startRecording = async () => {
    if (typeof window === "undefined") {
      setIsVoiceSupported(false);
      setStatus("Voice recording is not supported in this browser");
      return;
    }

    if (startSpeechRecognition()) {
      return;
    }

    if (!window.MediaRecorder || !navigator.mediaDevices) {
      setIsVoiceSupported(false);
      setStatus("Voice recording is not supported in this browser");
      return;
    }

    try {
      const mimeType = resolveMimeType();
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      chunksRef.current = [];

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        const outputMimeType = recorder.mimeType || "audio/webm";
        const extension = mimeTypeToExtension(outputMimeType);
        const blob = new Blob(chunksRef.current, { type: outputMimeType });
        const file = new File([blob], `voice-${Date.now()}.${extension}`, { type: outputMimeType });
        setStatus("Transcribing voice...");
        try {
          const transcription = await onAudioReady(file);
          setStatus(`Recognized: ${transcription}`);
        } catch (error) {
          setStatus(error instanceof Error ? error.message : "Voice processing failed");
        }
      };

      recorderRef.current = recorder;
      recorder.start();
      setIsRecording(true);
      setIsVoiceSupported(true);
      setStatus("Recording... click again to stop");
    } catch {
      setStatus("Microphone permission denied or unavailable");
    }
  };

  const stopRecording = () => {
    recognitionRef.current?.stop();
    recognitionRef.current = null;
    recorderRef.current?.stop();
    recorderRef.current = null;
    setIsRecording(false);
  };

  return (
    <section className="relative overflow-hidden rounded-2xl border border-emerald-900/60 bg-gradient-to-br from-slate-900 via-emerald-950/30 to-cyan-950/30 p-5 shadow-lg shadow-black/20">
      <div className="pointer-events-none absolute right-4 top-4 h-2.5 w-2.5 rounded-full bg-emerald-400" />

      <h2 className="text-lg font-semibold text-slate-100">Voice Input</h2>
      <p className="mt-1 text-sm text-slate-300">Speak your question, then review or edit text in the question box and click Ask.</p>

      <div className="mt-4 rounded-xl border border-emerald-900/70 bg-slate-900/70 p-4 backdrop-blur-sm">
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => (isRecording ? stopRecording() : void startRecording())}
            disabled={isProcessing || !isVoiceSupported}
            className="inline-flex items-center gap-2 rounded-full bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:cursor-not-allowed disabled:bg-emerald-300"
            aria-label={isRecording ? "Stop microphone recording" : "Start microphone recording"}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path
                d="M12 3a3 3 0 0 0-3 3v6a3 3 0 1 0 6 0V6a3 3 0 0 0-3-3Z"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <path
                d="M19 11a7 7 0 0 1-14 0"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <path
                d="M12 18v3"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <path
                d="M8 21h8"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <span>{isRecording ? "Stop" : "Mic"}</span>
          </button>

          <span
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              isRecording ? "bg-red-950 text-red-300" : "bg-emerald-950 text-emerald-300"
            }`}
          >
            {isRecording ? "Recording in progress" : "Ready to record"}
          </span>
        </div>

        <p className="mt-3 text-sm text-slate-300">{status}</p>
      </div>
    </section>
  );
}
