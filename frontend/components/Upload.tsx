"use client";

import type { DocumentInfo } from "../lib/types";

type UploadProps = {
  isUploading: boolean;
  documents: DocumentInfo[];
  onUpload: (files: FileList | null) => void;
};

export default function Upload({ isUploading, documents, onUpload }: UploadProps) {
  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/90 p-5 shadow-lg shadow-black/20">
      <h2 className="text-lg font-semibold text-slate-100">Document Upload Panel</h2>
      <p className="mt-1 text-sm text-slate-400">Supported formats: PDF, DOCX, TXT</p>

      <label className="mt-4 flex cursor-pointer items-center justify-center rounded-lg border border-dashed border-slate-700 bg-slate-950/70 px-4 py-8 text-sm text-slate-300 hover:bg-slate-800">
        <input
          type="file"
          className="hidden"
          multiple
          accept=".pdf,.docx,.txt"
          onChange={(event) => onUpload(event.target.files)}
          disabled={isUploading}
        />
        {isUploading ? "Uploading and indexing..." : "Select files to upload"}
      </label>

      <div className="mt-4">
        <h3 className="text-sm font-semibold text-slate-300">Indexed Documents</h3>
        {documents.length === 0 ? (
          <p className="mt-2 text-sm text-slate-500">No documents indexed yet.</p>
        ) : (
          <ul className="mt-2 space-y-2">
            {documents.map((doc) => (
              <li key={doc.document_name} className="rounded-md border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-200">
                {doc.document_name} - {doc.chunk_count} chunks
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
