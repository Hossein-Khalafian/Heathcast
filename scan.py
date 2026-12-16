"""Explain a real page for people who cannot see, hear, or follow long text.

The website itself is not changed.
"""

import sys

import requests
from bs4 import BeautifulSoup


HEADERS = {"User-Agent": "HeathCast/1.0 (school accessibility project)"}


def fetch(url):
    response = requests.get(url, timeout=15, headers=HEADERS)
    response.raise_for_status()
    return response.text


def is_hidden(tag):
    node = tag
    while node is not None and getattr(node, "name", None):
        if node.has_attr("hidden"):
            return True
        if str(node.get("aria-hidden", "")).lower() == "true":
            return True
        node = node.parent
    return False


def labelled_by(tag, soup):
    raw = (tag.get("aria-labelledby") or "").strip()
    if not raw:
        return ""
    parts = []
    for item_id in raw.split():
        node = soup.find(id=item_id)
        if node is None:
            continue
        text = node.get_text(" ", strip=True)
        if text:
            parts.append(text)
    return " ".join(parts)


def pictures_without_description(soup):
    missing = []
    for image in soup.find_all("img"):
        if is_hidden(image):
            continue
        if image.has_attr("alt"):
            continue
        missing.append(image.get("src") or "(no address)")
    return missing


def button_name(tag, soup):
    aria = (tag.get("aria-label") or "").strip()
    if aria:
        return aria
    from_ids = labelled_by(tag, soup)
    if from_ids:
        return from_ids
    if tag.name == "input":
        kind = (tag.get("type") or "").lower()
        if kind == "image" and (tag.get("alt") or "").strip():
            return tag.get("alt").strip()
        if not tag.has_attr("value") and kind in {"submit", "reset", "button"}:
            return kind
        value = (tag.get("value") or "").strip()
        if value:
            return value
    text = tag.get_text(" ", strip=True)
    if text:
        return text
    return (tag.get("title") or "").strip()


def buttons_without_name(soup):
    missing = []
    seen = set()
    for tag in soup.find_all(["button", "input"]):
        if tag.name == "input":
            kind = (tag.get("type") or "").lower()
            if kind not in {"button", "submit", "reset", "image"}:
                continue
        if is_hidden(tag):
            continue
        seen.add(id(tag))
        if not button_name(tag, soup):
            missing.append(tag.get("id") or tag.name)
    for tag in soup.find_all(attrs={"role": "button"}):
        if id(tag) in seen or is_hidden(tag):
            continue
        if not button_name(tag, soup):
            missing.append(tag.get("id") or tag.name)
    return missing


def field_has_label(tag, soup):
    if (tag.get("aria-label") or "").strip():
        return True
    if labelled_by(tag, soup):
        return True
    if (tag.get("title") or "").strip():
        return True
    element_id = tag.get("id")
    if element_id:
        label = soup.find("label", attrs={"for": element_id})
        if label is not None and label.get_text(" ", strip=True):
            return True
    parent = tag.find_parent("label")
    if parent is not None and parent.get_text(" ", strip=True):
        return True
    return False


def fields_without_label(soup):
    skip = {"hidden", "submit", "button", "reset", "image"}
    missing = []
    for tag in soup.find_all(["input", "textarea", "select"]):
        if is_hidden(tag):
            continue
        if tag.name == "input" and (tag.get("type") or "text").lower() in skip:
            continue
        if field_has_label(tag, soup):
            continue
        missing.append(tag.get("name") or tag.get("id") or tag.name)
    return missing


def heading_problems(soup):
    headings = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        if is_hidden(tag):
            continue
        headings.append(tag)
    if not headings:
        return ["no headings"]
    problems = []
    levels = [int(tag.name[1]) for tag in headings]
    if 1 not in levels:
        problems.append("no top heading")
    previous = levels[0]
    for level in levels[1:]:
        if level > previous + 1:
            problems.append("skipped a level")
        previous = level
    return problems


def picture_fix(src):
    name = (src or "").rsplit("/", 1)[-1]
    name = name.rsplit("?", 1)[0]
    return "Picture " + name + ": write one sentence that says what it shows."


def suggested_fixes(found):
    fixes = []
    for src in found["pictures"][:8]:
        fixes.append(picture_fix(src))
    extra = len(found["pictures"]) - 8
    if extra > 0:
        fixes.append(str(extra) + " more pictures need a description too.")
    for name in found["buttons"][:5]:
        fixes.append("Button " + str(name) + ": add words that say what it does.")
    for name in found["fields"][:5]:
        fixes.append("Field " + str(name) + ": add a label. Grey text inside the box is not a label.")
    for problem in found["headings"]:
        if problem == "no top heading":
            fixes.append("Add one top heading that says what the whole page is about.")
        elif problem == "no headings":
            fixes.append("Add headings so the page is not one wall of text.")
        else:
            fixes.append("Do not skip a heading level. Step one level at a time.")
    return fixes


