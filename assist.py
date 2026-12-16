"""Answer a question or explain a page, then translate that answer.

The website itself is not changed.
"""

import ast
import re
from datetime import datetime
from urllib.parse import quote, urlencode

import requests

from scan import inspect_url


HEADERS = {"User-Agent": "HealthCast/1.0 (school accessibility project)"}

LANGUAGE_NAMES = {
    "af": "Afrikaans",
    "am": "Amharic",
    "ar": "Arabic",
    "az": "Azerbaijani",
    "bg": "Bulgarian",
    "bn": "Bengali",
    "bs": "Bosnian",
    "ca": "Catalan",
    "cs": "Czech",
    "cy": "Welsh",
    "da": "Danish",
    "de": "German",
    "el": "Greek",
    "en": "English",
    "es": "Spanish",
    "et": "Estonian",
    "fa": "Persian",
    "fi": "Finnish",
    "fil": "Filipino",
    "fr": "French",
    "ga": "Irish",
    "gl": "Galician",
    "gu": "Gujarati",
    "he": "Hebrew",
    "hi": "Hindi",
    "hr": "Croatian",
    "hu": "Hungarian",
    "hy": "Armenian",
    "id": "Indonesian",
    "is": "Icelandic",
    "it": "Italian",
    "iu": "Inuktitut",
    "ja": "Japanese",
    "jv": "Javanese",
    "ka": "Georgian",
    "kk": "Kazakh",
    "km": "Khmer",
    "kn": "Kannada",
    "ko": "Korean",
    "lo": "Lao",
    "lt": "Lithuanian",
    "lv": "Latvian",
    "mk": "Macedonian",
    "ml": "Malayalam",
    "mn": "Mongolian",
    "mr": "Marathi",
    "ms": "Malay",
    "mt": "Maltese",
    "my": "Burmese",
    "nb": "Norwegian",
    "ne": "Nepali",
    "nl": "Dutch",
    "pl": "Polish",
    "ps": "Pashto",
    "pt": "Portuguese",
    "ro": "Romanian",
    "ru": "Russian",
    "si": "Sinhala",
    "sk": "Slovak",
    "sl": "Slovenian",
    "so": "Somali",
    "sq": "Albanian",
    "sr": "Serbian",
    "su": "Sundanese",
    "sv": "Swedish",
    "sw": "Swahili",
    "ta": "Tamil",
    "te": "Telugu",
    "th": "Thai",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "ur": "Urdu",
    "uz": "Uzbek",
    "vi": "Vietnamese",
    "zh": "Chinese",
    "zu": "Zulu",
}

