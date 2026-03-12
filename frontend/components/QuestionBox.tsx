"use client";

type QuestionBoxProps = {
  question: string;
  isLoading: boolean;
  onQuestionChange: (value: string) => void;
  onAsk: () => void;
};

export default function QuestionBox({ question, isLoading, onQuestionChange, onAsk }: QuestionBoxProps) {
  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/90 p-5 shadow-lg shadow-black/20">
      <h2 className="text-lg font-semibold text-slate-100">Question Input</h2>
      <textarea
        value={question}
        onChange={(event) => onQuestionChange(event.target.value)}
        rows={4}
        placeholder="Ask something from uploaded documents"
        className="mt-4 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 outline-none ring-cyan-400 transition placeholder:text-slate-500 focus:ring"
      />
      <div className="mt-3 flex justify-end">
        <button
          type="button"
          disabled={isLoading || question.trim().length === 0}
          onClick={onAsk}
          className="rounded-lg bg-cyan-600 px-4 py-2 text-sm font-semibold text-white hover:bg-cyan-700 disabled:cursor-not-allowed disabled:bg-cyan-900 disabled:text-cyan-200"
        >
          {isLoading ? "Asking..." : "Ask"}
        </button>
      </div>
    </section>
  );
}
