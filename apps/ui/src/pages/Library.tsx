import { useEffect, useState } from "react";
import { Film, Plus } from "lucide-react";
import { api, fileUrl, type Project } from "../api";
import { go } from "../router";
import { Notice, Spinner } from "../components/ui";

const STATUS: Record<string, [string, string]> = {
  done: ["Ready", "bg-emerald-500/15 text-emerald-300"],
  script_ready: ["Script ready", "bg-sky-500/15 text-sky-300"],
  producing: ["Rendering", "bg-brand-500/20 text-brand-400"],
  scripting: ["Writing", "bg-brand-500/20 text-brand-400"],
  error: ["Failed", "bg-rose-500/15 text-rose-300"],
  new: ["Queued", "bg-slate-500/15 text-slate-300"],
};

export default function Library() {
  const [items, setItems] = useState<Project[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.projects().then(setItems).catch((e) => setError(e.message)); }, []);

  return (
    <div className="space-y-5">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl md:text-3xl font-bold">Library</h1>
        <button className="btn-primary" onClick={() => go("")}><Plus size={18} /> New</button>
      </header>
      {error && <Notice kind="error">{error}</Notice>}
      {!items && !error && <div className="flex justify-center p-10"><Spinner /></div>}
      {items?.length === 0 && (
        <div className="card text-center py-12 space-y-3">
          <Film className="mx-auto text-slate-500" size={40} />
          <p className="text-slate-400">No videos yet. Make your first one!</p>
          <button className="btn-primary" onClick={() => go("")}>Create a video</button>
        </div>
      )}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        {items?.map((p) => {
          const [label, cls] = STATUS[p.status] ?? [p.status, "bg-slate-500/15"];
          return (
            <a key={p.id} href={`#/project/${p.id}`} className="card !p-0 overflow-hidden hover:border-brand-500 transition">
              <div className="aspect-[9/12] bg-ink-800 flex items-center justify-center">
                {p.thumbnail_path
                  ? <img src={fileUrl(`/api/projects/${p.id}/thumbnail`, p.thumbnail_path)} alt="" className="w-full h-full object-cover" loading="lazy" />
                  : <Film className="text-slate-600" size={32} />}
              </div>
              <div className="p-3 space-y-1.5">
                <div className="text-sm font-semibold line-clamp-2">{p.title || p.topic}</div>
                <span className={`inline-block text-[11px] rounded-full px-2 py-0.5 ${cls}`}>{label}</span>
              </div>
            </a>
          );
        })}
      </div>
    </div>
  );
}