COUNTRY_NAMES = {
    "AE": "United Arab Emirates",
    "AF": "Afghanistan",
    "AL": "Albania",
    "AM": "Armenia",
    "AR": "Argentina",
    "AT": "Austria",
    "AU": "Australia",
    "AZ": "Azerbaijan",
    "BA": "Bosnia and Herzegovina",
    "BD": "Bangladesh",
    "BE": "Belgium",
    "BG": "Bulgaria",
    "BH": "Bahrain",
    "BO": "Bolivia",
    "BR": "Brazil",
    "CA": "Canada",
    "CH": "Switzerland",
    "CL": "Chile",
    "CN": "China",
    "CO": "Colombia",
    "CR": "Costa Rica",
    "CU": "Cuba",
    "CZ": "Czechia",
    "DE": "Germany",
    "DK": "Denmark",
    "DO": "Dominican Republic",
    "DZ": "Algeria",
    "EC": "Ecuador",
    "EE": "Estonia",
    "EG": "Egypt",
    "ES": "Spain",
    "ET": "Ethiopia",
    "FI": "Finland",
    "FR": "France",
    "GB": "United Kingdom",
    "GE": "Georgia",
    "GQ": "Equatorial Guinea",
    "GR": "Greece",
    "GT": "Guatemala",
    "HK": "Hong Kong",
    "HN": "Honduras",
    "HR": "Croatia",
    "HU": "Hungary",
    "ID": "Indonesia",
    "IE": "Ireland",
    "IL": "Israel",
    "IN": "India",
    "IQ": "Iraq",
    "IR": "Iran",
    "IS": "Iceland",
    "IT": "Italy",
    "JO": "Jordan",
    "JP": "Japan",
    "KE": "Kenya",
    "KH": "Cambodia",
    "KR": "South Korea",
    "KW": "Kuwait",
    "KZ": "Kazakhstan",
    "LA": "Laos",
    "LB": "Lebanon",
    "LK": "Sri Lanka",
    "LT": "Lithuania",
    "LV": "Latvia",
    "LY": "Libya",
    "MA": "Morocco",
    "MK": "North Macedonia",
    "MM": "Myanmar",
    "MN": "Mongolia",
    "MT": "Malta",
    "MX": "Mexico",
    "MY": "Malaysia",
    "NG": "Nigeria",
    "NI": "Nicaragua",
    "NL": "Netherlands",
    "NO": "Norway",
    "NP": "Nepal",
    "NZ": "New Zealand",
    "OM": "Oman",
    "PA": "Panama",
    "PE": "Peru",
    "PH": "Philippines",
    "PK": "Pakistan",
    "PL": "Poland",
    "PR": "Puerto Rico",
    "PT": "Portugal",
    "PY": "Paraguay",
    "QA": "Qatar",
    "RO": "Romania",
    "RS": "Serbia",
    "RU": "Russia",
    "SA": "Saudi Arabia",
    "SE": "Sweden",
    "SG": "Singapore",
    "SI": "Slovenia",
    "SK": "Slovakia",
    "SO": "Somalia",
    "SV": "El Salvador",
    "SY": "Syria",
    "TH": "Thailand",
    "TN": "Tunisia",
    "TR": "Turkey",
    "TW": "Taiwan",
    "TZ": "Tanzania",
    "UA": "Ukraine",
    "US": "United States",
    "UY": "Uruguay",
    "UZ": "Uzbekistan",
    "VE": "Venezuela",
    "VN": "Vietnam",
    "YE": "Yemen",
    "ZA": "South Africa",
}

SPECIAL_LABELS = {
    "zh-CN-liaoning": "Chinese — China, Liaoning",
    "zh-CN-shaanxi": "Chinese — China, Shaanxi",
    "iu-Cans-CA": "Inuktitut — Canada, Syllabics",
    "iu-Latn-CA": "Inuktitut — Canada, Latin",
}

QUESTION_PREFIXES = (
    "please tell me about ",
    "please explain ",
    "can you explain ",
    "could you explain ",
    "tell me about ",
    "tell me who ",
    "who is ",
    "who was ",
    "who's ",
    "what is ",
    "what are ",
    "what was ",
    "explain ",
    "define ",
    "meaning of ",
    "describe ",
    "where is ",
    "where was ",
    "where are ",
    "where's ",
    "when was ",
    "when is ",
    "how old is ",
)

QUESTION_CUTS = (
    " who is",
    " who was",
    " who's",
    " what is",
    " what are",
    " what was",
    " where is",
    " where was",
    " where are",
    " where's",
    " when was",
    " when is",
    " how old",
    " was born",
    " were born",
    " born",
    " کیست",
    " چیست",
    " کجاست",
    " کجا",
    " متولد",
    " کی بود",
    " کیه",
    " چیه",
    " кто такая",
    " кто такой",
    " что такое",
    " кто это",
    " это кто",
    " где ",
    " родилась",
    " родился",
    " родились",
    " когда ",
    " ով է",
    " ով էր",
    " ինչ է",
    " որտեղ",
    " ծնվել",
    " երբ ",
    " من هو",
    " من هي",
    " ما هو",
    " ما هي",
    " أين",
    " ولد",
    " quién es",
    " quien es",
    " dónde",
    " donde ",
    " nació",
    " nacio",
    " qui est",
    " où ",
    " quand ",
    " wer ist",
    " was ist",
    " wo ist",
    " wo ",
    " geboren",
    " kimdir",
    " nerede",
    " doğdu",
    "是谁",
    "是什麼",
    "是什么",
    "在哪里",
    "在哪裡",
    "在哪儿",
    "出生",
    "は誰",
    "どこ",
    "生まれ",
    "는 누구",
    "은 누구",
    "어디",
    "태어",
    " ποιος",
    " ποια",
    " πού",
    " γεννήθηκε",
)

