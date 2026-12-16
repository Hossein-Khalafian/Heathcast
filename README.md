# HeathCast

**Author:** Hossein Khalafian  
**Affiliation:** TUMO Labs, Yerevan

## Overview

HeathCast is a multilingual reading aid that helps people access and understand web content.

It is designed for people who:
- Cannot see the page.
- Cannot rely on hearing alone.
- Find long blocks of text difficult to follow.

HeathCast can explain a web page from its address or answer a question about a person, a word, or a date. It displays the answer in the selected language and can read the answer aloud.

HeathCast does not modify the original website.

## Web-page reading support

When you enter a web-page address, HeathCast analyzes the page and presents a simpler guide to its content. The project is designed to identify or explain:
- Images that do not have text descriptions.
- Buttons without accessible names.
- Form fields without labels.
- Heading structures that skip levels.
- Long or dense text, with a shorter explanation.
- Potentially heavy or distressing page content, with an informational warning.

For an image without a description, HeathCast can report its available name and the nearest heading. It does not generate a new visual description of the image or change the page.

Color contrast between text and background is not measured.

## Questions and language selection

On the Explain page, you can:
- Enter a web-page address to request a reading guide.
- Ask a question about a person, a word, or a date.
- Enter a basic arithmetic expression.
- Choose the language for the answer.

The language menu is populated from the speech voices available to the app. The menu displays language and country names. The available options can vary with the voice service.

The answer is translated into the selected language. English, Persian, and Russian answers are kept in their original language when they already match the selected language.

## Voice features

- Listen reads the displayed answer aloud.
- Speak uses the microphone to capture a spoken question.
- The Voice page lets you select a woman’s or man’s voice when one is available for the selected language.
- F9 — press once to start voice input; press F9 again to finish.
- F8 — stop the voice.

Voice availability differs by language. A language may be available for translated text even when a matching text-to-speech voice is unavailable.

The current microphone capture and global F8/F9 keyboard shortcuts are implemented for Windows. Voice input and speech services may require an internet connection. The app can use an optional local Faster-Whisper installation for speech recognition; without it, online speech recognition is used.

## App pages

- Home — introduces HeathCast.
- Explain — explains a web page or answers a question.
- Voice — provides voice-selection controls.
- Studies — presents context about potentially heavy online content and the project’s study material.
- About — provides project and author information.

## What HeathCast is not

HeathCast is a reading aid, not therapy or medical care.

It does not:
- Change the original website.
- Measure text-and-background color contrast.
- Monitor a person’s phone.
- Diagnose or label addiction.
- Run exposure therapy.

A warning about potentially heavy or distressing content is informational. It is not a diagnosis.

## Run HeathCast

### Requirements

- Python installed on your computer.
- An internet connection for online features.

### Installation

Download or clone the HeathCast repository from GitHub.

Open a terminal in the project folder and install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

On Windows, you can also use:

```powershell
py -m pip install -r requirements.txt
```

### Start the application

Run:

```bash
python app.py
```

On Windows, you can also use:

```powershell
py app.py
```

The app starts a local service and opens the interface in a desktop window when the web-view component is available. Otherwise, it opens the interface in your default browser.

Keep all project files together. In particular, `app.py` imports `assist.py`, and `assist.py` imports `scan.py`. Those files must be present in the project folder.

## Requirements

The project's `requirements.txt` contains:

```text
requests>=2.32
beautifulsoup4>=4.12
edge-tts>=7.2
pywebview>=5.0
```

An optional local speech-recognition setup can use `faster-whisper` and `numpy`. They are not included in the required dependency list.

## Example

**Example page address:**

https://en.wikipedia.org/wiki/Nature

**Example question:**

Who is Maryam Mirzakhani?

## Studies credit

Daksh Sharma, a psychiatric resident and a student at the National Institutes of Health, helped supply and collect the data.