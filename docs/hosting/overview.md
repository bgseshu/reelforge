# Hosting overview

**Only needed for phones.** The Windows and Mac apps do everything on the computer itself.

Phones aren't powerful enough to edit videos, so the phone app sends the work to a **server**: a computer on the internet that's always on. You set it up **once**, it costs **$0**, and then anyone you give the link to can make videos from their phone.

```
  Phone (ReelForge web app)  ──internet──▶  Your free server (ReelForge engine)
  installed from a link                       writes, checks, voices, renders
        ▲                                            │
        └──────── finished video ◀───────────────────┘
```

## What you'll set up

| Piece | Free service | Guide |
|---|---|---|
| The server | **Oracle Cloud Always Free** (recommended: 4 CPU, 24 GB, always on), or **Hugging Face Spaces** (simplest, but sleeps when unused) | [Oracle](oracle-free.md) · [Hugging Face](huggingface.md) |
| The phone app (web address people open) | **Cloudflare Pages** | [Put the phone app online](mobile-app.md) |
| Connecting phones | QR code | [Connect a phone](connect-phone.md) |

## Cost

| Item | Cost |
|---|---|
| Oracle Always Free server | $0 (a card is asked for identity check only) |
| Cloudflare Pages | $0 |
| Web address + HTTPS certificate | $0 (`yourname.pages.dev` + automatic certificates) |
| AI services | $0 with free keys |
| **Total** | **$0** |

**How long it takes:** about 45 minutes the first time.