QUESTION_TAILS = (
    " and",
    " or",
    " was",
    " is",
    " were",
    " are",
    " و",
    " یا",
    " и",
    " был",
    " была",
    " это",
    " և",
    " եւ",
    " y",
    " et",
    " und",
    " ve",
)


def language_label(locale):
    if locale in SPECIAL_LABELS:
        return SPECIAL_LABELS[locale]
    bits = (locale or "").split("-")
    language = LANGUAGE_NAMES.get(bits[0], "")
    country = COUNTRY_NAMES.get(bits[-1], "") if len(bits) > 1 else ""
    if language and country:
        return language + " — " + country
    if language:
        return language
    return locale or "English — United States"


def google_code(locale):
    special = {
        "zh-CN": "zh-CN",
        "zh-CN-liaoning": "zh-CN",
        "zh-CN-shaanxi": "zh-CN",
        "zh-HK": "zh-TW",
        "zh-TW": "zh-TW",
        "pt-PT": "pt-PT",
        "pt-BR": "pt",
        "fil-PH": "tl",
        "he-IL": "he",
        "nb-NO": "no",
    }
    if locale in special:
        return special[locale]
    return (locale or "en").split("-")[0]


def is_url(text):
    raw = (text or "").strip()
    low = raw.lower()
    if low.startswith("http://") or low.startswith("https://"):
        return True
    if " " in raw:
        return False
    host = raw.split("/")[0].split("?")[0].split("#")[0]
    if host.count(".") == 0:
        return False
    name, _, suffix = host.rpartition(".")
    return bool(name) and suffix.isalpha() and len(suffix) >= 2 and any(character.isalpha() for character in name)


def normalize_url(text):
    raw = text.strip()
    if raw.lower().startswith("http://") or raw.lower().startswith("https://"):
        return raw
    return "https://" + raw


def is_date_question(text):
    low = " ".join((text or "").lower().replace("?", " ").replace("؟", " ").split())
    exact = {
        "date",
        "time",
        "today",
        "today date",
        "the date",
        "the time",
        "امروز",
        "تاریخ",
        "تاریخ امروز",
        "ساعت",
        "ساعت چند",
        "ساعت چنده",
        "дата",
        "время",
        "который час",
    }
    if low in exact:
        return True
    phrases = (
        "what day is it",
        "what day is today",
        "what's the date",
        "what is the date",
        "what is today's date",
        "what's today's date",
        "what time is it",
        "what's the time",
        "what is the time",
        "current date",
        "current time",
        "today's date",
        "تاریخ امروز",
        "امروز چندمه",
        "امروز چندم",
        "ساعت چنده",
        "ساعت چند است",
        "какой сегодня день",
        "какое сегодня число",
        "который час",
    )
    return any(phrase in low for phrase in phrases) and len(low.split()) <= 8


