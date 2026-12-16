"""Open HeathCast in one window.

The page explains a site, or answers a question, for people who cannot see,
hear, or follow long text. The website itself is not changed.
"""

import asyncio
import base64
import ctypes
import json
import os
import struct
import sys
import tempfile
import threading
import time
import wave
import webbrowser
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def _fix_stdio():
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _note(text):
    try:
        path = Path(__file__).resolve().parent / "heathcast-error.log"
        path.write_text(str(text), encoding="utf-8")
    except Exception:
        pass
    if os.name != "nt":
        return
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, str(text), "HeathCast", 0x10)
    except Exception:
        pass


_fix_stdio()

try:
    import requests
    import edge_tts
    from assist import ask, language_label
except Exception as error:
    _note("HeathCast could not start.\n\n" + str(error))
    raise SystemExit(1)


ROOT = Path(__file__).resolve().parent
PORT = 8765
_VOICE_ROWS = None
_AUDIO = {}

FALLBACK_VOICES = (
    ("en-US", "en-US-AriaNeural", "en-US-AndrewNeural"),
    ("en-GB", "en-GB-SoniaNeural", "en-GB-RyanNeural"),
    ("fa-IR", "fa-IR-DilaraNeural", "fa-IR-FaridNeural"),
    ("ru-RU", "ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"),
)


def fallback_rows():
    rows = []
    for locale, woman, man in FALLBACK_VOICES:
        rows.append({"locale": locale, "label": language_label(locale), "woman": woman, "man": man})
    return rows


def load_voice_rows():
    voices = asyncio.run(edge_tts.list_voices())
    found = {}
    for item in voices:
        if "Multilingual" in item["ShortName"]:
            continue
        locale = item["Locale"]
        if locale.split("-")[0].lower() in ("az", "he", "iw"):
            continue
        slot = found.setdefault(locale, {})
        gender = "woman" if item["Gender"] == "Female" else "man"
        slot.setdefault(gender, item["ShortName"])
    rows = []
    for locale, genders in found.items():
        if not genders:
            continue
        rows.append(
            {
                "locale": locale,
                "label": language_label(locale),
                "woman": genders.get("woman", ""),
                "man": genders.get("man", ""),
            }
        )
    rows.append(
        {
            "locale": "hy-AM",
            "label": language_label("hy-AM"),
            "woman": "",
            "man": "",
        }
    )
    rows.sort(key=lambda row: (row["locale"] != "en-US", not row["locale"].startswith("en"), row["label"]))
    return rows


def voice_rows():
    global _VOICE_ROWS
    if _VOICE_ROWS is not None:
        return _VOICE_ROWS
    try:
        rows = load_voice_rows()
    except Exception:
        return fallback_rows()
    if rows:
        _VOICE_ROWS = rows
        return rows
    return fallback_rows()


def choose_voice(requested, locale):
    import re

    if re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]+)+Neural", requested or ""):
        return requested
    rows = _VOICE_ROWS if _VOICE_ROWS is not None else fallback_rows()
    for row in rows:
        if row["locale"] == locale:
            return row.get("woman") or row.get("man") or "en-US-AriaNeural"
    return "en-US-AriaNeural"


def synthesize(text, voice):
    key = (voice, text)
    cached = _AUDIO.get(key)
    if cached:
        return cached

    async def run():
        communicate = edge_tts.Communicate((text or "")[:500], voice)
        audio = bytearray()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])
        return bytes(audio)

    audio = asyncio.run(run())
    if audio:
        if len(_AUDIO) > 24:
            _AUDIO.clear()
        _AUDIO[key] = audio
    return audio


def logo_bytes():
    for name in ("logo.png", "logo.jpg"):
        path = ROOT / name
        if path.is_file() and path.stat().st_size:
            mime = "image/png" if name.endswith(".png") else "image/jpeg"
            return path.read_bytes(), mime
    if LOGO_PNG.strip():
        return base64.b64decode(LOGO_PNG), "image/png"
    return b"", "image/png"


PAGE_PACKED = """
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
"""


