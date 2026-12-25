"""Languages the app supports: names, free Microsoft voices, and caption fonts.

Three independent choices use this table:
- script language: the language the narration and on-screen captions are written in
- voice language: the language the voice speaks (narration is translated if it differs)
- description language: the language of the title, description and hashtags

Fonts are bundled (SIL Open Font License) so every script displays on any computer.
Chinese and Japanese/Korean captions need a CJK font that isn't bundled yet, so their
voices work but their on-screen captions may not display; see the docs.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Lang:
    code: str
    name: str         # English name, used in prompts
    native: str       # name written in the language itself, shown in the UI
    voice: str        # default free Microsoft (Edge) voice
    font_family: str  # family name inside the font file
    font_file: str    # file in engine/assets/fonts


ANTON = ("Anton", "Anton-Regular.ttf")
NOTO = ("Noto Sans", "NotoSans-Bold.ttf")


def _l(code, name, native, voice, font=NOTO):
    return Lang(code, name, native, voice, font[0], font[1])


LANGS: dict[str, Lang] = {l.code: l for l in [
    _l("en", "English", "English", "en-US-AndrewMultilingualNeural", ANTON),
    _l("es", "Spanish", "Español", "es-MX-JorgeNeural"),
    _l("fr", "French", "Français", "fr-FR-HenriNeural"),
    _l("de", "German", "Deutsch", "de-DE-ConradNeural"),
    _l("pt", "Portuguese", "Português", "pt-BR-AntonioNeural"),
    _l("it", "Italian", "Italiano", "it-IT-DiegoNeural"),
    _l("nl", "Dutch", "Nederlands", "nl-NL-MaartenNeural"),
    _l("pl", "Polish", "Polski", "pl-PL-MarekNeural"),
    _l("tr", "Turkish", "Türkçe", "tr-TR-AhmetNeural"),
    _l("id", "Indonesian", "Bahasa Indonesia", "id-ID-ArdiNeural"),
    _l("vi", "Vietnamese", "Tiếng Việt", "vi-VN-NamMinhNeural"),
    _l("ru", "Russian", "Русский", "ru-RU-DmitryNeural"),
    _l("hi", "Hindi", "हिन्दी", "hi-IN-MadhurNeural",
       ("Noto Sans Devanagari", "NotoSansDevanagari-Bold.ttf")),
    _l("mr", "Marathi", "मराठी", "mr-IN-ManoharNeural",
       ("Noto Sans Devanagari", "NotoSansDevanagari-Bold.ttf")),
    _l("te", "Telugu", "తెలుగు", "te-IN-MohanNeural",
       ("Noto Sans Telugu", "NotoSansTelugu-Bold.ttf")),
    _l("ta", "Tamil", "தமிழ்", "ta-IN-ValluvarNeural",
       ("Noto Sans Tamil", "NotoSansTamil-Bold.ttf")),
    _l("kn", "Kannada", "ಕನ್ನಡ", "kn-IN-GaganNeural",
       ("Noto Sans Kannada", "NotoSansKannada-Bold.ttf")),
    _l("ml", "Malayalam", "മലയാളം", "ml-IN-MidhunNeural",
       ("Noto Sans Malayalam", "NotoSansMalayalam-Bold.ttf")),
    _l("bn", "Bengali", "বাংলা", "bn-IN-BashkarNeural",
       ("Noto Sans Bengali", "NotoSansBengali-Bold.ttf")),
    _l("gu", "Gujarati", "ગુજરાતી", "gu-IN-NiranjanNeural",
       ("Noto Sans Gujarati", "NotoSansGujarati-Bold.ttf")),
    _l("ur", "Urdu", "اردو", "ur-IN-SalmanNeural",
       ("Noto Sans Arabic", "NotoSansArabic-Bold.ttf")),
    _l("ar", "Arabic", "العربية", "ar-SA-HamedNeural",
       ("Noto Sans Arabic", "NotoSansArabic-Bold.ttf")),
    _l("ja", "Japanese", "日本語", "ja-JP-KeitaNeural"),
    _l("zh", "Chinese", "中文", "zh-CN-YunxiNeural"),
    _l("ko", "Korean", "한국어", "ko-KR-HyunsuMultilingualNeural"),
]}


def get(code: str | None) -> Lang:
    return LANGS.get(code or "en", LANGS["en"])


def name(code: str | None) -> str:
    return get(code).name


def font_family(code: str | None) -> str:
    return get(code).font_family


def font_file(code: str | None) -> str:
    return get(code).font_file


def choices() -> list[dict]:
    return [{"code": l.code, "name": l.name, "native": l.native, "voice": l.voice} for l in LANGS.values()]