def clean_query(text):
    raw = (text or "").strip().strip("?؟.،!！。¿¡«»").strip()
    prefixes = QUESTION_PREFIXES + (
        "لطفاً ",
        "لطفا ",
        "بگو ",
        "توضیح بده ",
        "دربارهٔ ",
        "درباره ",
        "در مورد ",
        "راجع به ",
        "کجا ",
        "کجاست ",
        "кто такая ",
        "кто такой ",
        "что такое ",
        "где находится ",
        "где родилась ",
        "где родился ",
        "где ",
        "когда ",
        "ով է ",
        "որտեղ է ",
        "որտեղ ",
        "أين ولدت ",
        "أين ولد ",
        "أين ",
        "من هو ",
        "من هي ",
        "dónde nació ",
        "donde nacio ",
        "dónde está ",
        "donde esta ",
        "où est ",
        "wo ist ",
        "nerede ",
    )
    prefixes = tuple(sorted(set(prefixes), key=len, reverse=True))
    suffixes = tuple(
        sorted(
            (
                " کیست",
                " کیه",
                " چیست",
                " چیه",
                " کی بود",
                " چه کسی است",
                " это кто",
                " кто это",
            ),
            key=len,
            reverse=True,
        )
    )
    changed = True
    while changed and raw:
        changed = False
        low = raw.lower()
        for prefix in prefixes:
            if low.startswith(prefix):
                raw = raw[len(prefix) :].strip()
                changed = True
                break
        if changed:
            continue
        low = raw.lower()
        for suffix in suffixes:
            if low.endswith(suffix) and len(low) > len(suffix):
                raw = raw[: len(raw) - len(suffix)].strip()
                changed = True
                break
        if changed:
            continue
        low = raw.lower()
        cut = None
        for marker in QUESTION_CUTS:
            index = low.find(marker.lower())
            if index > 0 and (cut is None or index < cut):
                cut = index
        if cut is not None:
            raw = raw[:cut].strip()
            changed = True
            continue
        low = raw.lower()
        for tail in QUESTION_TAILS:
            if low.endswith(tail) and len(low) > len(tail) + 1:
                raw = raw[: len(raw) - len(tail)].strip()
                changed = True
                break
    return raw


def simple_math(text):
    compact = (text or "").replace(" ", "")
    if not re.fullmatch(r"\d+(\.\d+)?([+\-*/]\d+(\.\d+)?){1,8}", compact):
        return ""
    tree = ast.parse(compact, mode="eval")
    allowed = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Constant,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.USub,
        ast.UAdd,
    )
    if not all(isinstance(node, allowed) for node in ast.walk(tree)):
        return ""
    try:
        value = eval(compile(tree, "<math>", "eval"), {"__builtins__": {}}, {})
    except Exception:
        return ""
    if isinstance(value, float):
        value = round(value, 4)
    return "The answer is " + str(value) + "."


def clip(text, limit):
    raw = (text or "").strip()
    if len(raw) <= limit:
        return raw
    cut = raw[:limit]
    stop = max(cut.rfind(". "), cut.rfind("\n"))
    if stop > limit // 2:
        return cut[: stop + 1].strip()
    return cut.rsplit(" ", 1)[0].strip()


def fetch_json(url, timeout=12):
    response = requests.get(url, timeout=timeout, headers=HEADERS)
    response.raise_for_status()
    return response.json()


def mostly_latin(text):
    letters = [character for character in text if character.isalpha()]
    if not letters:
        return True
    latin = sum(1 for character in letters if character.isascii())
    return latin / len(letters) > 0.75


_TRANSLATIONS = {}


def text_chunks(text, limit):
    rest = text
    while rest:
        chunk = rest[:limit]
        rest = rest[limit:]
        if rest:
            split_at = chunk.rfind(" ")
            if split_at > limit // 2:
                rest = chunk[split_at + 1 :] + rest
                chunk = chunk[:split_at]
        yield chunk


def source_code(text):
    if re.search(r"[\u0600-\u06FF]", text) and not mostly_latin(text):
        return "fa"
    if re.search(r"[\u0400-\u04FF]", text) and not mostly_latin(text):
        return "ru"
    return "en"


def google_translate(chunk, target):
    address = "https://translate.googleapis.com/translate_a/single?" + urlencode(
        {"client": "gtx", "sl": "auto", "tl": target, "dt": "t", "q": chunk}
    )
    data = fetch_json(address, timeout=12)
    return "".join(part[0] for part in data[0] if part and part[0])


def memory_translate(chunk, source, target):
    if source == target:
        return chunk
    response = requests.get(
        "https://api.mymemory.translated.net/get",
        params={"q": chunk, "langpair": source + "|" + target},
        timeout=12,
        headers=HEADERS,
    )
    response.raise_for_status()
    data = response.json()
    translated = ((data.get("responseData") or {}).get("translatedText") or "").strip()
    status = data.get("responseStatus")
    if status not in (200, "200") or not translated or "MYMEMORY WARNING" in translated:
        raise ValueError("translation failed")
    return translated