def _google_one(pcm, rate, locale):
    key = "AIzaSyBOti4mM-6x9WDnZIjIeyEU21OpBXqWBgw"
    address = (
        "https://www.google.com/speech-api/v2/recognize?client=chromium&lang=%s&key=%s"
        % (locale or "en-US", key)
    )
    response = requests.post(
        address,
        data=pcm,
        headers={"Content-Type": "audio/l16; rate=%s" % int(rate)},
        timeout=12,
    )
    for line in response.text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except Exception:
            continue
        for result in data.get("result") or []:
            alternatives = result.get("alternative") or []
            if alternatives and alternatives[0].get("transcript"):
                text = alternatives[0]["transcript"].strip()
                score = alternatives[0].get("confidence")
                if score is None:
                    score = 0.35
                return text, float(score)
    return "", 0


def _script_ok(locale, text):
    import re

    persian = bool(re.search(r"[\u0600-\u06FF]", text))
    cyrillic = bool(re.search(r"[\u0400-\u04FF]", text))
    armenian = bool(re.search(r"[\u0530-\u058F]", text))
    greek = bool(re.search(r"[\u0370-\u03FF]", text))
    hebrew = bool(re.search(r"[\u0590-\u05FF]", text))
    kana = bool(re.search(r"[\u3040-\u30FF]", text))
    hangul = bool(re.search(r"[\uAC00-\uD7AF]", text))
    cjk = bool(re.search(r"[\u4E00-\u9FFF]", text))
    thai = bool(re.search(r"[\u0E00-\u0E7F]", text))
    if locale.startswith("fa") or locale.startswith("ar") or locale.startswith("ur"):
        return persian and not cyrillic and not armenian
    if locale.startswith(("ru", "uk", "bg", "sr", "mk")):
        return cyrillic and not persian and not armenian
    if locale.startswith("hy"):
        return armenian
    if locale.startswith("el"):
        return greek
    if locale.startswith("he") or locale.startswith("iw"):
        return hebrew
    if locale.startswith("ja"):
        return kana or cjk
    if locale.startswith("ko"):
        return hangul
    if locale.startswith("zh"):
        return cjk and not kana and not hangul
    if locale.startswith("th"):
        return thai
    return not (persian or cyrillic or armenian or greek or hebrew or kana or hangul or cjk or thai)


_HINTS = {
    "en": (
        "the", "is", "are", "what", "who", "today", "date", "time", "how", "where",
        "this", "that", "you", "can", "hear", "me", "yes", "please", "help", "stop", "read",
    ),
    "fr": ("le", "la", "les", "est", "une", "des", "que", "qui", "dans", "pour", "aujourd", "quelle", "date"),
    "de": ("der", "die", "das", "ist", "und", "wie", "nicht", "ein", "heute", "spät"),
    "es": ("el", "los", "que", "qué", "hora", "está", "hoy", "una", "por", "ahora"),
    "it": ("il", "che", "una", "oggi", "chi", "non", "per", "sono"),
    "pt": ("os", "que", "não", "uma", "hoje", "para", "como"),
    "tr": ("bir", "bugün", "nedir", "tarih", "için", "nasıl"),
    "nl": ("het", "een", "van", "niet", "wat", "hoe"),
    "pl": ("się", "nie", "jest", "jak"),
    "ru": ("что", "это", "как", "кто", "такая", "сегодня"),
    "fa": ("است", "امروز", "کیست", "چیست", "چند"),
    "ar": ("ما", "هو", "هي", "في", "من", "اليوم"),
    "hy": ("է", "ինչ", "այսօր"),
    "ko": ("오늘", "날짜", "뭐", "예요", "입니다", "어떻게", "어디", "누구"),
    "ja": ("今日", "何", "です", "ですか"),
    "zh": ("今天", "什么", "几号", "怎么"),
}


def _latin_locale(locale):
    return not locale.startswith(
        (
            "fa", "ar", "ur", "ru", "uk", "bg", "sr", "mk", "hy", "el", "he", "iw",
            "ja", "ko", "zh", "th", "hi", "bn", "ta", "gu", "kn", "ml", "mr", "te",
            "ne", "si", "km", "lo", "my", "am", "ka", "pa",
        )
    )


def _hint_bonus(locale, text):
    words = {word.strip("!?؟.,;:«»\"'").lower() for word in text.split()}
    hits = 0
    for hint in _HINTS.get(locale.split("-")[0], ()):
        if hint in words or ((not hint.isascii() or len(hint) >= 4) and any(hint in word for word in words)):
            hits += 1
    return min(hits, 5) * 0.06


