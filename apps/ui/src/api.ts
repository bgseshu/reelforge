// Typed client for the ReelForge engine API.
// Desktop: the engine runs on this computer (http://127.0.0.1:8756).
// Phone (PWA): the engine runs on your free cloud server; pair once with a QR code / link.

export type Word = { text: string; start: number; end: number };
export type Scene = {
  index: number; narration: string; visual_prompt: string; stock_query: string;
  chapter?: string | null; visual_source?: "ai" | "stock" | null; visual_path?: string | null;
  visual_is_video: boolean; camera?: string | null; audio_path?: string | null;
  duration: number; words: Word[]; spoken_text?: string | null;
};
export type Claim = {
  id: number; scene_index: number; claim: string; importance: number;
  verdict: "supported" | "contradicted" | "unverified" | "pending";
  evidence: string; source_url?: string | null; source_title?: string | null;
  correction?: string | null; status: "open" | "fixed" | "accepted" | "removed" | "softened";
  original_narration?: string | null;
};
export type Project = {
  id: string; topic: string; format: string; style: string; language: string; voice?: string | null;
  title: string; description: string; hashtags: string[]; music_mood: string;
  scenes: Scene[]; llm_used?: string | null; output_path?: string | null; thumbnail_path?: string | null;
  category?: string | null; factcheck_mode: string; sources: { id: number; title: string; url: string }[];
  claims: Claim[]; disclaimer?: string | null; status: string; error?: string | null;
  scene_count?: number;
  voice_language?: string | null; description_language?: string | null;
};
export type Job = {
  id: string; kind: string; project_id: string | null; status: "queued" | "running" | "done" | "error";
  progress: number; message: string; error?: string | null; log: string[];
};
export type Presets = {
  formats: Record<string, { label: string; width: number; height: number; min_seconds: number; max_seconds: number }>;
  styles: Record<string, { label: string; prefer: string }>;
  languages: { code: string; name: string; native: string; voice: string }[];
  default_voices: Record<string, string>; cameras: string[];
};
export type Status = {
  llm: { name: string; label: string; model: string; free: boolean; ready: boolean; signup_url: string }[];
  llm_chain: string; images: { providers: string[]; slow: boolean }; stock: boolean;
  models: { id: string; label: string; size_mb: number; installed: boolean; required: boolean }[];
  kokoro: boolean; depth: boolean;
};
export type SecretSetting = { set: boolean; hint: string | null };

const LS_URL = "rf.server";
const LS_TOKEN = "rf.token";
const isTauri = typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;
export const DEFAULT_LOCAL = "http://127.0.0.1:8756";

export function getServer(): string {
  return localStorage.getItem(LS_URL) || (isTauri || location.hostname === "localhost" ? DEFAULT_LOCAL : "");
}
export function getToken(): string { return localStorage.getItem(LS_TOKEN) || ""; }
export function setConnection(url: string, token: string) {
  localStorage.setItem(LS_URL, url.replace(/\/+$/, ""));
  if (token) localStorage.setItem(LS_TOKEN, token); else localStorage.removeItem(LS_TOKEN);
}
export const runningInDesktopApp = isTauri;

/** Pairing links look like  https://app/#/pair?server=https://x&token=abc  */
export function consumePairingLink(): boolean {
  const m = location.hash.match(/#\/pair\?(.*)$/);
  if (!m) return false;
  const q = new URLSearchParams(m[1]);
  const server = q.get("server");
  if (!server) return false;
  setConnection(server, q.get("token") || "");
  history.replaceState(null, "", location.pathname + "#/");
  return true;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) { super(message); this.status = status; }
}

async function req<T>(path: string, init: RequestInit = {}): Promise<T> {
  const server = getServer();
  if (!server) throw new ApiError("Not connected to a ReelForge engine yet. Open Settings to connect.", 0);
  let res: Response;
  try {
    res = await fetch(server + path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(getToken() ? { Authorization: `Bearer ${getToken()}` } : {}), ...init.headers },
    });
  } catch {
    throw new ApiError(runningInDesktopApp
      ? "The video engine is not responding. Restart the app."
      : "Can't reach your ReelForge server. Check your internet or the server address in Settings.", 0);
  }
  if (!res.ok) {
    let msg = res.statusText;
    try { msg = (await res.json()).detail ?? msg; } catch { /* not JSON */ }
    throw new ApiError(typeof msg === "string" ? msg : JSON.stringify(msg), res.status);
  }
  return res.json() as Promise<T>;
}

