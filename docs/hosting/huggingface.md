# Free server on Hugging Face (simplest)

Hugging Face **Spaces** can run the ReelForge engine for free without any server administration.

**Good to know:** free Spaces **go to sleep** after about 2 days without use (the first request then takes about a minute to wake it), and files are deleted when the Space restarts, so download finished videos. For an always-on server, use [Oracle](oracle-free.md).

**What you need:** a free Hugging Face account. **How long it takes:** 15 minutes.

## Steps

1. Create a free account at **[huggingface.co/join](https://huggingface.co/join)** and confirm your email.
2. Go to **[huggingface.co/new-space](https://huggingface.co/new-space)**.
3. **Space name:** `reelforge-engine`. **SDK:** choose **Docker** → **Blank**. **Hardware:** *CPU basic · Free*. Visibility: **Public** (required for free hardware; your token still protects it).
4. Click **Create Space**.
5. Open the **Files** tab → **Add file → Upload files** and upload the two files from the ReelForge code folder `deploy/huggingface/`: **`Dockerfile`** and **`README.md`** (replace the existing README). Click **Commit**.
    - If your copy of the code lives on your own GitHub, first edit the `ARG REPO=` line in the Dockerfile to your repository address.
6. Open **Settings → Variables and secrets → New secret**:
    - Name `REELFORGE_API_TOKEN`, value: a long random password (e.g. from a password manager). **Write it down.**
    - Optional: add your free keys as secrets too, e.g. `GEMINI_API_KEY`, `GROQ_API_KEY`, `POLLINATIONS_API_KEY`.
7. Wait for the status to show **Running** (first build: about 10 minutes).
8. Your server address is `https://YOUR-USERNAME-reelforge-engine.hf.space`.

**Next:** [Put the phone app online](mobile-app.md), then [Connect a phone](connect-phone.md) using that address and the token.