def translate_chunk(chunk, target):
    try:
        return google_translate(chunk, target)
    except Exception:
        return memory_translate(chunk, source_code(chunk), target)


def translate(text, locale):
    code = google_code(locale)
    raw = (text or "").strip()
    if not raw:
        return ""
    if code.startswith("en") and mostly_latin(raw):
        return raw
    if code == "fa" and re.search(r"[\u0600-\u06FF]", raw) and not mostly_latin(raw):
        return raw
    if code == "ru" and re.search(r"[\u0400-\u04FF]", raw) and not mostly_latin(raw):
        return raw
    key = (code, raw)
    cached = _TRANSLATIONS.get(key)
    if cached:
        return cached
    pieces = [translate_chunk(chunk, code) for chunk in text_chunks(raw, 420)]
    result = "".join(pieces).strip()
    if result:
        _TRANSLATIONS[key] = result
    return result


def safe_translate(text, locale):
    try:
        return translate(text, locale)
    except Exception:
        if google_code(locale).startswith("en"):
            return text
        return text + "\n\nThe translation did not start, so this answer stays in its original language."


def date_answer():
    now = datetime.now()
    return "Today is " + now.strftime("%A, %d %B %Y") + ". The time on this computer is " + now.strftime("%H:%M") + "."


def guide(found):
    help_text = found.get("help", {})
    sections = [
        {
            "title": "A calm start",
            "lines": [
                "I will walk you through this page in plain words.",
                "I do not change the website. I only help you understand it.",
                "If you cannot see, listen. I will read the picture words.",
                "If you only hear the page, I will name the silent buttons.",
                "If the text is heavy, I will give you a shorter read.",
            ],
        }
    ]
    page_map = help_text.get("map") or []
    described = help_text.get("described") or []
    silent = help_text.get("pictures") or []
    controls = help_text.get("controls") or []
    easier = help_text.get("easier") or []
    if page_map:
        sections.append({"title": "The shape of the page", "lines": ["These titles are the map. Start at the top."] + page_map})
    if described:
        sections.append({"title": "Pictures that speak", "lines": ["The page already wrote these words for the pictures."] + described})
    if silent:
        sections.append(
            {
                "title": "Pictures that stay silent",
                "lines": ["I cannot see the photo itself. I can tell you its name and the nearest title."] + silent,
            }
        )
    if controls:
        sections.append({"title": "Buttons and boxes", "lines": ["A listener will not hear what these do."] + controls})
    if easier:
        sections.append({"title": "An easier read", "lines": ["This is the long text, cut down to the first idea."] + easier})
    care = found.get("care") or {}
    if care.get("lines"):
        sections.insert(1, {"title": "Before you go further", "lines": care["lines"]})
    return sections


def explain_page(url):
    found = inspect_url(url)
    lines = []
    for section in guide(found):
        lines.append(section["title"])
        lines.extend(section["lines"])
        lines.append("")
    return clip("\n".join(lines).strip(), 1800)


def wiki_lookup(term, lang):
    if not re.fullmatch(r"[a-z]{2,3}", lang or ""):
        return ""
    search = "https://%s.wikipedia.org/w/api.php?" % lang + urlencode(
        {"action": "opensearch", "search": term, "limit": "1", "namespace": "0", "format": "json"}
    )
    try:
        data = fetch_json(search, timeout=8)
    except Exception:
        return ""
    if not data or len(data) < 2 or not data[1]:
        return ""
    title = data[1][0]
    summary = "https://%s.wikipedia.org/api/rest_v1/page/summary/%s" % (
        lang,
        quote(title.replace(" ", "_"), safe="()_"),
    )
    try:
        info = fetch_json(summary, timeout=8)
    except Exception:
        return ""
    if info.get("type") == "disambiguation":
        return ""
    extract = (info.get("extract") or "").strip()
    if not extract:
        return ""
    return ((info.get("title") or title) + ". " + extract).strip()


