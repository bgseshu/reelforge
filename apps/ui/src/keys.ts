// Every API key / token the app can use, with plain-language steps to get it.
// Shown in Settings ("How do I get this?") and mirrored in docs/user-guide/first-time-setup.md.

export type KeyField = { setting: string; label: string; secret: boolean; placeholder?: string };
export type KeyGuide = {
  id: string;              // used by the Test button (/api/test/{id})
  name: string;
  group: "writing" | "images" | "stock" | "research" | "paid";
  cost: string;            // shown as a badge
  why: string;             // one line: what it does for you
  recommended?: boolean;
  url: string;             // where to create the key
  steps: string[];
  fields: KeyField[];
  note?: string;
};

export const KEY_GUIDES: KeyGuide[] = [
  {
    id: "gemini", name: "Google Gemini", group: "writing", cost: "Free · no card", recommended: true,
    why: "Main script writer and fact-checker. Fast, high quality and generous free limits.",
    url: "https://aistudio.google.com/apikey",
    steps: [
      "Open the link and sign in with any Google (Gmail) account.",
      "If asked, accept the terms of service.",
      "Click the blue “Create API key” button.",
      "If it asks for a project, choose “Create API key in new project”.",
      "Click the copy icon next to the key (it starts with “AIza…”).",
      "Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "gemini_api_key", label: "Gemini API key", secret: true, placeholder: "AIza…" }],
    note: "Free tier: no credit card needed. Google may use free-tier prompts to improve its products.",
  },
  {
    id: "groq", name: "Groq", group: "writing", cost: "Free · no card", recommended: true,
    why: "Backup writer that kicks in automatically when Gemini is busy. Extremely fast.",
    url: "https://console.groq.com/keys",
    steps: [
      "Open the link and sign up with Google, GitHub or your email.",
      "On the “API Keys” page click “Create API Key”.",
      "Type any name (e.g. ReelForge) and click Submit.",
      "Copy the key now. It starts with “gsk_” and is shown only once.",
      "Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "groq_api_key", label: "Groq API key", secret: true, placeholder: "gsk_…" }],
  },
  {
    id: "openrouter", name: "OpenRouter", group: "writing", cost: "Free models",
    why: "One key for many free models (Llama, DeepSeek, Qwen…). Another automatic backup.",
    url: "https://openrouter.ai/keys",
    steps: [
      "Open the link and sign in (Google, GitHub or email).",
      "Click “Create Key”, give it a name, leave the credit limit empty.",
      "Copy the key (starts with “sk-or-”).",
      "Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "openrouter_api_key", label: "OpenRouter API key", secret: true, placeholder: "sk-or-…" }],
    note: "Models ending in “:free” cost nothing but have a small daily request limit.",
  },
  {
    id: "cerebras", name: "Cerebras", group: "writing", cost: "Free · no card",
    why: "Another very fast free backup writer.",
    url: "https://cloud.cerebras.ai",
    steps: [
      "Open the link and sign up with Google or email.",
      "In the left menu open “API Keys”.",
      "Click “Generate API Key” and copy it (starts with “csk-”).",
      "Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "cerebras_api_key", label: "Cerebras API key", secret: true, placeholder: "csk-…" }],
  },
  {
    id: "pollinations", name: "Pollinations", group: "images", cost: "Free tier", recommended: true,
    why: "Removes the 45-second wait between free AI images and unlocks better image models.",
    url: "https://enter.pollinations.ai",
    steps: [
      "Open the link and sign in (GitHub or Google).",
      "Go to the “Keys” / API keys section.",
      "Create a new secret key and copy it.",
      "Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "pollinations_api_key", label: "Pollinations key", secret: true }],
    note: "Works without any key too, just slower (about 1 image every 45 seconds).",
  },
  {
    id: "cloudflare", name: "Cloudflare Workers AI", group: "images", cost: "Free daily allowance",
    why: "Fast FLUX images, about 150+ per day free. Needs two values: Account ID and an API token.",
    url: "https://dash.cloudflare.com/sign-up",
    steps: [
      "Create a free Cloudflare account (email + password) and verify your email.",
      "Account ID: on the dashboard home, open “Workers & Pages” (or AI → Workers AI). Your Account ID is shown on the right side. Click to copy it.",
      "API token: click the person icon (top right) → “My Profile” → “API Tokens” → “Create Token”.",
      "Find the “Workers AI” template and click “Use template” → “Continue to summary” → “Create Token”.",
      "Copy the token (shown only once).",
      "Paste both values into ReelForge and press “Save & test”.",
    ],
    fields: [
      { setting: "cloudflare_account_id", label: "Account ID", secret: false, placeholder: "32 letters/numbers" },
      { setting: "cloudflare_api_token", label: "API token", secret: true },
    ],
  },
  {
    id: "huggingface", name: "Hugging Face", group: "images", cost: "Small free monthly credit",
    why: "Extra backup for AI images.",
    url: "https://huggingface.co/settings/tokens",
    steps: [
      "Create a free account at huggingface.co and confirm your email.",
      "Open the link (Settings → Access Tokens) and click “Create new token”.",
      "Choose “Fine-grained”, give it a name, and tick “Make calls to Inference Providers”.",
      "Click “Create token” and copy it (starts with “hf_”).",
      "Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "hf_token", label: "Hugging Face token", secret: true, placeholder: "hf_…" }],
  },
  {
    id: "pexels", name: "Pexels", group: "stock", cost: "Free", recommended: true,
    why: "Real stock video clips and photos for the “Realistic” style. Free for commercial use.",
    url: "https://www.pexels.com/api/",
    steps: [
      "Open the link and click “Get Started” (create a free account if needed).",
      "Fill in the short form: say it's for a personal video-making app and tick the terms.",
      "Your key appears on the page under “Your API Key”. Copy it.",
      "Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "pexels_api_key", label: "Pexels API key", secret: true }],
  },
  {
    id: "pixabay", name: "Pixabay", group: "stock", cost: "Free",
    why: "More free stock videos (used together with Pexels).",
    url: "https://pixabay.com/api/docs/",
    steps: [
      "Create a free Pixabay account and log in.",
      "Open the link. Scroll to “Parameters”: next to “key (required)” your personal key is shown in green.",
      "Copy it. Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "pixabay_api_key", label: "Pixabay API key", secret: true }],
  },
  {
    id: "brave", name: "Brave Search", group: "research", cost: "Free plan (card check)",
    why: "Optional extra search engine for fact-checking. Works fine without it (DuckDuckGo + Wikipedia are used).",
    url: "https://api-dashboard.search.brave.com",
    steps: [
      "Open the link and sign up.",
      "Choose the Free plan (Brave may ask for a card to verify you, without charging it).",
      "Open “API Keys”, create a key and copy it.",
      "Paste it into the key box in ReelForge and press “Save & test”.",
    ],
    fields: [{ setting: "brave_api_key", label: "Brave Search API key", secret: true }],
  },
  {
    id: "searxng", name: "SearXNG (your own search)", group: "research", cost: "Free · self-hosted",
    why: "Unlimited private search for fact-checking. Already included on the free cloud server.",
    url: "https://docs.searxng.org",
    steps: [
      "If you set up the ReelForge cloud server with the install script, SearXNG is already running there.",
      "Enter its address, e.g. http://localhost:8888 on the server itself.",
      "Press “Save & test”.",
    ],
    fields: [{ setting: "searxng_url", label: "SearXNG address", secret: false, placeholder: "http://localhost:8888" }],
  },
  {
    id: "anthropic", name: "Anthropic Claude", group: "paid", cost: "Paid",
    why: "Top-quality writing if you want to pay. Not required.",
    url: "https://console.anthropic.com/settings/keys",
    steps: ["Sign up at console.anthropic.com and add billing.", "Settings → API Keys → “Create Key”, then copy it (starts with “sk-ant-”).", "Paste it into the key box in ReelForge and press “Save & test”."],
    fields: [{ setting: "anthropic_api_key", label: "Anthropic API key", secret: true, placeholder: "sk-ant-…" }],
  },
  {
    id: "openai", name: "OpenAI", group: "paid", cost: "Paid",
    why: "Alternative paid writer. Not required.",
    url: "https://platform.openai.com/api-keys",
    steps: ["Sign up at platform.openai.com and add billing.", "Open API keys → “Create new secret key”, then copy it.", "Paste it into the key box in ReelForge and press “Save & test”."],
    fields: [{ setting: "openai_api_key", label: "OpenAI API key", secret: true, placeholder: "sk-…" }],
  },
];

export const GROUPS: { id: KeyGuide["group"]; title: string; intro: string }[] = [
  { id: "writing", title: "AI writer (scripts & fact-checking)", intro: "Add at least one free key. Gemini + Groq is the best free combo. If one is busy, the app switches to the next automatically." },
  { id: "images", title: "AI images", intro: "Optional. Without a key, images are free but slow (about 1 every 45 seconds). One free key makes it much faster." },
  { id: "stock", title: "Stock footage", intro: "Optional. Needed for the “Realistic” style with real video clips." },
  { id: "research", title: "Fact-check search", intro: "Optional. Fact-checking already works for free with DuckDuckGo and Wikipedia." },
  { id: "paid", title: "Paid AI (optional)", intro: "Only if you want premium models. Everything works without these." },
];
