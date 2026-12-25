import { BookOpen, ExternalLink, KeyRound, Server, Smartphone, Sparkles } from "lucide-react";

const DOCS = (import.meta.env.VITE_DOCS_URL as string | undefined) || "https://reelforge.github.io/reelforge";

const LINKS = [
  { icon: Sparkles, title: "Make your first video", text: "Step by step, with pictures.", path: "user-guide/make-your-first-video/" },
  { icon: KeyRound, title: "Get free keys", text: "Where to click for Gemini, Groq, Pexels and more.", path: "user-guide/first-time-setup/" },
  { icon: Smartphone, title: "Install on your phone", text: "Android (Chrome) and iPhone (Safari).", path: "user-guide/install-android/" },
  { icon: Server, title: "Host the free server", text: "So phones can make videos too. $0.", path: "hosting/overview/" },
  { icon: BookOpen, title: "Troubleshooting", text: "Something not working? Look here first.", path: "user-guide/troubleshooting/" },
];

export default function Help() {
  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-2xl md:text-3xl font-bold">Help</h1>
        <p className="text-slate-400 mt-1">Simple guides written for everyone. No technical knowledge needed.</p>
      </header>
      <div className="grid sm:grid-cols-2 gap-3">
        {LINKS.map(({ icon: Icon, title, text, path }) => (
          <a key={path} href={`${DOCS}/${path}`} target="_blank" rel="noreferrer" className="card flex gap-3 hover:border-brand-500 transition">
            <Icon className="text-brand-400 shrink-0" />
            <div><div className="font-semibold flex items-center gap-1.5">{title} <ExternalLink size={13} className="text-slate-500" /></div><div className="text-sm text-slate-400">{text}</div></div>
          </a>
        ))}
      </div>
      <section className="card space-y-2 text-sm text-slate-300">
        <h2 className="font-semibold text-base">Quick answers</h2>
        <p><b>Is it really free?</b> Yes. Everything uses free services and free open-source models. Paid AI is optional.</p>
        <p><b>Why is my video slow?</b> Without free keys, the no-account AI services allow about one request every 45 seconds. Add a free Gemini and Pollinations key in Settings.</p>
        <p><b>Are the facts correct?</b> ReelForge researches the web and checks every claim, which removes most mistakes, but always double-check important facts.</p>
        <p><b>Can I use the videos commercially?</b> Voices, music and AI images are free to use. Stock clips from Pexels/Pixabay are free for commercial use too.</p>
      </section>
    </div>
  );
}
