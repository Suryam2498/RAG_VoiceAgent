export type SourceItem = {
  document_name: string;
  page_number: number;
  chunk_id: string;
  score: number;
  content: string;
};

export type AskResponse = {
  answer: string;
  sources: SourceItem[];
};

export type RetrievalEntry = {
  id: string;
  question: string;
  answer: string;
  sources: SourceItem[];
  created_at: string;
};

export type VoiceResponse = {
  transcription: string;
  answer: string;
  sources: SourceItem[];
};

export type VoiceTranscriptionResponse = {
  transcription: string;
};

export type UploadItem = {
  document_name: string;
  chunks_indexed: number;
};

export type UploadResponse = {
  message: string;
  files: UploadItem[];
};

export type DocumentInfo = {
  document_name: string;
  chunk_count: number;
};
