import { useCallback, useEffect, useState } from "react";
import { ChevronDown, Copy, Download, Film, Pencil, RefreshCw, Share2, Trash2 } from "lucide-react";
import { api, fileUrl, watchJob, type Job, type Project, type Scene } from "../api";
import { go } from "../router";
import FactCheckPanel from "../components/FactCheckPanel";
import { Notice, ProgressCard, Spinner } from "../components/ui";

export default function ProjectPage({ id }: { id: string }) {
  const [project, setProject] = useState<Project | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);

  const load = useCallback(async () => {
    try {
      const r = await api.project(id);
      setProject(r.project);
      setJob(r.job);
    } catch (e) { setError((e as Error).message); }
  }, [id]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    if (!job || job.status === "done" || job.status === "error") return;
    return watchJob(job.id, (j) => {
      setJob(j);
      if (j.status === "done" || j.status === "error") { load(); if (j.status === "done") notify(); }
    });
  }, [job?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  async function start(kind: "render" | "rewrite") {
    setError(null);
    try {
      const r = kind === "render" ? await api.render(id) : await api.rewrite(id);
      setEditing(false);
      setJob(r.job);
    } catch (e) { setError((e as Error).message); }
  }

  if (!project) return error ? <Notice kind="error">{error}</Notice> : <div className="flex justify-center p-10"><Spinner /></div>;
  const running = job && (job.status === "queued" || job.status === "running");
  const done = project.status === "done" && project.output_path;

  return (
    <div className="space-y-5">
      <header className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs uppercase tracking-wide text-slate-500">{project.format} · {project.style}</p>
          <h1 className="text-xl md:text-2xl font-bold break-words">{project.title || project.topic}</h1>
        </div>
        {!running && (
          <button className="btn-ghost !p-2.5" aria-label="Delete project" onClick={async () => {
            if (confirm("Delete this project and its video?")) { await api.remove(id); go("library"); }
          }}><Trash2 size={18} /></button>
        )}
      </header>

      {error && <Notice kind="error">{error}</Notice>}
      {running && job && <ProgressCard job={job} />}
      {!running && project.status === "error" && (
        <Notice kind="error">
          <b>Something went wrong.</b> {friendly(project.error)}
          <div className="flex gap-2 pt-2">
            <button className="btn-ghost !py-1.5 text-sm" onClick={() => start(project.scenes.length ? "render" : "rewrite")}>
              <RefreshCw size={15} /> Try again
            </button>
          </div>
        </Notice>
      )}

      {!running && done && !editing && <VideoResult project={project} onEdit={() => setEditing(true)} />}

      {!running && project.scenes.length > 0 && (!done || editing) && (
        <>
          <ScriptEditor project={project} onSaved={setProject} />
          <FactCheckPanel project={project} onChange={setProject} />
          <div className="sticky bottom-20 md:bottom-4 z-10 flex gap-2">
            <button className="btn-primary flex-1 py-3.5 text-base shadow-xl shadow-black/40" onClick={() => start("render")}>
              <Film size={19} /> {done ? "Re-make the video" : "Make the video"}
            </button>
            <button className="btn-ghost py-3.5" onClick={() => confirm("Write a completely new script?") && start("rewrite")}>
              <RefreshCw size={17} /> <span className="hidden sm:inline">New script</span>
            </button>
          </div>
        </>
      )}
    </div>
  );
}

function friendly(err?: string | null): string {
  if (!err) return "Please try again.";
  if (err.includes("No LLM provider")) return "No AI writer is set up. Add a free key in Settings.";
  if (err.includes("All LLM providers failed")) return "The free AI services are busy or your keys are invalid. Wait a minute and try again, or add another free key in Settings.";
  if (err.includes("Strict fact-check")) return err;
  return err.length > 300 ? err.slice(0, 300) + "…" : err;
}

function notify() {
  try {
    if ("Notification" in window && Notification.permission === "granted" && document.hidden) {
      new Notification("Your video is ready 🎬", { body: "Open ReelForge to watch and share it." });
    }
  } catch { /* not supported */ }
}

