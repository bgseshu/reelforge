# Voices, languages and music

## Voices

ReelForge uses two free voice systems and picks the best automatically:

- **Kokoro** (offline): a very natural English voice that runs on your device. Downloaded automatically the first time (about 115 MB).
- **Edge voices** (online): 300+ voices in 70+ languages, free, no account needed.

Change the default under **Settings → Defaults → Voice engine**.

## Languages

Pick the language on the Create screen. The script is written in that language and read by a native voice:
English, Spanish, Hindi, French, German, Portuguese, Italian, Japanese, Chinese, Arabic, and **Telugu (తెలుగు)**.

Telugu uses the free Microsoft voices *Mohan* (male) and *Shruti* (female), and its captions use the Noto Sans Telugu font so the letters display correctly. The offline Kokoro voice only speaks English, so Telugu always uses the online voices.

## Three language choices

On the Create screen you choose three things separately:

| Choice | What it controls | Example |
|---|---|---|
| **Script & captions language** | The language the video is written in and the words shown on screen | English |
| **Voice language** | The language the narrator speaks. If it's different from the script, the script is translated first | Telugu |
| **Title & description language** | The title, description and hashtags for the upload page | English |

So you can have English captions with a Telugu voice, or a Telugu script with a Telugu title.

!!! warning "Translation quality"
    Translation uses the free AI writer, which is weaker in some languages (Telugu especially). Read the translated narration in the script review before making the video, and edit any sentence that sounds wrong.

!!! note "Captions in Chinese and Japanese/Korean"
    The voices work in these languages, but their on-screen captions need a large font that isn't bundled yet, so captions may not display. Use the English or Latin-script captions for now.

## Music

Each video gets background music that matches its mood (calm, upbeat, epic, mysterious…). The music automatically gets quieter while the narrator speaks.

- **Built in:** if you haven't added any music, ReelForge composes a simple original background track. It's copyright-free.
- **Your own tracks:** put royalty-free music files (MP3, WAV, M4A) in the ReelForge **music** folder and name them with a mood word, e.g. `calm-morning.mp3`, `epic-trailer.mp3`:
    - Windows: `%APPDATA%\ReelForge\music`
    - Mac: `~/Library/Application Support/ReelForge/music`
    - Server: inside the `reelforge-data` volume, `music/`

Free music sources: Pixabay Music, the YouTube Audio Library, and Free Music Archive (check each track's license; CC-BY tracks need credit in your description).
