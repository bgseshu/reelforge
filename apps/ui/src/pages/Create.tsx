import { useEffect, useState } from "react";
import { Sparkles, Wand2 } from "lucide-react";
import { api, type Presets, type Status } from "../api";
import { go } from "../router";
import { FORMAT_HINT, Notice, Spinner, STYLE_EMOJI, Tip } from "../components/ui";

const EXAMPLES = [
  "5 surprising facts about octopuses",
  "How the pyramids of Giza were built",
  "Why we dream: what science knows",
  "A bedtime story about a brave little robot",
];

const FACTCHECK = [
  { id: "auto", label: "Auto (recommended)", help: "Checks facts on the web for factual topics. Skipped for stories." },
  { id: "thorough", label: "Thorough", help: "Checks every claim against 2+ web sources." },
  { id: "strict", label: "Strict", help: "Like Thorough, and won't render until every wrong claim is fixed." },
  { id: "quick", label: "Quick", help: "Checks only the 5 most important claims." },
  { id: "off", label: "Off", help: "No fact-checking (fine for fiction, jokes, opinions)." },
];

export default function Create() {
  const [presets, setPresets] = useState<Presets | null>(null);
  const [status, setStatus] = useState<Status | null>(null);
  const [topic, setTopic] = useState("");
  const [format, setFormat] = useState("short");
  const [style, setStyle] = useState("3d-pixar");
  const [language, setLanguage] = useState("en");
  const [voiceLang, setVoiceLang] = useState("en");
  const [descLang, setDescLang] = useState("en");
  const [voice, setVoice] = useState("");
  const [voices, setVoices] = useState<{ id: string; name: string; gender: string }[]>([]);
  const [factcheck, setFactcheck] = useState("auto");
  const [review, setReview] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.presets().then(setPresets).catch((e) => setError(e.message));
    api.status().then(setStatus).catch(() => {});
  }, []);

  useEffect(() => {
    setVoices([]);
    setVoice("");
    api.voices(voiceLang).then(setVoices).catch(() => setVoices([]));
  }, [voiceLang]);

  const langOptions = (presets?.languages ?? []).map((l) => (
    <option key={l.code} value={l.code}>{l.native} · {l.name}</option>
  ));

  const noFastAi = status && !status.llm.some((p) => p.ready && p.free && !["pollinations", "ollama"].includes(p.name));

  async function submit() {
    if (!topic.trim()) { setError("Type what your video should be about."); return; }
    setBusy(true); setError(null);
    try {
      const { project } = await api.create({ topic, format, style, language, voice_language: voiceLang, description_language: descLang, voice: voice || null, factcheck, auto: !review });
      go(`project/${project.id}`);
    } catch (e) {
      setError((e as Error).message); setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-2xl md:text-3xl font-bold">Create a video</h1>
        <p className="text-slate-400 mt-1">Type a topic. ReelForge writes, fact-checks, voices, animates and edits it for you.</p>
      </header>

      {error && <Notice kind="error">{error}{error.includes("Settings") && <> <a className="underline" href="#/settings">Open Settings</a></>}</Notice>}
      {noFastAi && (
        <Notice kind="warn">
          <b>Tip: add a free AI key to make videos much faster.</b> Without one, the free no-account services allow about one request every 45 seconds.{" "}
          <a href="#/settings" className="underline font-semibold">Add a free key (2 minutes)</a>
        </Notice>
      )}

      <section className="card space-y-3">
        <label htmlFor="topic" className="label text-base">What is your video about?</label>
        <textarea id="topic" className="input min-h-[96px] text-base" placeholder="e.g. 5 surprising facts about octopuses"
          value={topic} onChange={(e) => setTopic(e.target.value)} maxLength={500} />
        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((ex) => (
            <button key={ex} className="chip-off text-xs" onClick={() => setTopic(ex)}>{ex}</button>
          ))}
        </div>
      </section>

      <section className="card space-y-3">
        <div className="label">Video type</div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          {presets ? Object.entries(presets.formats).map(([id, f]) => (
            <button key={id} onClick={() => setFormat(id)} aria-pressed={format === id}
              className={`rounded-xl border p-3 text-left transition ${format === id ? "border-brand-500 bg-brand-500/15" : "border-ink-600 bg-ink-800 hover:border-slate-500"}`}>
              <div className="font-semibold">{f.label}</div>
              <div className="text-xs text-slate-400">{FORMAT_HINT[id]}</div>
            </button>
          )) : <Spinner />}
        </div>
      </section>

      <section className="card space-y-3">
        <div className="label">Look <Tip text="3D, anime, cartoon and clay styles use free AI images animated with a 3D camera effect. Realistic uses free stock footage when you've added a Pexels key." /></div>
        <div className="grid grid-cols-3 gap-2">
          {presets && Object.entries(presets.styles).map(([id, s]) => (
            <button key={id} onClick={() => setStyle(id)} aria-pressed={style === id}
              className={`rounded-xl border p-3 text-center transition ${style === id ? "border-brand-500 bg-brand-500/15" : "border-ink-600 bg-ink-800 hover:border-slate-500"}`}>
              <div className="text-2xl">{STYLE_EMOJI[id] ?? "✨"}</div>
              <div className="text-xs sm:text-sm font-medium mt-1 leading-tight">{s.label}</div>
            </button>
          ))}
        </div>
      </section>

      <section className="card grid sm:grid-cols-2 gap-4">
        <div>
          <label className="label" htmlFor="lang">Script &amp; captions language</label>
          <select id="lang" className="input" value={language} onChange={(e) => setLanguage(e.target.value)}>{langOptions}</select>
          <p className="text-xs text-slate-400 mt-1.5">The language the video is written in. Captions use it.</p>
        </div>
        <div>
          <label className="label" htmlFor="vlang">Voice language</label>
          <select id="vlang" className="input" value={voiceLang} onChange={(e) => setVoiceLang(e.target.value)}>{langOptions}</select>
          <p className="text-xs text-slate-400 mt-1.5">The language the narrator speaks. If it differs from the script, the script is translated.</p>
        </div>
        <div>
          <label className="label" htmlFor="voice">Voice</label>
          <select id="voice" className="input" value={voice} onChange={(e) => setVoice(e.target.value)}>
            <option value="">Automatic (best free voice)</option>
            {voices.map((v) => <option key={v.id} value={v.id}>{v.name} ({v.gender})</option>)}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="dlang">Title &amp; description language</label>
          <select id="dlang" className="input" value={descLang} onChange={(e) => setDescLang(e.target.value)}>{langOptions}</select>
        </div>
        <div>
          <label className="label" htmlFor="fc">Fact-check on the web <Tip text="Before writing, ReelForge searches the web and writes from real sources. Afterwards it checks each claim and fixes mistakes. This reduces errors a lot, but no AI check is 100% perfect." /></label>
          <select id="fc" className="input" value={factcheck} onChange={(e) => setFactcheck(e.target.value)}>
            {FACTCHECK.map((f) => <option key={f.id} value={f.id}>{f.label}</option>)}
          </select>
          <p className="text-xs text-slate-400 mt-1.5">{FACTCHECK.find((f) => f.id === factcheck)?.help}</p>
        </div>
        <label className="sm:col-span-2 flex items-start gap-3 cursor-pointer select-none">
          <input type="checkbox" className="mt-1 size-4 accent-brand-500" checked={review} onChange={(e) => setReview(e.target.checked)} />
          <span>
            <span className="font-medium">Let me review the script first</span>
            <span className="block text-sm text-slate-400">See the script and fact-check results, edit anything, then make the video.</span>
          </span>
        </label>
      </section>

      <button className="btn-primary w-full py-4 text-lg" onClick={submit} disabled={busy}>
        {busy ? <Spinner /> : review ? <Wand2 size={20} /> : <Sparkles size={20} />}
        {review ? "Write my script" : "Make my video"}
      </button>
    </div>
  );
}