def clean_name(src):
    name = (src or "").rsplit("/", 1)[-1]
    name = name.rsplit("?", 1)[0]
    return name or "a picture"


def nearest_heading(tag):
    for item in tag.find_all_previous(["h1", "h2", "h3", "h4", "h5", "h6"]):
        text = " ".join(item.get_text(" ", strip=True).split())
        if text:
            return text[:80]
    return ""


def help_for_people(soup, found):
    described = []
    pictures = []
    for image in soup.find_all("img"):
        if is_hidden(image):
            continue
        alt = image.get("alt")
        name = clean_name(image.get("src"))
        if alt is not None and str(alt).strip():
            if len(described) < 8:
                described.append("Picture: " + " ".join(str(alt).split()))
            continue
        if image.has_attr("alt"):
            continue
        near = nearest_heading(image)
        if near:
            line = "Picture " + name + ". Nearest part of the page: " + near + ". The page did not describe the picture."
        else:
            line = "Picture " + name + ". The page did not describe the picture."
        pictures.append(line)
        if len(pictures) >= 8:
            break
    controls = []
    for name in found["buttons"][:5]:
        controls.append("A button (" + str(name) + "). Its job is not written, so a listener cannot tell what it does.")
    for name in found["fields"][:5]:
        controls.append("A box (" + str(name) + "). It is not clear what to type.")
    easier = []
    for paragraph in soup.find_all("p"):
        if is_hidden(paragraph):
            continue
        words = paragraph.get_text(" ", strip=True).split()
        if len(words) < 16:
            continue
        easier.append(" ".join(words[:18]) + ".")
        if len(easier) >= 3:
            break
    page_map = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        if is_hidden(tag):
            continue
        text = " ".join(tag.get_text(" ", strip=True).split())
        if not text:
            continue
        page_map.append(tag.name.upper() + ": " + text[:80])
        if len(page_map) >= 10:
            break
    return {
        "map": page_map,
        "described": described,
        "pictures": pictures,
        "controls": controls,
        "easier": easier,
    }


def inspect_html(html):
    soup = BeautifulSoup(html or "", "html.parser")
    found = {
        "pictures": pictures_without_description(soup),
        "buttons": buttons_without_name(soup),
        "fields": fields_without_label(soup),
        "headings": heading_problems(soup),
    }
    found["fixes"] = suggested_fixes(found)
    found["help"] = help_for_people(soup, found)
    found["care"] = reading_care(soup, found)
    return found


HEAVY_WORDS = (
    "suicide",
    "self-harm",
    "self harm",
    "gore",
    "graphic violence",
    "overdose",
    "torture",
)


def reading_care(soup, found):
    text = soup.get_text(" ", strip=True).lower()
    caution = any(word in text for word in HEAVY_WORDS)
    long_bits = 0
    for paragraph in soup.find_all("p"):
        if len(paragraph.get_text(" ", strip=True).split()) >= 16:
            long_bits += 1
    heavy = caution or long_bits >= 4 or len(found["pictures"]) >= 12 or len(found["headings"]) >= 2
    lines = []
    if caution:
        lines.append("This page may hold graphic or distressing words. You can stop, read only the short text, or leave.")
    if heavy and not caution:
        lines.append("This page is heavy to follow. Start with the titles, then the shorter read.")
    if not lines:
        lines.append("This page looks steady. You can still use the shorter read if you want.")
    lines.append("This app is not a doctor and not a treatment. Care with a person is different from an app used alone.")
    return {"heavy": heavy, "caution": caution, "lines": lines}


def inspect_url(url):
    return inspect_html(fetch(url))


def print_group(title, items):
    print(title)
    print(len(items))
    for item in items[:5]:
        print(item)
    if len(items) > 5:
        print("...")


def main():
    if len(sys.argv) < 2:
        print("Add a real page address after the file name.")
        return 1
    url = sys.argv[1]
    found = inspect_url(url)
    print(url)
    print_group("Pictures with no description", found["pictures"])
    print_group("Buttons with no name", found["buttons"])
    print_group("Fields with no label", found["fields"])
    print_group("Heading problems", found["headings"])
    print("How to fix")
    for line in found["fixes"]:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())