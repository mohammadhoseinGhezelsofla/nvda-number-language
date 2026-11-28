# Number Language

* Author: Mohammadhosein Ghezelsofla
* Compatibility: NVDA 2024.1 to 2026.3.1

Announces numbers in any Unicode script (Latin, Persian, Arabic-Indic, Devanagari, Thai, Fullwidth, etc.) using your preferred language, even when the surrounding text is spoken in another language (for example, speaking numbers in English while reading Persian text).

## Key Features

- **Multilingual Digit Recognition:** Detects decimal digits across all Unicode scripts and normalizes them before announcement.
- **Smart Numeric Contexts:**
  - Thousands separators (`123,456`, `۱۲۳٬۴۵۶`) are read as a single whole number, while comma-separated lists (`1,2,3`) stay separate.
  - Decimals (`3.14`, `3.10`, `۳٫۱۴`) preserve trailing and inner zeros.
  - IPv4 addresses with optional ports and CIDR (`192.168.1.1:8080`, `192.168.1.0/24`), version numbers (`2026.3.1`), dates (`1405/09/07`, `2026-11-28`), and times (`00:23`, `08:05`).
  - English ordinals (`1st`, `2nd`, `3rd`, `4th`, `21st`, `Box2nd`).
  - Numbers starting with zero (such as phone numbers `09123456789`) and long numbers above a configurable digit threshold are read digit by digit.
- **Natural / Colloquial Style:** Optional natural phrasing (omits `and` in English and uses colloquial phrasing in Persian).
- **Respects NVDA Symbol Pronunciation:** Reads your active NVDA symbol verbosity level and customizations from NVDA's Punctuation/symbol pronunciation dialog to decide when separators between numbers are spoken.
- **Three Announcement Modes:**
  1. **Convert to words + switch synth language (Recommended):** Speaks numbers as words in the target language and emits `LangChangeCommand`.
  2. **Convert to words only:** Replaces numbers with words in the target language without changing synthesizer voice.
  3. **Switch synth language only:** Normalizes digits and wraps numbers in `LangChangeCommand`.
- **Character-by-Character Navigation:** Optionally applies your chosen number language when moving across single digits with arrow keys.

## Settings

Open **NVDA Menu -> Preferences -> Settings -> Number Language** to customize target language, announcement mode, colloquial style, character-by-character behavior, leading-zero and long-number rules, separator language, and quick-cycle languages.

## Keyboard Shortcuts

- `NVDA+Shift+N`: Toggle Number Language on or off.
- `NVDA+Control+Shift+N`: Cycle through quick-cycle target languages.
- `NVDA+Alt+Shift+N`: Cycle announcement mode.
- *(Unassigned)* Open Number Language settings (can be assigned in NVDA Input Gestures).
