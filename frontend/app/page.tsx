"use client";

import { useEffect, useState } from "react";

import AnswerPanel from "../components/AnswerPanel";
import QuestionBox from "../components/QuestionBox";
import Upload from "../components/Upload";
import VoiceInput from "../components/VoiceInput";
import { askQuestion, listDocuments, transcribeVoice, uploadDocuments } from "../lib/api";
import type { DocumentInfo, RetrievalEntry } from "../lib/types";

export default function HomePage() {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [question, setQuestion] = useState("");
  const [retrievalHistory, setRetrievalHistory] = useState<RetrievalEntry[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [isVoiceProcessing, setIsVoiceProcessing] = useState(false);
  const [status, setStatus] = useState("Ready");

  const refreshDocuments = async () => {
    try {
      const items = await listDocuments();
      setDocuments(items);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Failed to load documents");
    }
  };

  useEffect(() => {
    void refreshDocuments();
  }, []);

  const handleUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) {
      return;
    }
    setIsUploading(true);
    setStatus("Uploading and indexing documents...");
    try {
      const response = await uploadDocuments(files);
      await refreshDocuments();
      setStatus(response.message);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Document upload failed");
    } finally {
      setIsUploading(false);
    }
  };

  const handleAsk = async () => {
    if (question.trim().length === 0) {
      return;
    }
    setIsAsking(true);
    setStatus("Retrieving context and generating answer...");
    try {
      const response = await askQuestion(question);
      const entry: RetrievalEntry = {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        question,
        answer: response.answer,
        sources: response.sources,
        created_at: new Date().toISOString(),
      };
      let isDuplicateLatest = false;
      setRetrievalHistory((prev) => {
        const latest = prev[0];
        const sameQuestion = latest?.question.trim().toLowerCase() === question.trim().toLowerCase();
        const sameAnswer = latest?.answer.trim() === response.answer.trim();
        if (sameQuestion && sameAnswer) {
          isDuplicateLatest = true;
          return prev;
        }
        return [entry, ...prev];
      });
      setStatus(isDuplicateLatest ? "Same answer already shown" : "Answer generated");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Question failed");
    } finally {
      setIsAsking(false);
    }
  };

  const handleVoice = async (file: File) => {
    setIsVoiceProcessing(true);
    setStatus("Recognizing voice input...");
    try {
      const response = await transcribeVoice(file);
      setQuestion(response.transcription);
      setStatus("Voice recognized. You can edit text and click Ask.");
      return response.transcription;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Voice recognition failed";
      setStatus(message);
      throw new Error(message);
    } finally {
      setIsVoiceProcessing(false);
    }
  };

  const handleTranscriptReady = (transcript: string) => {
    setQuestion(transcript);
    setStatus("Voice recognized. You can edit text and click Ask.");
  };

  const handleClearAnswers = () => {
    setRetrievalHistory([]);
    setStatus("Retrieval answers cleared");
  };

  return (
    <main className="min-h-screen bg-gradient-to-b from-slate-950 via-slate-950 to-slate-900 px-4 py-6 md:px-8">
      <div className="mx-auto max-w-6xl space-y-5">
        <header className="rounded-xl border border-slate-800 bg-slate-900/90 p-5 shadow-lg shadow-black/20 backdrop-blur-sm">
          <h1 className="text-2xl font-bold text-slate-100">FG AI Voice Assistant</h1>
          <p className="mt-1 text-sm text-slate-400">
            Enterprise Retrieval Augmented Generation using Qdrant, BGE embeddings, Groq LLM, and Whisper voice input.
          </p>
          <p className="mt-2 text-sm font-medium text-cyan-300">Status: {status}</p>
        </header>

        <div className="grid gap-5 lg:grid-cols-2">
          <Upload isUploading={isUploading} documents={documents} onUpload={handleUpload} />
          <QuestionBox
            question={question}
            isLoading={isAsking}
            onQuestionChange={setQuestion}
            onAsk={() => void handleAsk()}
          />
        </div>

        <VoiceInput
          isProcessing={isVoiceProcessing}
          onAudioReady={(file) => handleVoice(file)}
          onTranscriptReady={handleTranscriptReady}
        />

        <AnswerPanel history={retrievalHistory} onClear={handleClearAnswers} />
      </div>
    </main>
  );
}