/** URL usable in <video>/<img> tags (they can't send headers, so the token goes in the query). */
export function fileUrl(path: string, bust?: string | number): string {
  const t = getToken();
  const q = new URLSearchParams();
  if (t) q.set("token", t);
  if (bust !== undefined) q.set("v", String(bust));
  return `${getServer()}${path}${q.toString() ? "?" + q : ""}`;
}

export const api = {
  health: () => req<{ ok: boolean; version: string; auth_required: boolean }>("/api/health"),
  presets: () => req<Presets>("/api/presets"),
  status: () => req<Status>("/api/status"),
  voices: (language: string) => req<{ id: string; gender: string; locale: string; name: string }[]>(`/api/voices?language=${language}`),
  settings: () => req<Record<string, unknown>>("/api/settings"),
  saveSettings: (changes: Record<string, unknown>) => req<Record<string, unknown>>("/api/settings", { method: "PUT", body: JSON.stringify(changes) }),
  projects: () => req<Project[]>("/api/projects"),
  project: (id: string) => req<{ project: Project; job: Job | null }>(`/api/projects/${id}`),
  create: (body: { topic: string; format: string; style: string; language: string; voice_language?: string; description_language?: string; voice?: string | null; factcheck?: string; auto: boolean }) =>
    req<{ project: Project; job: Job }>("/api/projects", { method: "POST", body: JSON.stringify(body) }),
  edit: (id: string, body: Partial<Project>) => req<{ project: Project }>(`/api/projects/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  rewrite: (id: string) => req<{ job: Job }>(`/api/projects/${id}/script`, { method: "POST" }),
  render: (id: string) => req<{ job: Job }>(`/api/projects/${id}/render`, { method: "POST" }),
  remove: (id: string) => req<{ ok: boolean }>(`/api/projects/${id}`, { method: "DELETE" }),
  claim: (id: string, cid: number, action: "accept" | "remove" | "apply_fix" | "recheck") =>
    req<{ project: Project }>(`/api/projects/${id}/claims/${cid}`, { method: "POST", body: JSON.stringify({ action }) }),
  job: (id: string) => req<Job>(`/api/jobs/${id}`),
  downloadModels: () => req<{ job: Job }>("/api/models/download", { method: "POST", body: "null" }),
};

/** Live job progress over WebSocket, with polling fallback (some networks block WebSockets). */
export function watchJob(jobId: string, onUpdate: (j: Job) => void): () => void {
  let stopped = false;
  let ws: WebSocket | null = null;
  let poll: number | undefined;
  const startPolling = () => {
    if (poll || stopped) return;
    poll = window.setInterval(async () => {
      try {
        const j = await api.job(jobId);
        onUpdate(j);
        if (j.status === "done" || j.status === "error") stop();
      } catch { /* keep trying */ }
    }, 2000);
  };
  try {
    const wsUrl = getServer().replace(/^http/, "ws") + `/api/ws/jobs/${jobId}` + (getToken() ? `?token=${getToken()}` : "");
    ws = new WebSocket(wsUrl);
    ws.onmessage = (e) => {
      const j = JSON.parse(e.data) as Job;
      if ((j as unknown as { error?: string }).error && !j.id) return;
      onUpdate(j);
      if (j.status === "done" || j.status === "error") stop();
    };
    ws.onerror = () => startPolling();
    ws.onclose = () => { if (!stopped) startPolling(); };
  } catch { startPolling(); }
  function stop() { stopped = true; ws?.close(); if (poll) clearInterval(poll); }
  return stop;
}

export const testKey = (name: string) => req<{ ok: boolean; message: string }>(`/api/test/${name}`, { method: "POST" });