def _script_bonus(locale, text):
    if _latin_locale(locale):
        return 0
    letters = [character for character in text if not character.isascii() and not character.isspace()]
    if len(letters) < 3:
        return 0
    hangul = sum(1 for character in letters if "\uAC00" <= character <= "\uD7AF")
    kana = sum(1 for character in letters if "\u3040" <= character <= "\u30FF")
    cjk = sum(1 for character in letters if "\u4E00" <= character <= "\u9FFF")
    if locale.startswith("ja") and cjk == 0 and kana:
        return 0
    return 0.12


def _rank(item):
    return item[2] + _hint_bonus(item[0], item[1]) + _script_bonus(item[0], item[1])


def _pick_heard(results, preferred):
    good = []
    for locale, text, score in results:
        text = (text or "").strip()
        if not text or not _script_ok(locale, text):
            continue
        good.append((locale, text, score, len(text.split())))
    if not good:
        return "", preferred
    long_latin = [item for item in good if _latin_locale(item[0]) and item[3] >= 3]
    if long_latin:
        best_latin = max(item[2] for item in long_latin)
        grounded = any(_hint_bonus(item[0], item[1]) >= 0.12 for item in long_latin)
        cutoff = best_latin + (0.2 if grounded else -0.08)
        kept = []
        for item in good:
            if _latin_locale(item[0]):
                if item[3] >= 3 or item[2] >= 0.85:
                    kept.append(item)
            elif item[2] >= cutoff:
                kept.append(item)
        if kept:
            good = kept
    elif any(item[3] >= 3 for item in good):
        kept = [item for item in good if item[3] >= 3 or item[2] >= 0.85]
        if kept:
            good = kept
    for item in good:
        if item[0] == preferred and item[3] >= 2 and item[2] >= 0.5:
            best_other = max((other[2] for other in good if other[0] != preferred), default=0)
            if item[2] + 0.2 >= best_other:
                return item[1], item[0]
    best = max(_rank(item) for item in good)
    close = [item for item in good if best - _rank(item) <= 0.04]
    for item in close:
        if item[0] == preferred:
            return item[1], item[0]
    good.sort(key=_rank, reverse=True)
    top = good[0]
    families = (("ru-RU", ("ru", "uk")), ("en-US", ("en",)), ("zh-CN", ("zh",)), ("pt-BR", ("pt",)), ("ar-SA", ("ar",)))
    for primary, prefixes in families:
        if top[0].split("-")[0] not in prefixes:
            continue
        group = [item for item in close if item[0].split("-")[0] in prefixes]
        for item in group:
            if item[0] == primary:
                return item[1], item[0]
    return top[1], top[0]


HEAR_LOCALES = (
    "fa-IR",
    "en-US",
    "en-GB",
    "ru-RU",
    "hy-AM",
    "ar-SA",
    "tr-TR",
    "fr-FR",
    "de-DE",
    "es-ES",
    "it-IT",
    "pt-BR",
    "zh-CN",
    "zh-TW",
    "ja-JP",
    "ko-KR",
    "hi-IN",
    "pl-PL",
    "uk-UA",
    "el-GR",
    "nl-NL",
    "sv-SE",
    "da-DK",
    "fi-FI",
    "nb-NO",
    "cs-CZ",
    "ro-RO",
    "hu-HU",
    "th-TH",
    "vi-VN",
    "id-ID",
    "ms-MY",
    "he-IL",
    "bn-IN",
    "ta-IN",
    "ur-PK",
    "ca-ES",
    "hr-HR",
    "sk-SK",
    "bg-BG",
    "sr-RS",
    "fil-PH",
    "sw-KE",
    "af-ZA",
    "gu-IN",
    "kn-IN",
    "ml-IN",
    "mr-IN",
    "te-IN",
    "ne-NP",
    "si-LK",
    "km-KH",
    "lo-LA",
    "my-MM",
    "am-ET",
    "ka-GE",
)


