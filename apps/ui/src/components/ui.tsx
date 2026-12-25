import { type ReactNode, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, HelpCircle, Info, Loader2, XCircle } from "lucide-react";
import type { Job } from "../api";

export function Spinner({ className = "" }: { className?: string }) {
  return <Loader2 className={`animate-spin ${className}`} size={18} />;
}

export function Notice({ kind = "info", children }: { kind?: "info" | "warn" | "error" | "ok"; children: ReactNode }) {
  const styles = {
    info: "bg-sky-500/10 border-sky-500/40 text-sky-200",
    warn: "bg-amber-500/10 border-amber-500/40 text-amber-200",
    error: "bg-rose-500/10 border-rose-500/40 text-rose-200",
    ok: "bg-emerald-500/10 border-emerald-500/40 text-emerald-200",
  }[kind];
  const Icon = { info: Info, warn: AlertTriangle, error: XCircle, ok: CheckCircle2 }[kind];
  return (
    <div className={`flex gap-3 rounded-xl border px-3.5 py-3 text-sm ${styles}`} role={kind === "error" ? "alert" : "status"}>
      <Icon size={18} className="mt-0.5 shrink-0" />
      <div className="min-w-0 space-y-1">{children}</div>
    </div>
  );
}

/** "?" tooltip that also works on touch screens (tap to toggle). */
export function Tip({ text }: { text: string }) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-block align-middle">
      <button type="button" aria-label="More info" className="text-slate-400 hover:text-slate-200 p-0.5"
        onClick={() => setOpen(!open)} onBlur={() => setOpen(false)}>
        <HelpCircle size={15} />
      </button>
      {open && (
        <span className="absolute z-20 left-1/2 -translate-x-1/2 top-6 w-64 rounded-lg bg-ink-700 border border-ink-600 p-2.5 text-xs text-slate-200 shadow-xl">
          {text}
        </span>
      )}
    </span>
  );
}

export function ProgressCard({ job }: { job: Job }) {
  const steps = ["Research", "Script", "Fact-check", "Voice", "Visuals", "Animate", "Render"];
  const p = job.progress;
  const active = p < 3 ? 0 : p < 6 ? 1 : p < 10 ? 2 : p < 30 ? 3 : p < 55 ? 4 : p < 81 ? 5 : 6;
  return (
    <div className="card space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 font-semibold">
          {job.status === "queued" ? "Waiting in queue…" : <><Spinner className="text-brand-400" /> Making your video</>}
        </div>
        <span className="text-2xl font-bold tabular-nums">{Math.round(p)}%</span>
      </div>
      <div className="h-2.5 rounded-full bg-ink-700 overflow-hidden" role="progressbar" aria-valuenow={p} aria-valuemin={0} aria-valuemax={100}>
        <div className="h-full bg-gradient-to-r from-brand-600 to-fuchsia-500 transition-all duration-700" style={{ width: `${p}%` }} />
      </div>
      <div className="flex flex-wrap gap-1.5">
        {steps.map((s, i) => (
          <span key={s} className={`text-xs rounded-full px-2.5 py-1 ${i < active ? "bg-emerald-500/15 text-emerald-300" : i === active ? "bg-brand-500/20 text-brand-400" : "bg-ink-800 text-slate-500"}`}>
            {i < active ? "✓ " : ""}{s}
          </span>
        ))}
      </div>
      <p className="text-sm text-slate-300">{job.message}</p>
      <p className="text-xs text-slate-500">You can leave this screen. The video keeps rendering and will appear in your Library.</p>
    </div>
  );
}

export function useOnline(): boolean {
  const [online, setOnline] = useState(navigator.onLine);
  useEffect(() => {
    const on = () => setOnline(true), off = () => setOnline(false);
    window.addEventListener("online", on); window.addEventListener("offline", off);
    return () => { window.removeEventListener("online", on); window.removeEventListener("offline", off); };
  }, []);
  return online;
}

export const STYLE_EMOJI: Record<string, string> = {
  "3d-pixar": "🧸", anime: "🌸", cartoon: "🎨", clay: "🧱", cinematic: "🎬", realistic: "📷",
};
export const FORMAT_HINT: Record<string, string> = {
  short: "9:16 · up to 60s", tiktok: "9:16 · 20–60s", reels: "9:16 · 20–60s", square: "1:1 · feeds", long: "16:9 · 5–15 min",
};
export const LANG_NAMES: Record<string, string> = {
  en: "English", es: "Spanish", hi: "Hindi", fr: "French", de: "German", pt: "Portuguese",
  it: "Italian", ja: "Japanese", zh: "Chinese", ar: "Arabic", te: "Telugu (తెలుగు)",
};
