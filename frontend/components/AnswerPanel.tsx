"use client";

import type { RetrievalEntry } from "../lib/types";

type AnswerPanelProps = {
  history: RetrievalEntry[];
  onClear: () => void;
};

export default function AnswerPanel({ history, onClear }: AnswerPanelProps) {
  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/90 p-5 shadow-lg shadow-black/20">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg font-semibold text-slate-100">Answer Panel</h2>
        <button
          type="button"
          onClick={onClear}
          disabled={history.length === 0}
          className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-semibold text-slate-300 hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Clear Answers
        </button>
      </div>

      {history.length === 0 ? (
        <p className="mt-3 text-sm text-slate-500">No retrieval answers yet.</p>
      ) : (
        <div className="mt-4 space-y-4">
          {history.map((item, index) => (
            <article key={item.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
              <div className="mb-3 flex items-center justify-between gap-3">
                <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                  {index === 0 ? "Latest Answer" : "Previous Answer"}
                </span>
                <span className="text-xs text-slate-500">{new Date(item.created_at).toLocaleString()}</span>
              </div>

              <div className="rounded-lg border border-slate-800 bg-slate-900 p-3">
                <div className="text-xs font-semibold uppercase tracking-wide text-slate-400">Question</div>
                <p className="mt-1 text-sm text-slate-200">{item.question}</p>
              </div>

              <div className="mt-3 rounded-lg border border-cyan-900/60 bg-cyan-950/30 p-3">
                <div className="text-xs font-semibold uppercase tracking-wide text-cyan-300">Summarized Answer</div>
                <p className="mt-1 whitespace-pre-wrap text-sm text-slate-200">{item.answer}</p>
              </div>

              <div className="mt-4">
                <details className="rounded-lg border border-slate-700 bg-slate-900 p-3">
                  <summary className="cursor-pointer select-none text-sm font-semibold text-slate-300">
                    Retrieved Sources ({item.sources.length})
                  </summary>

                  {item.sources.length === 0 ? (
                    <p className="mt-2 text-sm text-slate-500">No sources returned.</p>
                  ) : (
                    <ul className="mt-3 space-y-3">
                      {item.sources.map((source) => (
                        <li key={`${item.id}-${source.chunk_id}`} className="rounded-lg border border-slate-700 bg-slate-950 p-3">
                          <div className="text-xs font-semibold text-slate-400">
                            {source.document_name} page {source.page_number} | score {source.score.toFixed(4)}
                          </div>
                          <p className="mt-1 text-sm text-slate-300">{source.content}</p>
                        </li>
                      ))}
                    </ul>
                  )}
                </details>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
