import { useEffect, useState } from "react";
import { Download, Share, X } from "lucide-react";

// Android/Chrome: real "Install app" button. iPhone/Safari: show the Share → Add to Home Screen steps.
type BIPEvent = Event & { prompt: () => Promise<void> };

export default function InstallPrompt() {
  const [evt, setEvt] = useState<BIPEvent | null>(null);
  const [dismissed, setDismissed] = useState(() => localStorage.getItem("rf.installDismissed") === "1");
  const standalone = window.matchMedia("(display-mode: standalone)").matches || (navigator as unknown as { standalone?: boolean }).standalone;
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
  const isTauri = "__TAURI_INTERNALS__" in window;

  useEffect(() => {
    const on = (e: Event) => { e.preventDefault(); setEvt(e as BIPEvent); };
    window.addEventListener("beforeinstallprompt", on);
    return () => window.removeEventListener("beforeinstallprompt", on);
  }, []);

  if (standalone || dismissed || isTauri || (!evt && !ios)) return null;
  const close = () => { localStorage.setItem("rf.installDismissed", "1"); setDismissed(true); };

  return (
    <div className="card flex items-start gap-3 border-brand-500/50 bg-brand-500/10">
      <Download className="text-brand-400 shrink-0 mt-0.5" size={20} />
      <div className="flex-1 text-sm">
        <div className="font-semibold">Install ReelForge as an app</div>
        {ios ? (
          <p className="text-slate-300 mt-1">In Safari, tap <Share size={14} className="inline -mt-1" /> <b>Share</b>, then <b>“Add to Home Screen”</b>, then <b>Add</b>.</p>
        ) : (
          <button className="btn-primary !py-1.5 mt-2 text-sm" onClick={async () => { await evt?.prompt(); setEvt(null); }}>Install app</button>
        )}
      </div>
      <button onClick={close} aria-label="Dismiss" className="text-slate-400"><X size={18} /></button>
    </div>
  );
}