def _ask_locales(pcm, rate, locales):
    from concurrent.futures import ThreadPoolExecutor

    def job(item):
        try:
            text, score = _google_one(pcm, rate, item)
            return item, text, score, True
        except Exception:
            return item, "", 0, False

    found = []
    reached = False
    with ThreadPoolExecutor(max_workers=4) as pool:
        for item, text, score, ok in pool.map(job, locales):
            if ok:
                reached = True
            if text:
                found.append((item, text, score))
    return found, reached


def google_speech(pcm, rate, locale):
    preferred = locale or "en-US"
    first = []
    for item in (preferred,) + HEAR_LOCALES[:18]:
        if item not in first:
            first.append(item)
    found, reached = _ask_locales(pcm, rate, first)
    if not reached:
        raise RuntimeError("network")
    text, heard = _pick_heard(found, preferred)
    winner = 0
    for item, heard_text, score in found:
        if item == heard and heard_text == text:
            winner = _rank((item, heard_text, score, 0))
    if text and winner >= 1.0:
        return text, heard
    rest = [item for item in HEAR_LOCALES if item not in first]
    more, reached_more = _ask_locales(pcm, rate, rest)
    if not reached and not reached_more:
        raise RuntimeError("network")
    return _pick_heard(found + more, preferred)


_LISTEN_STOP = threading.Event()
_HOTKEY = None


def listen_stop():
    _LISTEN_STOP.set()
    return {"ok": True}


def pcm_to_16k(pcm, rate):
    rate = int(rate or 16000)
    if rate <= 0 or rate == 16000 or len(pcm) < 4:
        return pcm, 16000
    count = len(pcm) // 2
    step = rate / 16000.0
    out = bytearray()
    pos = 0.0
    while int(pos) < count:
        sample = struct.unpack_from("<h", pcm, int(pos) * 2)[0]
        out.extend(struct.pack("<h", sample))
        pos += step
    return bytes(out), 16000


