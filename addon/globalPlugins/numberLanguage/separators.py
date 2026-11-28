# -*- coding: UTF-8 -*-
"""Localized spoken words for structural separators and language display names."""

from __future__ import annotations

from pathlib import Path
import sys


def ensure_vendor_lib() -> None:
	"""Ensure the vendored `lib` directory is on `sys.path` without shadowing stdlib."""
	lib_dir = str(Path(__file__).resolve().parent / "lib")
	if Path(lib_dir).is_dir() and lib_dir not in sys.path:
		sys.path.append(lib_dir)


SEPARATOR_WORDS: dict[str, dict[str, str]] = {
	"en": {
		"dot": "dot",
		"point": "point",
		"slash": "slash",
		"colon": "colon",
		"dash": "dash",
		"minus": "minus",
		"plus": "plus",
	},
	"fa": {
		"dot": "نقطه",
		"point": "ممیز",
		"slash": "اسلش",
		"colon": "دونقطه",
		"dash": "خط تیره",
		"minus": "منفی",
		"plus": "مثبت",
	},
	"ar": {
		"dot": "نقطة",
		"point": "فاصلة",
		"slash": "شرطة مائلة",
		"colon": "نقطتان",
		"dash": "شرطة",
		"minus": "ناقص",
		"plus": "زائد",
	},
	"de": {
		"dot": "Punkt",
		"point": "Komma",
		"slash": "Schrägstrich",
		"colon": "Doppelpunkt",
		"dash": "Bindestrich",
		"minus": "minus",
		"plus": "plus",
	},
	"fr": {
		"dot": "point",
		"point": "virgule",
		"slash": "barre oblique",
		"colon": "deux-points",
		"dash": "tiret",
		"minus": "moins",
		"plus": "plus",
	},
	"es": {
		"dot": "punto",
		"point": "punto",
		"slash": "barra",
		"colon": "dos puntos",
		"dash": "guion",
		"minus": "menos",
		"plus": "más",
	},
	"it": {
		"dot": "punto",
		"point": "virgola",
		"slash": "barra",
		"colon": "due punti",
		"dash": "trattino",
		"minus": "meno",
		"plus": "più",
	},
	"pt": {
		"dot": "ponto",
		"point": "vírgula",
		"slash": "barra",
		"colon": "dois pontos",
		"dash": "hífen",
		"minus": "menos",
		"plus": "mais",
	},
	"ru": {
		"dot": "точка",
		"point": "точка",
		"slash": "слэш",
		"colon": "двоеточие",
		"dash": "дефис",
		"minus": "минус",
		"plus": "плюс",
	},
	"tr": {
		"dot": "nokta",
		"point": "virgül",
		"slash": "eğik çizgi",
		"colon": "iki nokta",
		"dash": "tire",
		"minus": "eksi",
		"plus": "artı",
	},
	"nl": {
		"dot": "punt",
		"point": "komma",
		"slash": "slash",
		"colon": "dubbele punt",
		"dash": "streepje",
		"minus": "min",
		"plus": "plus",
	},
	"pl": {
		"dot": "kropka",
		"point": "przecinek",
		"slash": "ukośnik",
		"colon": "dwukropek",
		"dash": "myślnik",
		"minus": "minus",
		"plus": "plus",
	},
	"uk": {
		"dot": "крапка",
		"point": "кома",
		"slash": "скісна риска",
		"colon": "двокрапка",
		"dash": "дефіс",
		"minus": "мінус",
		"plus": "плюс",
	},
	"hi": {
		"dot": "डॉट",
		"point": "दशमलव",
		"slash": "स्लैश",
		"colon": "कोलन",
		"dash": "डैश",
		"minus": "माइनस",
		"plus": "प्लस",
	},
	"ja": {
		"dot": "ドット",
		"point": "てん",
		"slash": "スラッシュ",
		"colon": "コロン",
		"dash": "ハイフン",
		"minus": "マイナス",
		"plus": "プラス",
	},
	"ko": {
		"dot": "점",
		"point": "점",
		"slash": "슬래시",
		"colon": "콜론",
		"dash": "다시",
		"minus": "마이너스",
		"plus": "플러스",
	},
	"zh": {
		"dot": "点",
		"point": "点",
		"slash": "斜杠",
		"colon": "冒号",
		"dash": "短横线",
		"minus": "负",
		"plus": "正",
	},
	"he": {
		"dot": "נקודה",
		"point": "נקודה",
		"slash": "לוכסן",
		"colon": "נקודתיים",
		"dash": "מקף",
		"minus": "מינוס",
		"plus": "פלוס",
	},
	"sv": {
		"dot": "punkt",
		"point": "komma",
		"slash": "snedstreck",
		"colon": "kolon",
		"dash": "bindestreck",
		"minus": "minus",
		"plus": "plus",
	},
	"no": {
		"dot": "punktum",
		"point": "komma",
		"slash": "skråstrek",
		"colon": "kolon",
		"dash": "bindestrek",
		"minus": "minus",
		"plus": "pluss",
	},
	"da": {
		"dot": "punktum",
		"point": "komma",
		"slash": "skråstreg",
		"colon": "kolon",
		"dash": "bindestreg",
		"minus": "minus",
		"plus": "plus",
	},
	"fi": {
		"dot": "piste",
		"point": "pilkku",
		"slash": "kauttaviiva",
		"colon": "kaksoispiste",
		"dash": "viiva",
		"minus": "miinus",
		"plus": "plus",
	},
	"cs": {
		"dot": "tečka",
		"point": "čárka",
		"slash": "lomítko",
		"colon": "dvojtečka",
		"dash": "pomlčka",
		"minus": "mínus",
		"plus": "plus",
	},
	"ro": {
		"dot": "punct",
		"point": "virgulă",
		"slash": "bară oblică",
		"colon": "două puncte",
		"dash": "cratimă",
		"minus": "minus",
		"plus": "plus",
	},
	"hu": {
		"dot": "pont",
		"point": "egész",
		"slash": "perjel",
		"colon": "kettőspont",
		"dash": "kötőjel",
		"minus": "mínusz",
		"plus": "plusz",
	},
	"el": {
		"dot": "τελεία",
		"point": "κόμμα",
		"slash": "κάθετος",
		"colon": "άνω κάτω τελεία",
		"dash": "παύλα",
		"minus": "μείον",
		"plus": "συν",
	},
	"vi": {
		"dot": "chấm",
		"point": "phẩy",
		"slash": "gạch chéo",
		"colon": "hai chấm",
		"dash": "gạch ngang",
		"minus": "trừ",
		"plus": "cộng",
	},
	"id": {
		"dot": "titik",
		"point": "koma",
		"slash": "garis miring",
		"colon": "titik dua",
		"dash": "tanda hubung",
		"minus": "minus",
		"plus": "plus",
	},
	"th": {
		"dot": "จุด",
		"point": "จุด",
		"slash": "ทับ",
		"colon": "ทวิภาค",
		"dash": "ขีด",
		"minus": "ลบ",
		"plus": "บวก",
	},
}

