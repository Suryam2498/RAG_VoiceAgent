import axios from "axios";

import type {
  AskResponse,
  DocumentInfo,
  UploadResponse,
  VoiceResponse,
  VoiceTranscriptionResponse,
} from "./types";

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

const client = axios.create({
  baseURL: apiBase,
  timeout: 120000,
});

export async function uploadDocuments(files: FileList): Promise<UploadResponse> {
  const formData = new FormData();
  Array.from(files).forEach((file) => formData.append("files", file));

  const response = await client.post<UploadResponse>("/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function askQuestion(question: string): Promise<AskResponse> {
  const response = await client.post<AskResponse>("/ask", { question });
  return response.data;
}

export async function askVoiceQuestion(file: File): Promise<VoiceResponse> {
  const formData = new FormData();
  formData.append("audio", file);
  const response = await client.post<VoiceResponse>("/voice-question", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function transcribeVoice(file: File): Promise<VoiceTranscriptionResponse> {
  const formData = new FormData();
  formData.append("audio", file);
  const response = await client.post<VoiceTranscriptionResponse>("/voice-transcribe", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function listDocuments(): Promise<DocumentInfo[]> {
  const response = await client.get<DocumentInfo[]>("/documents");
  return response.data;
}