def _record_windows(seconds):
    if os.name != "nt":
        return b"", 16000, "no-engine"
    try:
        pcm, rate = _wave_in(seconds)
    except Exception:
        pcm, rate = b"", 16000
    if pcm:
        return pcm, rate, ""
    try:
        path = _mci_record(seconds)
    except Exception:
        path = ""
    if not path:
        return b"", 16000, "mic"
    try:
        pcm, rate = wav_pcm(path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    if not pcm:
        return b"", 16000, "mic"
    return pcm, rate, ""


def _wave_in(seconds):
    winmm = ctypes.windll.winmm
    WAVE_MAPPER = 0xFFFFFFFF
    CALLBACK_NULL = 0

    class WAVEFORMATEX(ctypes.Structure):
        _fields_ = [
            ("wFormatTag", ctypes.c_ushort),
            ("nChannels", ctypes.c_ushort),
            ("nSamplesPerSec", ctypes.c_uint),
            ("nAvgBytesPerSec", ctypes.c_uint),
            ("nBlockAlign", ctypes.c_ushort),
            ("wBitsPerSample", ctypes.c_ushort),
            ("cbSize", ctypes.c_ushort),
        ]

    class WAVEHDR(ctypes.Structure):
        _fields_ = [
            ("lpData", ctypes.c_void_p),
            ("dwBufferLength", ctypes.c_uint),
            ("dwBytesRecorded", ctypes.c_uint),
            ("dwUser", ctypes.c_void_p),
            ("dwFlags", ctypes.c_uint),
            ("dwLoops", ctypes.c_uint),
            ("lpNext", ctypes.c_void_p),
            ("reserved", ctypes.c_void_p),
        ]

    winmm.waveInGetNumDevs.restype = ctypes.c_uint
    if winmm.waveInGetNumDevs() < 1:
        return b"", 16000
    winmm.waveInOpen.argtypes = [
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_uint,
        ctypes.POINTER(WAVEFORMATEX),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_uint,
    ]
    winmm.waveInOpen.restype = ctypes.c_uint
    winmm.waveInPrepareHeader.argtypes = [ctypes.c_void_p, ctypes.POINTER(WAVEHDR), ctypes.c_uint]
    winmm.waveInPrepareHeader.restype = ctypes.c_uint
    winmm.waveInAddBuffer.argtypes = [ctypes.c_void_p, ctypes.POINTER(WAVEHDR), ctypes.c_uint]
    winmm.waveInAddBuffer.restype = ctypes.c_uint
    winmm.waveInStart.argtypes = [ctypes.c_void_p]
    winmm.waveInStart.restype = ctypes.c_uint
    winmm.waveInStop.argtypes = [ctypes.c_void_p]
    winmm.waveInStop.restype = ctypes.c_uint
    winmm.waveInReset.argtypes = [ctypes.c_void_p]
    winmm.waveInReset.restype = ctypes.c_uint
    winmm.waveInUnprepareHeader.argtypes = [ctypes.c_void_p, ctypes.POINTER(WAVEHDR), ctypes.c_uint]
    winmm.waveInUnprepareHeader.restype = ctypes.c_uint
    winmm.waveInClose.argtypes = [ctypes.c_void_p]
    winmm.waveInClose.restype = ctypes.c_uint

    rate = 16000
    fmt = WAVEFORMATEX()
    fmt.wFormatTag = 1
    fmt.nChannels = 1
    fmt.nSamplesPerSec = rate
    fmt.wBitsPerSample = 16
    fmt.nBlockAlign = 2
    fmt.nAvgBytesPerSec = rate * 2
    fmt.cbSize = 0
    handle = ctypes.c_void_p()
    opened = winmm.waveInOpen(ctypes.byref(handle), WAVE_MAPPER, ctypes.byref(fmt), None, None, CALLBACK_NULL)
    if opened:
        rate = 44100
        fmt.nSamplesPerSec = rate
        fmt.nAvgBytesPerSec = rate * 2
        opened = winmm.waveInOpen(ctypes.byref(handle), WAVE_MAPPER, ctypes.byref(fmt), None, None, CALLBACK_NULL)
    if opened:
        return b"", 16000
    block = int(rate * 2 * max(1, seconds))
    buf = ctypes.create_string_buffer(block)
    hdr = WAVEHDR()
    hdr.lpData = ctypes.cast(buf, ctypes.c_void_p)
    hdr.dwBufferLength = block
    try:
        if winmm.waveInPrepareHeader(handle, ctypes.byref(hdr), ctypes.sizeof(hdr)):
            return b"", rate
        if winmm.waveInAddBuffer(handle, ctypes.byref(hdr), ctypes.sizeof(hdr)):
            return b"", rate
        if winmm.waveInStart(handle):
            return b"", rate
        started = time.time()
        deadline = started + seconds
        while time.time() < deadline and not _LISTEN_STOP.is_set():
            time.sleep(0.1)
        winmm.waveInStop(handle)
        winmm.waveInReset(handle)
        count = int(hdr.dwBytesRecorded or 0)
        if count < 2:
            count = min(block, int((time.time() - started) * rate * 2))
            count -= count % 2
        return bytes(buf.raw[: max(0, count)]), rate
    finally:
        try:
            winmm.waveInUnprepareHeader(handle, ctypes.byref(hdr), ctypes.sizeof(hdr))
        except Exception:
            pass
        winmm.waveInClose(handle)


def _mci(command):
    buf = ctypes.create_unicode_buffer(300)
    err = ctypes.windll.winmm.mciSendStringW(command, buf, 300, 0)
    return int(err), buf.value


def _mci_record(seconds):
    _mci("close heathear")
    err, _ = _mci("open new type waveaudio alias heathear")
    if err:
        return ""
    _mci(
        "set heathear format tag pcm bitspersample 16 samplespersec 16000 "
        "channels 1 alignment 2 bytespersec 32000"
    )
    err, _ = _mci("record heathear")
    if err:
        _mci("close heathear")
        return ""
    deadline = time.time() + seconds
    while time.time() < deadline and not _LISTEN_STOP.is_set():
        time.sleep(0.1)
    _mci("stop heathear")
    folder = tempfile.mkdtemp(prefix="HeathCast-hear-")
    path = os.path.join(folder, "heard.wav")
    err, _ = _mci('save heathear "%s"' % path)
    _mci("close heathear")
    if err or not os.path.isfile(path) or os.path.getsize(path) <= 44:
        return ""
    return path


def _arm_hotkey(window):
    if os.name != "nt" or window is None:
        return
    global _HOTKEY
    if _HOTKEY is not None:
        return

    user32 = ctypes.windll.user32
    WH_KEYBOARD_LL = 13
    WM_KEYDOWN = 0x0100
    WM_SYSKEYDOWN = 0x0104
    VK_F8 = 0x77
    VK_F9 = 0x78
    LLKHF_UP = 0x80

    class KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [
            ("vkCode", ctypes.c_uint),
            ("scanCode", ctypes.c_uint),
            ("flags", ctypes.c_uint),
            ("time", ctypes.c_uint),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    LRESULT = ctypes.c_ssize_t
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t)
    user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, ctypes.c_void_p, ctypes.c_uint]
    user32.SetWindowsHookExW.restype = ctypes.c_void_p
    user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t]
    user32.CallNextHookEx.restype = LRESULT
    user32.GetMessageW.argtypes = [
        ctypes.POINTER(ctypes.wintypes.MSG),
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_uint,
    ]
    user32.GetMessageW.restype = ctypes.c_int
    user32.PeekMessageW.argtypes = [
        ctypes.POINTER(ctypes.wintypes.MSG),
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_uint,
        ctypes.c_uint,
    ]
    user32.PeekMessageW.restype = ctypes.c_int
    pending = {"key": ""}
    pressed = {"at": 0.0}

    def handler(code, w_param, l_param):
        if code == 0 and w_param in (WM_KEYDOWN, WM_SYSKEYDOWN):
            info = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            if info.vkCode in (VK_F8, VK_F9) and not (info.flags & LLKHF_UP):
                now = time.time()
                if now - pressed["at"] > 0.35:
                    pressed["at"] = now
                    pending["key"] = "f8" if info.vkCode == VK_F8 else "f9"
        return user32.CallNextHookEx(None, code, w_param, l_param)

    callback = HOOKPROC(handler)
    _HOTKEY = callback

    def loop():
        hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, callback, None, 0)
        if not hook:
            return
        message = ctypes.wintypes.MSG()
        while True:
            while user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 1):
                user32.TranslateMessage(ctypes.byref(message))
                user32.DispatchMessageW(ctypes.byref(message))
            key = pending["key"]
            if key:
                pending["key"] = ""
                script = "stopFromKey()" if key == "f8" else "toggleStandby()"
                try:
                    window.evaluate_js(script)
                except Exception:
                    pass
            time.sleep(0.05)

    threading.Thread(target=loop, daemon=True).start()