LANGUAGE_NAMES: dict[str, str] = {
	"en": "English (en)",
	"en_IN": "English (India) (en_IN)",
	"en_NG": "English (Nigeria) (en_NG)",
	"fa": "فارسی / Persian (fa)",
	"ar": "العربية / Arabic (ar)",
	"de": "Deutsch / German (de)",
	"fr": "Français / French (fr)",
	"fr_BE": "Français (Belgique) (fr_BE)",
	"fr_CH": "Français (Suisse) (fr_CH)",
	"fr_DZ": "Français (Algérie) (fr_DZ)",
	"es": "Español / Spanish (es)",
	"es_CO": "Español (Colombia) (es_CO)",
	"es_CR": "Español (Costa Rica) (es_CR)",
	"es_GT": "Español (Guatemala) (es_GT)",
	"es_NI": "Español (Nicaragua) (es_NI)",
	"es_VE": "Español (Venezuela) (es_VE)",
	"it": "Italiano / Italian (it)",
	"pt": "Português / Portuguese (pt)",
	"pt_BR": "Português (Brasil) (pt_BR)",
	"ru": "Русский / Russian (ru)",
	"tr": "Türkçe / Turkish (tr)",
	"nl": "Nederlands / Dutch (nl)",
	"pl": "Polski / Polish (pl)",
	"uk": "Українська / Ukrainian (uk)",
	"ja": "日本語 / Japanese (ja)",
	"ko": "한국어 / Korean (ko)",
	"he": "עברית / Hebrew (he)",
	"sv": "Svenska / Swedish (sv)",
	"no": "Norsk / Norwegian (no)",
	"da": "Dansk / Danish (da)",
	"fi": "Suomi / Finnish (fi)",
	"cs": "Čeština / Czech (cs)",
	"ro": "Română / Romanian (ro)",
	"hu": "Magyar / Hungarian (hu)",
	"vi": "Tiếng Việt / Vietnamese (vi)",
	"id": "Bahasa Indonesia / Indonesian (id)",
	"th": "ไทย / Thai (th)",
	"am": "አማርኛ / Amharic (am)",
	"az": "Azərbaycan / Azerbaijani (az)",
	"be": "Беларуская / Belarusian (be)",
	"bn": "বাংলা / Bengali (bn)",
	"ca": "Català / Catalan (ca)",
	"ce": "Нохчийн / Chechen (ce)",
	"cy": "Cymraeg / Welsh (cy)",
	"eo": "Esperanto (eo)",
	"is": "Íslenska / Icelandic (is)",
	"kn": "ಕನ್ನಡ / Kannada (kn)",
	"kz": "Қазақша / Kazakh (kz)",
	"lt": "Lietuvių / Lithuanian (lt)",
	"lv": "Latviešu / Latvian (lv)",
	"sk": "Slovenčina / Slovak (sk)",
	"sl": "Slovenščina / Slovenian (sl)",
	"sr": "Српски / Serbian (sr)",
	"te": "తెలుగు / Telugu (te)",
	"tet": "Tetum (tet)",
	"tg": "Тоҷикӣ / Tajik (tg)",
}