function ScriptEditor({ project, onSaved }: { project: Project; onSaved: (p: Project) => void }) {
  const [title, setTitle] = useState(project.title);
  const [scenes, setScenes] = useState<Scene[]>(project.scenes);
  const [saving, setSaving] = useState(false);
  const [open, setOpen] = useState<number | null>(null);
  const dirty = title !== project.title || JSON.stringify(scenes) !== JSON.stringify(project.scenes);

  useEffect(() => { setTitle(project.title); setScenes(project.scenes); }, [project]);

  async function save() {
    setSaving(true);
    try { onSaved((await api.edit(project.id, { title, scenes })).project); }
    finally { setSaving(false); }
  }
  const update = (i: number, patch: Partial<Scene>) => setScenes(scenes.map((s, j) => (j === i ? { ...s, ...patch } : s)));
  const words = scenes.reduce((n, s) => n + s.narration.split(/\s+/).filter(Boolean).length, 0);

  return (
    <section className="card space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-lg flex items-center gap-2"><Pencil size={18} /> Script</h2>
        <span className="text-xs text-slate-400">{scenes.length} scenes · ~{Math.round(words / 2.5)}s</span>
      </div>
      <div>
        <label className="label" htmlFor="title">Title</label>
        <input id="title" className="input" value={title} onChange={(e) => setTitle(e.target.value)} />
      </div>
      <ol className="space-y-2">
        {scenes.map((s, i) => (
          <li key={i} className="rounded-xl bg-ink-800/60 border border-ink-700 p-3">
            {s.chapter && (i === 0 || scenes[i - 1].chapter !== s.chapter) && (
              <div className="text-xs font-semibold text-brand-400 mb-1.5">Chapter: {s.chapter}</div>
            )}
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs text-slate-500">Scene {i + 1}</span>
              <button className="text-xs text-slate-400 hover:text-slate-200 inline-flex items-center gap-1" onClick={() => setOpen(open === i ? null : i)}>
                Picture <ChevronDown size={14} className={open === i ? "rotate-180" : ""} />
              </button>
            </div>
            <textarea className="input min-h-[64px] text-sm" value={s.narration} aria-label={`Scene ${i + 1} narration`}
              onChange={(e) => update(i, { narration: e.target.value })} />
            {open === i && (
              <div className="mt-2 space-y-2">
                {s.visual_path && (
                  s.visual_is_video
                    ? <video src={fileUrl(`/api/projects/${project.id}/scenes/${i}/visual`)} className="h-40 rounded-lg" muted loop autoPlay playsInline />
                    : <img src={fileUrl(`/api/projects/${project.id}/scenes/${i}/visual`)} className="h-40 rounded-lg object-cover" alt="" />
                )}
                <label className="label text-xs" htmlFor={`vp${i}`}>Describe the picture (changing this makes a new image)</label>
                <textarea id={`vp${i}`} className="input text-sm" value={s.visual_prompt} onChange={(e) => update(i, { visual_prompt: e.target.value })} />
              </div>
            )}
          </li>
        ))}
      </ol>
      {dirty && (
        <button className="btn-primary w-full" onClick={save} disabled={saving}>{saving ? <Spinner /> : "Save changes"}</button>
      )}
    </section>
  );
}

function VideoResult({ project, onEdit }: { project: Project; onEdit: () => void }) {
  const [copied, setCopied] = useState<string | null>(null);
  const video = fileUrl(`/api/projects/${project.id}/video`, project.output_path ?? "");
  const vertical = ["short", "tiktok", "reels"].includes(project.format);
  const desc = buildDescription(project);

  async function copy(label: string, text: string) {
    await navigator.clipboard.writeText(text);
    setCopied(label); setTimeout(() => setCopied(null), 1500);
  }

  async function share() {
    try {
      const blob = await (await fetch(video)).blob();
      const file = new File([blob], `${slug(project.title)}.mp4`, { type: "video/mp4" });
      if (navigator.canShare?.({ files: [file] })) {
        await navigator.share({ files: [file], title: project.title, text: project.title });
        return;
      }
    } catch (e) { if ((e as Error).name === "AbortError") return; }
    download();
  }
  function download() {
    const a = document.createElement("a");
    a.href = video; a.download = `${slug(project.title)}.mp4`; a.click();
  }

  return (
    <section className="space-y-4">
      <div className={`mx-auto overflow-hidden rounded-2xl bg-black ${vertical ? "max-w-sm" : "w-full"}`}>
        <video src={video} controls playsInline className="w-full" poster={fileUrl(`/api/projects/${project.id}/thumbnail`, project.thumbnail_path ?? "")} />
      </div>
      <div className="grid grid-cols-3 gap-2">
        <button className="btn-primary" onClick={share}><Share2 size={18} /> Share</button>
        <button className="btn-ghost" onClick={download}><Download size={18} /> Save</button>
        <button className="btn-ghost" onClick={onEdit}><Pencil size={18} /> Edit</button>
      </div>
      <div className="card space-y-3">
        <Field label="Title" value={project.title} copied={copied} onCopy={copy} />
        <Field label="Description" value={desc} copied={copied} onCopy={copy} multiline />
        <a className="btn-ghost w-full" href={fileUrl(`/api/projects/${project.id}/thumbnail`)} download>
          <Download size={16} /> Download thumbnail
        </a>
      </div>
      {project.claims.length > 0 && <FactSummary project={project} />}
    </section>
  );
}

function FactSummary({ project }: { project: Project }) {
  const ok = project.claims.filter((c) => c.verdict === "supported").length;
  const fixed = project.claims.filter((c) => c.status === "fixed").length;
  return (
    <Notice kind="ok">
      Fact-checked on the web: {ok} claims verified{fixed ? `, ${fixed} corrected` : ""}. Sources are listed in the description.
    </Notice>
  );
}

function Field({ label, value, copied, onCopy, multiline }: {
  label: string; value: string; copied: string | null; onCopy: (l: string, v: string) => void; multiline?: boolean;
}) {
  return (
    <div>
      <div className="flex items-center justify-between mb-1">
        <span className="label !mb-0">{label}</span>
        <button className="text-xs text-brand-400 inline-flex items-center gap-1" onClick={() => onCopy(label, value)}>
          <Copy size={13} /> {copied === label ? "Copied!" : "Copy"}
        </button>
      </div>
      <div className={`rounded-xl bg-ink-800 p-3 text-sm ${multiline ? "whitespace-pre-wrap max-h-48 overflow-auto" : ""}`}>{value}</div>
    </div>
  );
}

function buildDescription(p: Project): string {
  const parts = [p.description];
  if (p.disclaimer) parts.push(p.disclaimer);
  const urls = [...new Set([
    ...p.claims.filter((c) => c.verdict === "supported" && c.source_url).map((c) => c.source_url as string),
    ...p.sources.map((s) => s.url),
  ])].slice(0, 10);
  if (urls.length) parts.push("Sources:\n" + urls.map((u) => `- ${u}`).join("\n"));
  parts.push(p.hashtags.map((h) => `#${h}`).join(" "));
  return parts.filter(Boolean).join("\n\n");
}

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 60) || "video";