def wav_pcm(path):
    with wave.open(path, "rb") as handle:
        rate = handle.getframerate()
        width = handle.getsampwidth()
        channels = handle.getnchannels()
        frames = handle.readframes(handle.getnframes())
    if width == 1:
        frames = struct.pack("<" + ("h" * len(frames)), *[((item - 128) << 8) for item in frames])
        width = 2
    if width != 2:
        return b"", rate
    if channels == 2:
        count = len(frames) // 4
        mono = bytearray()
        for index in range(count):
            left, right = struct.unpack_from("<hh", frames, index * 4)
            mono.extend(struct.pack("<h", int((left + right) / 2)))
        frames = bytes(mono)
    return frames, rate


def heard_sound(pcm):
    count = len(pcm) // 2
    if count < 1600:
        return False
    total = 0
    peak = 0
    step = 4
    used = 0
    for index in range(0, count, step):
        sample = abs(struct.unpack_from("<h", pcm, index * 2)[0])
        total += sample
        if sample > peak:
            peak = sample
        used += 1
    return used and (peak > 180 or (total / used) > 18)


_WHISPER = {"model": None, "failed": False}

_WHISPER_LOCALE = {
    "fa": "fa-IR", "en": "en-US", "ru": "ru-RU", "zh": "zh-CN", "ar": "ar-SA",
    "hy": "hy-AM", "tr": "tr-TR", "fr": "fr-FR", "de": "de-DE", "es": "es-ES",
    "it": "it-IT", "pt": "pt-BR", "ja": "ja-JP", "ko": "ko-KR", "uk": "uk-UA",
    "pl": "pl-PL", "nl": "nl-NL", "hi": "hi-IN", "he": "he-IL", "el": "el-GR",
    "sv": "sv-SE", "cs": "cs-CZ", "ro": "ro-RO", "hu": "hu-HU", "th": "th-TH",
    "vi": "vi-VN", "id": "id-ID", "ur": "ur-PK",
}


