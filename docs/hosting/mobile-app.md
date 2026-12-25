# Put the phone app online (Cloudflare Pages)

This gives you a web address like **`https://reelforge.pages.dev`** that people open on their phone to install ReelForge. Free, with unlimited visitors and automatic HTTPS.

**What you need:** the ReelForge code in a GitHub account (click **Fork** on the ReelForge GitHub page to get your own copy) and a free Cloudflare account.
**How long it takes:** 10 minutes.

## Steps

1. Sign up at **[dash.cloudflare.com/sign-up](https://dash.cloudflare.com/sign-up)** (free) and verify your email.
2. In the left menu open **Workers & Pages** → **Create** → **Pages** tab → **Connect to Git**.
3. Click **Connect GitHub**, allow access, and pick your **reelforge** repository → **Begin setup**.
4. Fill in **Build settings** exactly:
    | Setting | Value |
    |---|---|
    | Project name | `reelforge` (becomes reelforge.pages.dev, or pick another) |
    | Production branch | `main` |
    | Framework preset | `Vite` |
    | Build command | `npm run build` |
    | Build output directory | `dist` |
    | Root directory (advanced) | `apps/ui` |
5. Click **Save and Deploy**. After 1–2 minutes you get your address, e.g. `https://reelforge.pages.dev`.
6. Every time the code on GitHub changes, Cloudflare updates the app automatically, and phones get the update the next time they open it.

## Share it

- Send people the address, or
- make a **pairing QR code** that also connects them to your server: [Connect a phone](connect-phone.md).

??? info "Alternatives"
    GitHub Pages or Netlify also work: build with `npm run build` in `apps/ui` and publish the `dist` folder.
