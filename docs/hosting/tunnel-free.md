# Free test server from your own computer (Cloudflare Tunnel)

Fastest way to try the phone app today, with **no card and no account**. Your computer runs the ReelForge engine and a free Cloudflare tunnel gives it a temporary public address.

!!! warning "Limits"
    Your computer must stay on and awake while phones use it. The address changes each time you start the tunnel, so you'd re-pair phones. Use this for testing; use [Oracle](oracle-free.md) for something always on.

**What you need:** a Mac or Windows computer, and [Homebrew](https://brew.sh) (Mac) or the Windows installer from [Cloudflare's docs](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/).

## Steps (Mac)

1. Open Terminal and install the tunnel tool:
   ```
   brew install cloudflared
   ```
2. In the ReelForge folder, start the engine with a token (pick any long random text as `TOKEN`):
   ```
   cd ~/projects/reelforge/engine
   REELFORGE_API_TOKEN=TOKEN .venv/bin/python -m engine serve --host 127.0.0.1 --port 8756
   ```
3. In a **second** Terminal window, open the tunnel:
   ```
   cloudflared tunnel --url http://127.0.0.1:8756
   ```
4. Copy the address it prints, something like `https://random-words.trycloudflare.com`.
5. On the phone app, go to **Settings → Connection**, paste that address and your `TOKEN`, then tap **Save & connect**.

!!! note "Verify it first"
    Open `https://<your-address>/api/health` in a browser. You should see `"ok":true`. If you see an error, the tunnel or engine isn't running.

**Next:** [Put the phone app online](mobile-app.md) (Cloudflare Pages is free), then [connect a phone](connect-phone.md).