def _script_locale(text):
    import re

    if re.search(r"[\u0600-\u06FF]", text or ""):
        return "fa-IR"
    if re.search(r"[\u0400-\u04FF]", text or ""):
        return "ru-RU"
    if re.search(r"[\u0530-\u058F]", text or ""):
        return "hy-AM"
    if re.search(r"[\u0590-\u05FF]", text or ""):
        return "he-IL"
    if re.search(r"[\u3040-\u30FF]", text or ""):
        return "ja-JP"
    if re.search(r"[\uAC00-\uD7AF]", text or ""):
        return "ko-KR"
    if re.search(r"[\u4E00-\u9FFF]", text or ""):
        return "zh-CN"
    if re.search(r"[\u0E00-\u0E7F]", text or ""):
        return "th-TH"
    if re.search(r"[\u0370-\u03FF]", text or ""):
        return "el-GR"
    return ""


def _whisper_model():
    if _WHISPER["failed"]:
        return None
    if _WHISPER["model"] is not None:
        return _WHISPER["model"]
    try:
        from faster_whisper import WhisperModel

        _WHISPER["model"] = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception:
        _WHISPER["failed"] = True
        return None
    return _WHISPER["model"]


def whisper_speech(pcm, rate):
    model = _whisper_model()
    if model is None:
        return "", "", 0.0
    pcm, rate = pcm_to_16k(pcm, rate)
    try:
        import numpy

        audio = numpy.frombuffer(pcm, dtype=numpy.int16).astype(numpy.float32) / 32768.0
        segments, info = model.transcribe(
            audio,
            beam_size=5,
            condition_on_previous_text=False,
        )
        text = " ".join((segment.text or "").strip() for segment in segments).strip()
        code = (getattr(info, "language", "") or "").split("-")[0].lower()
        chance = float(getattr(info, "language_probability", 0) or 0)
    except Exception:
        return "", "", 0.0
    locale = _WHISPER_LOCALE.get(code, "")
    script = _script_locale(text)
    if script and script.startswith(("fa", "ar")) and code in ("fa", "ar"):
        locale = _WHISPER_LOCALE[code]
    elif script and (not locale or not _script_ok(locale, text)):
        locale = script
    return text, locale, chance


def transcribe(pcm, rate, locale):
    pcm, rate = pcm_to_16k(pcm, rate)
    if not pcm or not heard_sound(pcm):
        return {"text": "", "error": "no-speech"}
    heard_text, heard_locale, chance = whisper_speech(pcm, rate)
    if heard_text and heard_locale and chance >= 0.4:
        return {"text": heard_text, "locale": heard_locale, "error": ""}
    try:
        text, heard_locale = google_speech(pcm, rate, locale or heard_locale or "en-US")
    except Exception:
        if heard_text and heard_locale:
            return {"text": heard_text, "locale": heard_locale, "error": ""}
        return {"text": "", "error": "network"}
    if not text:
        if heard_text and heard_locale:
            return {"text": heard_text, "locale": heard_locale, "error": ""}
        return {"text": "", "error": "no-speech"}
    script = _script_locale(text)
    if script:
        heard_locale = script
    return {"text": text, "locale": heard_locale, "error": ""}


def hear_pcm(body):
    raw = body.get("pcm") or ""
    try:
        pcm = base64.b64decode(raw)
    except Exception:
        return {"text": "", "error": "no-speech"}
    return transcribe(pcm, body.get("rate") or 16000, body.get("locale") or "en-US")