def duck_lookup(term):
    address = "https://api.duckduckgo.com/?" + urlencode(
        {"q": term, "format": "json", "no_html": "1", "skip_disambig": "1"}
    )
    try:
        data = fetch_json(address, timeout=8)
    except Exception:
        return ""
    abstract = (data.get("AbstractText") or "").strip()
    heading = (data.get("Heading") or term).strip()
    if abstract:
        return heading + ". " + abstract
    for topic in data.get("RelatedTopics") or []:
        if isinstance(topic, dict) and (topic.get("Text") or "").strip():
            return topic["Text"].strip()
        if isinstance(topic, dict):
            for nested in topic.get("Topics") or []:
                if (nested.get("Text") or "").strip():
                    return nested["Text"].strip()
    return ""


def dictionary_lookup(word):
    if " " in (word or "").strip() or not word.strip():
        return ""
    address = "https://api.dictionaryapi.dev/api/v2/entries/en/" + quote(word.strip())
    try:
        data = fetch_json(address, timeout=8)
    except Exception:
        return ""
    if not data or not isinstance(data, list):
        return ""
    parts = []
    for meaning in (data[0].get("meanings") or [])[:2]:
        for item in (meaning.get("definitions") or [])[:1]:
            definition = (item.get("definition") or "").strip()
            if definition:
                kind = meaning.get("partOfSpeech") or "word"
                parts.append(kind + ": " + definition)
    if not parts:
        return ""
    return word.strip() + ". " + " ".join(parts)


def script_langs(text, locale):
    langs = []
    raw = text or ""
    if re.search(r"[\u0600-\u06FF]", raw):
        if re.search(r"[پچژگ]", raw):
            langs.append("fa")
        else:
            langs.extend(["fa", "ar"])
    if re.search(r"[\u0400-\u04FF]", raw):
        langs.append("ru")
    if re.search(r"[\u0530-\u058F]", raw):
        langs.append("hy")
    if re.search(r"[\u0370-\u03FF]", raw):
        langs.append("el")
    if re.search(r"[\u4E00-\u9FFF]", raw):
        langs.append("zh")
    if re.search(r"[\u3040-\u30FF]", raw):
        langs.append("ja")
    if re.search(r"[\uAC00-\uD7AF]", raw):
        langs.append("ko")
    selected = google_code(locale).split("-")[0]
    if re.fullmatch(r"[a-z]{2,3}", selected) and selected not in langs:
        langs.append(selected)
    if "en" not in langs:
        langs.append("en")
    return langs


def answer_question(text, locale):
    if is_date_question(text):
        return date_answer()
    low = " ".join((text or "").lower().split())
    greetings = {"hi", "hello", "hey", "سلام", "درود", "привет", "здравствуйте"}
    if low in greetings:
        return "Hello. Ask me about a person, a word, a date, or a page address."
    term = clean_query(text)
    if not term:
        return "Type a question, a person, a word, a date, or a page address."
    math = simple_math(term)
    if math:
        return math
    for lang in script_langs(term, locale):
        found = wiki_lookup(term, lang)
        if found:
            return clip(found, 900)
    found = duck_lookup(term)
    if found:
        return clip(found, 900)
    defined = dictionary_lookup(term)
    if defined:
        return clip(defined, 900)
    return "I could not find a clear answer for that. Try a fuller name, a single word, today's date, or a page address."


def ask(text, locale):
    raw = (text or "").strip()
    locale = locale or "en-US"
    if not raw:
        english = "Type a question, a person, a word, a date, or a page address."
        return {"answer": safe_translate(english, locale), "kind": "help"}
    if is_url(raw):
        try:
            english = explain_page(normalize_url(raw))
            return {"answer": safe_translate(english, locale), "kind": "page"}
        except Exception:
            english = "That page did not open. Check the address, or ask a question instead."
            return {"answer": safe_translate(english, locale), "kind": "error"}
    english = answer_question(raw, locale)
    return {"answer": safe_translate(english, locale), "kind": "answer"}