_POPULAR_ORDER: tuple[str, ...] = (
	"en",
	"fa",
	"ar",
	"de",
	"fr",
	"es",
	"it",
	"pt",
	"ru",
	"tr",
)


def normalize_lang_code(lang: str) -> str:
	"""Normalize a language code into lowercase base + optional region."""
	return (lang or "en").strip().replace("-", "_")


def get_separator_word(lang: str, key: str) -> str:
	"""Return the spoken separator word for `key` in `lang`, falling back to English."""
	normalized = normalize_lang_code(lang).lower()
	base = normalized.split("_", 1)[0]
	table = SEPARATOR_WORDS.get(normalized) or SEPARATOR_WORDS.get(base) or SEPARATOR_WORDS["en"]
	return table.get(key) or SEPARATOR_WORDS["en"].get(key, key)


def get_language_label(lang: str) -> str:
	"""Return a human-friendly display label for a language code."""
	normalized = normalize_lang_code(lang)
	if normalized in LANGUAGE_NAMES:
		return LANGUAGE_NAMES[normalized]
	lower = normalized.lower()
	for code, label in LANGUAGE_NAMES.items():
		if code.lower() == lower:
			return label
	return normalized


def get_supported_languages() -> list[tuple[str, str]]:
	"""Return `(code, display_label)` pairs supported by `num2words`, popular first."""
	ensure_vendor_lib()
	from num2words import CONVERTER_CLASSES

	available = set(CONVERTER_CLASSES.keys())
	ordered: list[str] = [code for code in _POPULAR_ORDER if code in available]
	remaining = sorted(code for code in available if code not in ordered)
	ordered.extend(remaining)
	return [(code, get_language_label(code)) for code in ordered]
