import { useEffect, useState } from "react";
import { CheckCircle2, ChevronDown, Download, ExternalLink, Eye, EyeOff, KeyRound, Smartphone, XCircle } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import {
  api, getServer, getToken, runningInDesktopApp, setConnection, testKey, watchJob,
  type Job, type SecretSetting, type Status,
} from "../api";
import { GROUPS, KEY_GUIDES, type KeyGuide } from "../keys";
import { Notice, Spinner, Tip } from "../components/ui";

type SettingsMap = Record<string, unknown>;

export default function Settings() {
  const [settings, setSettings] = useState<SettingsMap | null>(null);
  const [status, setStatus] = useState<Status | null>(null);
  const [error, setError] = useState<string | null>(null);

  const reload = () => {
    setError(null);
    api.settings().then(setSettings).catch((e) => setError(e.message));
    api.status().then(setStatus).catch(() => {});
  };
  useEffect(reload, []);

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-2xl md:text-3xl font-bold">Settings</h1>
        <p className="text-slate-400 mt-1">Connect the app, add free keys and choose defaults. Keys stay on your engine and are never shown again in full.</p>
      </header>

      <Connection onConnected={reload} />
      {error && <Notice kind="error">{error}</Notice>}

      {settings && (
        <>
          {GROUPS.map((g) => (
            <section key={g.id} className="space-y-2.5">
              <h2 className="text-lg font-semibold pt-2">{g.title}</h2>
              <p className="text-sm text-slate-400 -mt-1">{g.intro}</p>
              {KEY_GUIDES.filter((k) => k.group === g.id).map((k) => (
                <KeyCard key={k.id} guide={k} settings={settings} onSaved={(s) => { setSettings(s); api.status().then(setStatus); }} />
              ))}
            </section>
          ))}
          <Defaults settings={settings} onSaved={setSettings} />
          {status && <Models status={status} onDone={reload} />}
          <PairPhone />
        </>
      )}
    </div>
  );
}

function isSecretSet(v: unknown): boolean {
  return typeof v === "object" && v !== null && (v as SecretSetting).set;
}

