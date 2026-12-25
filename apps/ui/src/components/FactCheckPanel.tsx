import { useState } from "react";
import { CheckCircle2, ExternalLink, HelpCircle, ShieldCheck, XCircle } from "lucide-react";
import { api, type Claim, type Project } from "../api";
import { Notice, Spinner } from "./ui";

const BADGE = {
  supported: { cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40", Icon: CheckCircle2, label: "Verified" },
  contradicted: { cls: "bg-rose-500/15 text-rose-300 border-rose-500/40", Icon: XCircle, label: "Incorrect" },
  unverified: { cls: "bg-slate-500/15 text-slate-300 border-slate-500/40", Icon: HelpCircle, label: "Not confirmed" },
  pending: { cls: "bg-slate-500/15 text-slate-300 border-slate-500/40", Icon: HelpCircle, label: "Checking…" },
} as const;

const STATUS_TEXT: Record<Claim["status"], string> = {
  open: "", fixed: "Fixed automatically", accepted: "Kept by you", removed: "Removed", softened: "Softened",
};

export default function FactCheckPanel({ project, onChange }: { project: Project; onChange: (p: Project) => void }) {
  const [busy, setBusy] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const claims = project.claims;

  if (project.factcheck_mode === "off" || (!claims.length && project.category === "story")) {
    return null;
  }
  const counts = {
    ok: claims.filter((c) => c.verdict === "supported").length,
    bad: claims.filter((c) => c.verdict === "contradicted").length,
    unk: claims.filter((c) => c.verdict === "unverified").length,
  };

  async function act(c: Claim, action: "accept" | "remove" | "apply_fix" | "recheck") {
    setBusy(c.id); setError(null);
    try { onChange((await api.claim(project.id, c.id, action)).project); }
    catch (e) { setError((e as Error).message); }
    finally { setBusy(null); }
  }

  return (
    <section className="card space-y-3">
      <div className="flex items-center gap-2">
        <ShieldCheck className="text-brand-400" size={20} />
        <h2 className="font-semibold text-lg">Fact-check</h2>
      </div>
      {claims.length === 0 ? (
        <p className="text-sm text-slate-400">No checkable facts were found, or the web check could not run.</p>
      ) : (
        <>
          <div className="flex flex-wrap gap-2 text-sm">
            <span className="rounded-full px-3 py-1 bg-emerald-500/15 text-emerald-300">✓ {counts.ok} verified</span>
            <span className="rounded-full px-3 py-1 bg-rose-500/15 text-rose-300">✗ {counts.bad} incorrect</span>
            <span className="rounded-full px-3 py-1 bg-slate-500/15 text-slate-300">? {counts.unk} not confirmed</span>
          </div>
          <p className="text-xs text-slate-400">
            Each claim was searched on the web and compared with the sources. Incorrect claims are fixed automatically when possible.
            This greatly reduces mistakes, but it can't guarantee 100% accuracy, so give important facts a quick check yourself.
          </p>
        </>
      )}
      {error && <Notice kind="error">{error}</Notice>}
      <ul className="space-y-2.5">
        {claims.map((c) => {
          const b = BADGE[c.verdict];
          return (
            <li key={c.id} className="rounded-xl border border-ink-700 bg-ink-800/60 p-3 space-y-2">
              <div className="flex items-start gap-2">
                <span className={`inline-flex shrink-0 items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${b.cls}`}>
                  <b.Icon size={13} /> {b.label}
                </span>
                <span className="text-xs text-slate-500 mt-0.5">Scene {c.scene_index + 1}</span>
                {c.status !== "open" && <span className="text-xs text-brand-400 mt-0.5 ml-auto">{STATUS_TEXT[c.status]}</span>}
              </div>
              <p className="text-sm">{c.claim}</p>
              {c.correction && c.verdict === "contradicted" && (
                <p className="text-sm text-emerald-300"><b>Correct:</b> {c.correction}</p>
              )}
              {c.evidence && <blockquote className="text-xs text-slate-400 border-l-2 border-ink-600 pl-2 italic">"{c.evidence}"</blockquote>}
              {c.source_url && (
                <a href={c.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-sky-300 hover:underline break-all">
                  <ExternalLink size={12} /> {c.source_title || c.source_url}
                </a>
              )}
              {c.status === "open" && c.verdict !== "supported" && (
                <div className="flex flex-wrap gap-2 pt-1">
                  {c.correction && <button className="btn-primary !py-1.5 !px-3 text-sm" disabled={busy !== null} onClick={() => act(c, "apply_fix")}>Apply fix</button>}
                  <button className="btn-ghost !py-1.5 !px-3 text-sm" disabled={busy !== null} onClick={() => act(c, "remove")}>Remove sentence</button>
                  <button className="btn-ghost !py-1.5 !px-3 text-sm" disabled={busy !== null} onClick={() => act(c, "accept")}>Keep it</button>
                  <button className="btn-ghost !py-1.5 !px-3 text-sm" disabled={busy !== null} onClick={() => act(c, "recheck")}>Check again</button>
                  {busy === c.id && <Spinner className="self-center" />}
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