def listen_once(locale):
    _LISTEN_STOP.clear()
    pcm, rate, error = _record_windows(10)
    if error == "no-engine":
        return {"text": "", "error": "no-engine"}
    if error == "mic" or not pcm:
        return {"text": "", "error": error or "mic"}
    return transcribe(pcm, rate, locale)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/voices":
            payload = json.dumps({"languages": voice_rows()}).encode("utf-8")
            self._send(200, payload, "application/json; charset=utf-8")
            return
        if path == "/logo.png":
            data, mime = logo_bytes()
            self._send(200, data, mime)
            return
        if path not in {"/", "/index.html"}:
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        self._send(200, page_text().encode("utf-8"), "text/html; charset=utf-8")

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send(400, b'{"error":"bad request"}', "application/json; charset=utf-8")
            return
        if path == "/api/listen-stop":
            payload = json.dumps(listen_stop()).encode("utf-8")
            self._send(200, payload, "application/json; charset=utf-8")
            return
        if path == "/api/listen":
            if body.get("pcm"):
                result = hear_pcm(body)
            else:
                result = listen_once(body.get("locale") or "en-US")
            payload = json.dumps(result).encode("utf-8")
            self._send(200, payload, "application/json; charset=utf-8")
            return
        if path == "/api/speak":
            self._speak(body)
            return
        if path != "/api/ask":
            self._send(404, b"{}", "application/json; charset=utf-8")
            return
        try:
            result = ask(body.get("text") or "", body.get("locale") or "en-US")
        except Exception as error:
            payload = json.dumps({"error": str(error)}).encode("utf-8")
            self._send(502, payload, "application/json; charset=utf-8")
            return
        self._send(200, json.dumps(result).encode("utf-8"), "application/json; charset=utf-8")

    def _speak(self, body):
        try:
            text = (body.get("text") or "").strip()
            if not text:
                raise ValueError("empty")
            locale = body.get("locale") or "en-US"
            voice = choose_voice(body.get("voice") or "", locale)
            audio = synthesize(text, voice)
            if not audio:
                raise ValueError("empty")
        except Exception as error:
            payload = json.dumps({"error": str(error)}).encode("utf-8")
            self._send(502, payload, "application/json; charset=utf-8")
            return
        self._send(200, audio, "audio/mpeg")

    def _send(self, status, data, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


LOGO_PNG = ""

CREDIT_LINE = (
    "Daksh Sharma, a psychiatric resident and a student at the "
    "National Institutes of Health, helped supply and collect the data."
)


def _with_credit(text):
    heading = "<h1>What the studies changed</h1>"
    block = heading + "\n      <p>" + CREDIT_LINE + "</p>"
    start = text.find(heading)
    if start < 0:
        return text
    heavy = text.find("<h2>Heavy pictures online</h2>", start)
    if heavy < 0:
        return text[:start] + block + text[start + len(heading):]
    article = text.rfind("<article", start, heavy)
    end = article if article >= 0 else heavy
    return text[:start] + block + "\n      " + text[end:]


def page_text():
    packed = zlib.decompress(base64.b64decode(PAGE_PACKED)).decode("utf-8")
    text = _with_credit(packed)
    path = ROOT / "page.html"
    try:
        if path.is_file():
            disk = path.read_text(encoding="utf-8")
            if "HeathCast" in disk and "<html" in disk.lower():
                cleaned = _with_credit(disk)
                if cleaned != disk:
                    path.write_text(cleaned, encoding="utf-8")
                text = cleaned
    except Exception:
        pass
    return text


def _start_server():
    ThreadingHTTPServer.allow_reuse_address = True
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        return None
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _ready(url):
    for _ in range(40):
        try:
            response = requests.get(url, timeout=1)
            if (
                response.status_code == 200
                and "HeathCast" in response.text
                and "Daksh Sharma" in response.text
            ):
                return True
        except Exception:
            time.sleep(0.05)
    return False


def _browser(url):
    if getattr(_browser, "done", False):
        return
    _browser.done = True
    try:
        webbrowser.open(url)
    except Exception:
        _note("HeathCast could not open a window or a browser.")


def _open_window(url):
    try:
        import webview
    except Exception:
        return False
    shown = threading.Event()

    def mark():
        shown.set()

    def watchdog():
        if not shown.wait(8):
            _browser(url)

    threading.Thread(target=watchdog, daemon=True).start()
    try:
        window = webview.create_window(
            "HeathCast",
            url,
            width=1100,
            height=760,
            background_color="#071422",
            text_select=True,
        )
        window.events.shown += mark
        _arm_hotkey(window)
        try:
            webview.settings["OPEN_DEVTOOLS_IN_DEBUG"] = False
        except Exception:
            pass
        webview.start(debug=True)
    except Exception:
        return shown.is_set()
    return shown.is_set()


def main():
    url = "http://127.0.0.1:%s/" % PORT
    server = _start_server()
    if server is None or not _ready(url):
        _note("HeathCast could not start. Close the old HeathCast and try again.")
        return
    if _open_window(url):
        return
    _browser(url)
    if server is not None:
        threading.Event().wait()


if __name__ == "__main__":
    main()