function KeyCard({ guide, settings, onSaved }: { guide: KeyGuide; settings: SettingsMap; onSaved: (s: SettingsMap) => void }) {
  const configured = guide.fields.every((f) => (f.secret ? isSecretSet(settings[f.setting]) : Boolean(settings[f.setting])));
  const [open, setOpen] = useState(false);
  const [showSteps, setShowSteps] = useState(!configured);
  const [values, setValues] = useState<Record<string, string>>({});
  const [reveal, setReveal] = useState(false);
  const [busy, setBusy] = useState<"save" | "test" | "remove" | null>(null);
  const [result, setResult] = useState<{ ok: boolean; message: string } | null>(null);

  async function save() {
    const changes = Object.fromEntries(Object.entries(values).map(([k, v]) => [k, v.trim()]).filter(([, v]) => v));
    if (!Object.keys(changes).length) { setResult({ ok: false, message: "Paste the key first." }); return; }
    setBusy("save"); setResult(null);
    try {
      onSaved(await api.saveSettings(changes));
      setValues({});
      setBusy("test");
      setResult(await testKey(guide.id));
    } catch (e) { setResult({ ok: false, message: (e as Error).message }); }
    finally { setBusy(null); }
  }
  async function test() {
    setBusy("test"); setResult(null);
    try { setResult(await testKey(guide.id)); } catch (e) { setResult({ ok: false, message: (e as Error).message }); }
    finally { setBusy(null); }
  }
  async function remove() {
    if (!confirm(`Remove the saved ${guide.name} key?`)) return;
    setBusy("remove");
    try { onSaved(await api.saveSettings(Object.fromEntries(guide.fields.map((f) => [f.setting, ""])))); setResult(null); }
    finally { setBusy(null); }
  }

  return (
    <div className="card !p-0 overflow-hidden">
      <button className="w-full flex items-center gap-3 p-4 text-left" onClick={() => setOpen(!open)} aria-expanded={open}>
        <KeyRound size={18} className={configured ? "text-emerald-400" : "text-slate-500"} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold">{guide.name}</span>
            <span className={`text-[11px] rounded-full px-2 py-0.5 ${guide.cost.startsWith("Paid") ? "bg-amber-500/15 text-amber-300" : "bg-emerald-500/15 text-emerald-300"}`}>{guide.cost}</span>
            {guide.recommended && <span className="text-[11px] rounded-full px-2 py-0.5 bg-brand-500/20 text-brand-400">Recommended</span>}
          </div>
          <p className="text-xs text-slate-400 mt-0.5">{guide.why}</p>
        </div>
        <span className={`text-xs shrink-0 ${configured ? "text-emerald-400" : "text-slate-500"}`}>{configured ? "✓ Added" : "Not added"}</span>
        <ChevronDown size={18} className={`shrink-0 text-slate-400 transition ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <div className="border-t border-ink-700 p-4 space-y-4">
          <div className="rounded-xl bg-ink-800/70 p-3">
            <button className="w-full flex items-center justify-between text-sm font-semibold" onClick={() => setShowSteps(!showSteps)}>
              How do I get this {guide.fields.length > 1 ? "information" : "key"}?
              <ChevronDown size={16} className={showSteps ? "rotate-180" : ""} />
            </button>
            {showSteps && (
              <div className="mt-3 space-y-3">
                <a href={guide.url} target="_blank" rel="noreferrer" className="btn-ghost !py-2 text-sm w-full sm:w-auto">
                  <ExternalLink size={15} /> Open {new URL(guide.url).hostname.replace("www.", "")}
                </a>
                <ol className="list-decimal pl-5 space-y-1.5 text-sm text-slate-300">
                  {guide.steps.map((s, i) => <li key={i}>{s}</li>)}
                </ol>
                {guide.note && <p className="text-xs text-slate-400">{guide.note}</p>}
              </div>
            )}
          </div>

          {guide.fields.map((f) => {
            const current = settings[f.setting];
            const hint = f.secret && isSecretSet(current) ? `Saved key ending in …${(current as SecretSetting).hint ?? ""}` : !f.secret && current ? `Saved: ${current}` : f.placeholder;
            return (
              <div key={f.setting}>
                <label className="label" htmlFor={f.setting}>{f.label}</label>
                <div className="relative">
                  <input id={f.setting} className="input pr-10 font-mono text-sm" autoComplete="off" spellCheck={false}
                    type={f.secret && !reveal ? "password" : "text"} placeholder={hint ?? "Paste here"}
                    value={values[f.setting] ?? ""} onChange={(e) => setValues({ ...values, [f.setting]: e.target.value })} />
                  {f.secret && (
                    <button type="button" className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400" aria-label={reveal ? "Hide" : "Show"} onClick={() => setReveal(!reveal)}>
                      {reveal ? <EyeOff size={17} /> : <Eye size={17} />}
                    </button>
                  )}
                </div>
              </div>
            );
          })}

          <div className="flex flex-wrap gap-2">
            <button className="btn-primary" onClick={save} disabled={busy !== null}>{busy === "save" ? <Spinner /> : null} Save &amp; test</button>
            {configured && <button className="btn-ghost" onClick={test} disabled={busy !== null}>{busy === "test" ? <Spinner /> : null} Test</button>}
            {configured && <button className="btn-ghost text-rose-300" onClick={remove} disabled={busy !== null}>Remove</button>}
          </div>
          {busy === "test" && <p className="text-sm text-slate-400 flex items-center gap-2"><Spinner /> Testing the key…</p>}
          {result && (
            <p className={`text-sm flex items-start gap-2 ${result.ok ? "text-emerald-300" : "text-rose-300"}`}>
              {result.ok ? <CheckCircle2 size={17} className="shrink-0 mt-0.5" /> : <XCircle size={17} className="shrink-0 mt-0.5" />} {result.message}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function Connection({ onConnected }: { onConnected: () => void }) {
  const [url, setUrl] = useState(getServer());
  const [token, setToken] = useState(getToken());
  const [state, setState] = useState<{ ok: boolean; msg: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function check(save: boolean) {
    setBusy(true); setState(null);
    if (save) setConnection(url.trim(), token.trim());
    try {
      const h = await api.health();
      if (h.auth_required && !getToken()) setState({ ok: false, msg: "Connected, but this server needs an access token." });
      else { await api.presets(); setState({ ok: true, msg: `Connected (engine v${h.version}).` }); onConnected(); }
    } catch (e) { setState({ ok: false, msg: (e as Error).message }); }
    finally { setBusy(false); }
  }
  useEffect(() => { if (getServer()) check(false); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <section className="card space-y-3">
      <h2 className="font-semibold text-lg">Connection</h2>
      {runningInDesktopApp ? (
        <p className="text-sm text-slate-400">The desktop app runs its own video engine on this computer. Nothing to set up here.</p>
      ) : (
        <>
          <p className="text-sm text-slate-400">
            On a phone, ReelForge uses your free cloud server. The easiest way: on the desktop app (or the server page) open Settings → “Pair a phone” and scan the QR code.
            Or type the details here.
          </p>
          <div>
            <label className="label" htmlFor="srv">Server address <Tip text="Printed at the end of the server install script, e.g. https://reelforge.duckdns.org" /></label>
            <input id="srv" className="input" placeholder="https://your-server.example" value={url} onChange={(e) => setUrl(e.target.value)} inputMode="url" />
          </div>
          <div>
            <label className="label" htmlFor="tok">Access token <Tip text="Also printed by the install script (REELFORGE_API_TOKEN). It stops strangers from using your server." /></label>
            <input id="tok" className="input font-mono text-sm" type="password" value={token} onChange={(e) => setToken(e.target.value)} autoComplete="off" />
          </div>
          <button className="btn-primary" onClick={() => check(true)} disabled={busy || !url}>{busy && <Spinner />} Save &amp; connect</button>
        </>
      )}
      {state && <Notice kind={state.ok ? "ok" : "error"}>{state.msg}</Notice>}
    </section>
  );
}

function Defaults({ settings, onSaved }: { settings: SettingsMap; onSaved: (s: SettingsMap) => void }) {
  const [saving, setSaving] = useState(false);
  async function set(k: string, v: string) {
    setSaving(true);
    try { onSaved(await api.saveSettings({ [k]: v })); } finally { setSaving(false); }
  }
  const sel = (k: string, opts: [string, string][], label: string, tip?: string) => (
    <div>
      <label className="label" htmlFor={k}>{label} {tip && <Tip text={tip} />}</label>
      <select id={k} className="input" value={String(settings[k] ?? "")} onChange={(e) => set(k, e.target.value)} disabled={saving}>
        {opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </div>
  );
  return (
    <section className="card space-y-4">
      <h2 className="font-semibold text-lg">Defaults</h2>
      <div className="grid sm:grid-cols-2 gap-4">
        {sel("tts_engine", [["auto", "Automatic (recommended)"], ["kokoro", "Kokoro (offline, English)"], ["edge", "Edge voices (online, 70+ languages)"]],
          "Voice engine", "Automatic uses the offline Kokoro voice for English when it's downloaded, otherwise free online Edge voices.")}
        {sel("factcheck_mode", [["auto", "Auto (recommended)"], ["thorough", "Thorough"], ["strict", "Strict"], ["quick", "Quick"], ["off", "Off"]],
          "Fact-check default")}
        {sel("visual_source", [["auto", "Based on the style"], ["ai", "Always AI images"], ["stock", "Prefer stock footage"]], "Pictures")}
        <div>
          <label className="label" htmlFor="chain">AI writer order <Tip text="The app tries these from left to right and skips any without a key. Advanced: you can pin a model like gemini:gemini-2.5-pro." /></label>
          <input id="chain" className="input font-mono text-xs" defaultValue={String(settings.llm_chain ?? "")} onBlur={(e) => e.target.value !== settings.llm_chain && set("llm_chain", e.target.value)} />
        </div>
      </div>
    </section>
  );
}

function Models({ status, onDone }: { status: Status; onDone: () => void }) {
  const [job, setJob] = useState<Job | null>(null);
  const missing = status.models.filter((m) => !m.installed);
  useEffect(() => (job && job.status !== "done" && job.status !== "error" ? watchJob(job.id, (j) => { setJob(j); if (j.status === "done") onDone(); }) : undefined), [job?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <section className="card space-y-3">
      <h2 className="font-semibold text-lg">Free offline models</h2>
      <ul className="space-y-1.5 text-sm">
        {status.models.map((m) => (
          <li key={m.id} className="flex justify-between gap-3">
            <span>{m.label} <span className="text-slate-500">· {m.size_mb} MB</span></span>
            <span className={m.installed ? "text-emerald-400" : "text-slate-500"}>{m.installed ? "✓ Ready" : "Not downloaded"}</span>
          </li>
        ))}
      </ul>
      {missing.length > 0 && (
        job && job.status === "running"
          ? <p className="text-sm flex items-center gap-2"><Spinner /> {job.message} ({Math.round(job.progress)}%)</p>
          : <button className="btn-ghost" onClick={async () => setJob((await api.downloadModels()).job)}><Download size={16} /> Download ({missing.reduce((n, m) => n + m.size_mb, 0)} MB, one time)</button>
      )}
      {job?.status === "error" && <Notice kind="error">{job.error}</Notice>}
    </section>
  );
}

function PairPhone() {
  const [show, setShow] = useState(false);
  const server = getServer();
  const appUrl = (import.meta.env.VITE_PWA_URL as string | undefined) || (location.protocol.startsWith("http") ? location.origin : "");
  const local = /127\.0\.0\.1|localhost/.test(server);
  const link = `${appUrl}/#/pair?server=${encodeURIComponent(server)}${getToken() ? `&token=${encodeURIComponent(getToken())}` : ""}`;
  return (
    <section className="card space-y-3">
      <h2 className="font-semibold text-lg flex items-center gap-2"><Smartphone size={18} /> Pair a phone</h2>
      {local ? (
        <p className="text-sm text-slate-400">
          Phones connect to your free <b>cloud server</b>, not to this computer. Set up the server first (Help → “Host the free server”),
          connect to it above, then come back here to show the pairing QR code.
        </p>
      ) : (
        <>
          <p className="text-sm text-slate-400">Scan with the phone's camera. It opens the ReelForge app already connected to your server.</p>
          <button className="btn-ghost" onClick={() => setShow(!show)}>{show ? "Hide" : "Show"} QR code</button>
          {show && (
            <div className="space-y-2">
              <div className="bg-white p-3 rounded-xl w-fit"><QRCodeSVG value={link} size={200} /></div>
              <p className="text-xs text-slate-500 break-all">{link}</p>
              <p className="text-xs text-amber-300">This code contains your access token. Only show it to people you trust.</p>
            </div>
          )}
        </>
      )}
    </section>
  );
}
