# -*- coding: UTF-8 -*-
"""Pure-Python multilingual number tokenizer and converter.

This module intentionally has zero NVDA imports so it can run standalone via CLI,
unit tests, or inside the NVDA add-on.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import re
import unicodedata

from .separators import ensure_vendor_lib, get_separator_word, normalize_lang_code

ensure_vendor_lib()
from num2words import CONVERTER_CLASSES, num2words  # noqa: E402

VALID_MODES: tuple[str, ...] = ("hybrid", "num2words", "langChange")

# Match NVDA's `characterProcessing.SymbolLevel` integer values without importing NVDA.
SYMBOL_LEVEL_NONE = 0
SYMBOL_LEVEL_SOME = 100
SYMBOL_LEVEL_MOST = 200
SYMBOL_LEVEL_ALL = 300

_SEPARATOR_MIN_LEVEL: dict[str, int] = {
	"point": SYMBOL_LEVEL_NONE,
	"dot": SYMBOL_LEVEL_NONE,
	"minus": SYMBOL_LEVEL_NONE,
	"plus": SYMBOL_LEVEL_NONE,
	"colon": SYMBOL_LEVEL_NONE,
	"slash": SYMBOL_LEVEL_SOME,
	"dash": SYMBOL_LEVEL_MOST,
}


@dataclass(frozen=True)
class ProcessorConfig:
	"""Configuration governing how numbers are normalized and spoken."""

	target_lang: str = "en"
	mode: str = "hybrid"
	digit_by_digit_leading_zero: bool = True
	max_digits_for_whole_number: int = 9
	announce_separators_in_target_lang: bool = True
	colloquial_style: bool = True
	symbol_level: int = SYMBOL_LEVEL_ALL
	separator_min_levels: Mapping[str, int] | None = None

	def __post_init__(self) -> None:
		if self.mode not in VALID_MODES:
			raise ValueError(f"Unsupported mode {self.mode!r}; expected one of {VALID_MODES}")
		if self.max_digits_for_whole_number < 1:
			raise ValueError("max_digits_for_whole_number must be >= 1")


@dataclass(frozen=True)
class TextSegment:
	"""A contiguous piece of text annotated with whether it represents a number."""

	text: str
	is_number: bool = False


_DIGIT_CACHE: dict[tuple[str, str], str] = {}

_THOUSANDS_CHARS = frozenset(",\u066c\u060c")
_DECIMAL_CHARS = frozenset(".\u066b")

# Trailing sentence/phrase punctuation immediately after a number (followed by closing quotes/parens,
# whitespace, or end-of-string). Keeping this attached to the preceding number segment ensures NVDA's
# complex symbol lookbehind (e.g. `(?<=[^\s.])\.` for `. sentence ending`) succeeds instead of
# stripping the period at symbol level `none`.
_TRAILING_SENTENCE_PUNCT_RE = re.compile(
	r"^((?:\.(?!\.)|[!?\u061f;\u061b:,\u060c])[\"'”’)\]]*)(?=\s|$)"
)

# Detects sentence-ending punctuation followed by whitespace right before a number so we can
# capitalize the first letter of the converted number words (letting eSpeak NG recognize the
# sentence boundary natively after `<voice>` without injecting artificial delays).
_PRECEDING_SENTENCE_END_RE = re.compile(r"(?:[^\s.]\.|[!?\u061f])[\"'”’)\]]*\s+$")

# Master prioritized tokenizer applied on digit-normalized text (1:1 code point length).
_TOKEN_PATTERN = re.compile(
	r"(?P<hex_literal>(?<![A-Za-z0-9_])0[xX][0-9A-Fa-f]+(?![A-Za-z0-9_]))"
	r"|(?P<card_code>(?<!\d)\d{4}(?:[-\u2013]\d{4}){2,3}(?!\d))"
	r"|(?P<ipv4>(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?::\d{1,5})?(?:/\d{1,2})?(?!\d|[.\u066b]\d))"
	r"|(?P<version>(?<!\d)\d+(?:\.\d+){2,}(?!\d|[.\u066b]\d))"
	r"|(?P<date>(?<!\d)(?:\d{4}(?P<dsep1>[/\-\u2215])\d{1,2}(?P=dsep1)\d{1,2}"
	r"|\d{1,2}(?P<dsep2>[/\-\u2215])\d{1,2}(?P=dsep2)\d{2,4})(?!\d|[.\u066b]\d))"
	r"|(?P<time>(?<!\d)\d{1,2}:\d{2}(?::\d{2})?(?!\d|[.\u066b]\d))"
	r"|(?P<phone_hyphen>(?<!\d)(?:\+\d{1,3}[-\u2013]\d{2,4}[-\u2013]\d{3,8}(?:[-\u2013]\d{2,4})?"
	r"|0\d{1,3}[-\u2013]\d{3,8}(?:[-\u2013]\d{2,4})?)(?!\d))"
	r"|(?P<ordinal>(?<!\d)(?P<ord_num>\d{1,3}(?:[,\u066c\u060c]\d{3})+|\d+)"
	r"(?P<ord_suf>[sS][tT]|[nN][dD]|[rR][dD]|[tT][hH])(?![A-Za-z0-9_]))"
	r"|(?P<grouped_number>(?:(?<![\w.])(?P<g_sign>[-\u2212+])|(?<!\d))"
	r"(?P<g_int>\d{1,3}(?:[,\u066c\u060c]\d{3})+)(?:(?P<g_dsep>[.\u066b])(?P<g_frac>\d+))?"
	r"(?!\d|[,\u066c\u060c]\d|[.\u066b]\d))"
	r"|(?P<range_number>(?<![\d\-\u2212])(?P<r_a>\d+(?:[.\u066b]\d+)?)"
	r"(?P<r_sep>[-\u2013])(?P<r_b>\d+(?:[.\u066b]\d+)?)(?![\d.\u066b]|[-\u2013]\d))"
	r"|(?P<plain_number>(?:(?<![\w.])(?P<p_sign>[-\u2212+])|(?<!\d))"
	r"(?P<p_int>\d+)(?:(?P<p_dsep>[.\u066b])(?P<p_frac>\d+))?(?!\d))"
	r"|(?P<leading_decimal>(?:(?<![\w.])(?P<ld_sign>[-\u2212+])|(?<![\w.]))"
	r"(?P<ld_sep>[.\u066b])(?P<ld_frac>\d+)(?!\d))"
)


def contains_decimal_digits(text: str) -> bool:
	"""Return True if `text` contains at least one Unicode decimal digit."""
	return any(ch.isdecimal() for ch in text)


def normalize_digits(text: str) -> str:
	"""Convert any Unicode decimal digits (`Nd`) in `text` to ASCII `'0'-'9'` (1-to-1 length)."""
	if not text or text.isascii():
		return text
	out: list[str] = []
	for ch in text:
		if "0" <= ch <= "9":
			out.append(ch)
		elif ch.isdecimal():
			try:
				out.append(str(unicodedata.decimal(ch)))
			except ValueError:
				out.append(ch)
		else:
			out.append(ch)
	return "".join(out)


def resolve_num2words_lang(lang: str) -> str:
	"""Resolve `lang` to a supported key in `num2words.CONVERTER_CLASSES`."""
	normalized = normalize_lang_code(lang)
	if normalized in CONVERTER_CLASSES:
		return normalized
	lower = normalized.lower()
	for key in CONVERTER_CLASSES:
		if key.lower() == lower:
			return key
	base = lower.split("_", 1)[0]
	if base in CONVERTER_CLASSES:
		return base
	return "en"


def _clean_number_words(words: str, lang: str = "en", colloquial: bool = True) -> str:
	"""Strip commas emitted by `num2words` and optionally apply natural/colloquial style."""
	cleaned = re.sub(r"\s+", " ", re.sub(r"[,،、]", " ", words)).strip()
	if colloquial:
		base = normalize_lang_code(lang).lower().split("_", 1)[0]
		if base == "en":
			cleaned = re.sub(r"\s+", " ", re.sub(r"\band\b", " ", cleaned)).strip()
		elif base == "fa":
			cleaned = re.sub(r"\s+و\s+", "\u064f ", cleaned)
	return cleaned


def digits_to_words(digits: str, lang: str) -> str:
	"""Convert a string of digits one by one into spoken words in `lang`."""
	resolved = resolve_num2words_lang(lang)
	norm = normalize_digits(digits)
	words: list[str] = []
	for d in norm:
		if "0" <= d <= "9":
			cache_key = (resolved, d)
			word = _DIGIT_CACHE.get(cache_key)
			if word is None:
				word = _clean_number_words(num2words(int(d), lang=resolved), lang=resolved, colloquial=False)
				_DIGIT_CACHE[cache_key] = word
			words.append(word)
		else:
			words.append(d)
	return " ".join(words)


def int_to_words(digits: str, lang: str, colloquial: bool = True) -> str:
	"""Convert an integer digit string to words in `lang`, never using floats."""
	resolved = resolve_num2words_lang(lang)
	norm = normalize_digits(digits)
	try:
		return _clean_number_words(num2words(int(norm), lang=resolved), lang=resolved, colloquial=colloquial)
	except Exception:
		base = resolved.split("_", 1)[0]
		if base != resolved and base in CONVERTER_CLASSES:
			try:
				return _clean_number_words(num2words(int(norm), lang=base), lang=base, colloquial=colloquial)
			except Exception:
				pass
		return digits_to_words(norm, resolved)


def ordinal_to_words(digits: str, lang: str, colloquial: bool = True) -> str:
	"""Convert an integer digit string to ordinal words in `lang` (e.g. `1` -> `first`)."""
	resolved = resolve_num2words_lang(lang)
	norm = normalize_digits(digits)
	try:
		return _clean_number_words(
			num2words(int(norm), to="ordinal", lang=resolved),
			lang=resolved,
			colloquial=colloquial,
		)
	except Exception:
		base = resolved.split("_", 1)[0]
		if base != resolved and base in CONVERTER_CLASSES:
			try:
				return _clean_number_words(
					num2words(int(norm), to="ordinal", lang=base),
					lang=base,
					colloquial=colloquial,
				)
			except Exception:
				pass
		return int_to_words(norm, lang, colloquial=colloquial)


def _expected_english_ordinal_suffix(n: int) -> str:
	"""Return the grammatically valid English ordinal suffix for non-negative integer `n`."""
	if 11 <= (n % 100) <= 13:
		return "th"
	last = n % 10
	if last == 1:
		return "st"
	if last == 2:
		return "nd"
	if last == 3:
		return "rd"
	return "th"


def should_read_digit_by_digit(digits: str, cfg: ProcessorConfig) -> bool:
	"""Determine whether an integer digit string should be read digit-by-digit."""
	if cfg.digit_by_digit_leading_zero and len(digits) > 1 and digits.startswith("0"):
		return True
	if len(digits) > cfg.max_digits_for_whole_number:
		return True
	return False


def format_integer(digits: str, cfg: ProcessorConfig, force_digit_by_digit: bool = False) -> str:
	"""Format an integer digit string according to `cfg`."""
	norm = normalize_digits(digits)
	digit_by_digit = force_digit_by_digit or should_read_digit_by_digit(norm, cfg)
	if cfg.mode == "langChange":
		return " ".join(norm) if digit_by_digit else norm
	if digit_by_digit:
		return digits_to_words(norm, cfg.target_lang)
	return int_to_words(norm, cfg.target_lang, colloquial=cfg.colloquial_style)


def convert_single_digit(ch: str, cfg: ProcessorConfig) -> str:
	"""Fast path for converting a single Unicode decimal digit."""
	norm = normalize_digits(ch)
	if cfg.mode == "langChange":
		return norm
	return digits_to_words(norm, cfg.target_lang)


def _sign_to_key(sign: str | None) -> str | None:
	if not sign:
		return None
	if sign in ("-", "\u2212"):
		return "minus"
	if sign == "+":
		return "plus"
	return None


def _is_word_char(ch: str) -> bool:
	return ch.isalnum() or unicodedata.category(ch)[0] in ("L", "M", "N")


def _needs_word_boundary_space(left: str, right: str) -> bool:
	if not left or not right:
		return False
	lc, rc = left[-1], right[0]
	if lc.isspace() or rc.isspace():
		return False
	return _is_word_char(lc) and _is_word_char(rc)


def _should_announce_separator(sep_key: str, cfg: ProcessorConfig) -> bool:
	"""Return True if separator `sep_key` should be spoken at `cfg.symbol_level`."""
	if cfg.separator_min_levels is not None and sep_key in cfg.separator_min_levels:
		min_level = cfg.separator_min_levels[sep_key]
	else:
		min_level = _SEPARATOR_MIN_LEVEL.get(sep_key, SYMBOL_LEVEL_NONE)
	return cfg.symbol_level >= min_level


def _emit_compound_segments(
	items: list[tuple[str, bool, str]],
	cfg: ProcessorConfig,
) -> list[TextSegment]:
	"""Convert an alternating list of number/separator items into `TextSegment`s.

	Each item is `(value, is_sep, sep_key)`:
	- When `is_sep` is False: `value` is already formatted text for a numeric part.
	- When `is_sep` is True: `value` is the raw separator string (e.g. `"."`, `"/"`, `"-"`)
	  and `sep_key` is its lookup key in `SEPARATOR_WORDS` (e.g. `"dot"`, `"slash"`, `"dash"`).
	"""
	if cfg.announce_separators_in_target_lang:
		parts: list[str] = []
		for value, is_sep, sep_key in items:
			if is_sep:
				if _should_announce_separator(sep_key, cfg):
					parts.append(get_separator_word(cfg.target_lang, sep_key))
			else:
				parts.append(value)
		return [TextSegment(" ".join(parts), is_number=True)]

	segments: list[TextSegment] = []
	for value, is_sep, _sep_key in items:
		segments.append(TextSegment(value, is_number=not is_sep))
	return segments


def _format_decimal_segments(
	sign: str | None,
	int_digits: str,
	raw_dsep: str,
	frac_digits: str | None,
	cfg: ProcessorConfig,
) -> list[TextSegment]:
	"""Format an optional signed integer or decimal number into `TextSegment`s."""
	int_norm = normalize_digits(int_digits)
	int_text = format_integer(int_norm, cfg)
	sign_key = _sign_to_key(sign)

	if frac_digits is None:
		if sign_key is None:
			return [TextSegment(int_text, is_number=True)]
		if cfg.announce_separators_in_target_lang:
			if not _should_announce_separator(sign_key, cfg):
				return [TextSegment(int_text, is_number=True)]
			sign_word = get_separator_word(cfg.target_lang, sign_key)
			return [TextSegment(f"{sign_word} {int_text}", is_number=True)]
		return [
			TextSegment("-" if sign_key == "minus" else "+", is_number=False),
			TextSegment(int_text, is_number=True),
		]

	frac_norm = normalize_digits(frac_digits)
	if cfg.mode == "langChange":
		if cfg.announce_separators_in_target_lang:
			if " " not in int_text and _should_announce_separator("point", cfg):
				prefix = ""
				if sign_key is not None and _should_announce_separator(sign_key, cfg):
					prefix = f"{get_separator_word(cfg.target_lang, sign_key)} "
				return [TextSegment(f"{prefix}{int_text}.{frac_norm}", is_number=True)]
			# Huge integer part read digit-by-digit or decimal point suppressed: emit compound items.
			items: list[tuple[str, bool, str]] = []
			if sign_key is not None:
				items.append((sign or "", True, sign_key))
			items.append((int_text, False, ""))
			items.append((".", True, "point"))
			items.append((" ".join(frac_norm), False, ""))
			return _emit_compound_segments(items, cfg)

		# Separate decimal point in user's default NVDA language.
		segs: list[TextSegment] = []
		if sign_key is not None:
			segs.append(TextSegment("-" if sign_key == "minus" else "+", is_number=False))
		segs.append(TextSegment(int_text, is_number=True))
		segs.append(TextSegment(raw_dsep, is_number=False))
		segs.append(TextSegment(" ".join(frac_norm), is_number=True))
		return segs

	# num2words / hybrid mode
	frac_words = digits_to_words(frac_norm, cfg.target_lang)
	items = []
	if sign_key is not None:
		items.append((sign or "", True, sign_key))
	items.append((int_text, False, ""))
	items.append((raw_dsep, True, "point"))
	items.append((frac_words, False, ""))
	return _emit_compound_segments(items, cfg)


def _format_simple_decimal_token(raw_num: str, cfg: ProcessorConfig) -> list[TextSegment]:
	"""Format an unsigned `int` or `int.frac` token (used inside ranges)."""
	for dsep in _DECIMAL_CHARS:
		if dsep in raw_num:
			int_part, frac_part = raw_num.split(dsep, 1)
			return _format_decimal_segments(None, int_part, dsep, frac_part, cfg)
	return _format_decimal_segments(None, raw_num, "", None, cfg)


def _format_match(match: re.Match[str], raw_text: str, cfg: ProcessorConfig) -> list[TextSegment]:
	"""Convert a single regex match into a list of `TextSegment`s."""
	kind = match.lastgroup
	raw_slice = raw_text[match.start() : match.end()]
	norm_slice = match.group(0)

	if kind == "hex_literal":
		# Only treat as hex literal if the leading '0' was an ASCII '0' in raw text.
		if raw_slice[0] == "0":
			return [TextSegment(raw_slice, is_number=False)]
		return _format_decimal_segments(None, norm_slice, "", None, cfg)

	if kind == "card_code":
		parts = re.split(r"([-\u2013])", norm_slice)
		items: list[tuple[str, bool, str]] = []
		for part in parts:
			if part in ("-", "\u2013"):
				items.append((part, True, "dash"))
			else:
				items.append((format_integer(part, cfg, force_digit_by_digit=True), False, ""))
		return _emit_compound_segments(items, cfg)

	if kind == "ipv4":
		# Split optional /cidr and :port while preserving raw punctuation.
		main = norm_slice
		cidr_part: str | None = None
		port_part: str | None = None
		if "/" in main:
			main, cidr_part = main.split("/", 1)
		if ":" in main:
			main, port_part = main.split(":", 1)
		octets = main.split(".")
		# Validate octet ranges (0..255); even if out of range, read dotted segments rather than decimal.
		_ = all(0 <= int(o) <= 255 for o in octets)
		items = []
		for idx, octet in enumerate(octets):
			if idx > 0:
				items.append((".", True, "dot"))
			items.append((format_integer(octet, cfg), False, ""))
		if port_part is not None:
			items.append((":", True, "colon"))
			items.append((format_integer(port_part, cfg), False, ""))
		if cidr_part is not None:
			items.append(("/", True, "slash"))
			items.append((format_integer(cidr_part, cfg), False, ""))
		return _emit_compound_segments(items, cfg)

	if kind == "version":
		parts = norm_slice.split(".")
		items = []
		for idx, part in enumerate(parts):
			if idx > 0:
				items.append((".", True, "dot"))
			items.append((format_integer(part, cfg), False, ""))
		return _emit_compound_segments(items, cfg)

	if kind == "date":
		raw_parts = re.split(r"([/\-\u2215])", norm_slice)
		items = []
		for part in raw_parts:
			if part in ("/", "\u2215"):
				items.append((part, True, "slash"))
			elif part == "-":
				items.append((part, True, "dash"))
			else:
				items.append((format_integer(part, cfg), False, ""))
		return _emit_compound_segments(items, cfg)

	if kind == "time":
		parts = norm_slice.split(":")
		mm = int(parts[1])
		ss = int(parts[2]) if len(parts) > 2 else 0
		if mm <= 59 and ss <= 59:
			items = []
			for idx, part in enumerate(parts):
				if idx > 0:
					items.append((":", True, "colon"))
				# Match eSpeak NG (`numbers.c`): strip leading zero on the hour (00:23 -> 0:23, 08:05 -> 8:05).
				part_digits = str(int(part)) if idx == 0 else part
				items.append((format_integer(part_digits, cfg), False, ""))
			return _emit_compound_segments(items, cfg)
		# Not a valid clock time (e.g. 14:75): keep colon outside and format numbers independently.
		fallback_segs: list[TextSegment] = []
		for idx, part in enumerate(parts):
			if idx > 0:
				fallback_segs.append(TextSegment(":", is_number=False))
			fallback_segs.append(TextSegment(format_integer(part, cfg), is_number=True))
		return fallback_segs

	if kind == "phone_hyphen":
		items = []
		rest = norm_slice
		if rest.startswith("+"):
			items.append(("+", True, "plus"))
			rest = rest[1:]
		for part in re.split(r"([-\u2013])", rest):
			if part in ("-", "\u2013"):
				items.append((part, True, "dash"))
			else:
				items.append((format_integer(part, cfg, force_digit_by_digit=True), False, ""))
		return _emit_compound_segments(items, cfg)

	if kind == "ordinal":
		ord_num_raw = match.group("ord_num")
		ord_suf_raw = match.group("ord_suf")
		ord_digits = "".join(ch for ch in ord_num_raw if ch not in _THOUSANDS_CHARS)
		ord_norm = normalize_digits(ord_digits)
		n = int(ord_norm)
		is_valid_ordinal = (
			ord_suf_raw.lower() == _expected_english_ordinal_suffix(n)
			and not (len(ord_norm) > 1 and ord_norm.startswith("0"))
			and len(ord_norm) <= cfg.max_digits_for_whole_number
		)
		if is_valid_ordinal:
			if cfg.mode == "langChange":
				return [TextSegment(f"{ord_norm}{ord_suf_raw.lower()}", is_number=True)]
			return [TextSegment(ordinal_to_words(ord_norm, cfg.target_lang, colloquial=cfg.colloquial_style), is_number=True)]
		# Mismatched suffix (e.g. model code like `4st`): format digits normally and keep suffix untouched.
		return [
			TextSegment(format_integer(ord_norm, cfg), is_number=True),
			TextSegment(ord_suf_raw, is_number=False),
		]

	if kind == "grouped_number":
		sign = match.group("g_sign")
		int_raw = match.group("g_int")
		int_clean = "".join(ch for ch in int_raw if ch not in _THOUSANDS_CHARS)
		dsep = match.group("g_dsep") or ""
		frac = match.group("g_frac")
		return _format_decimal_segments(sign, int_clean, dsep, frac, cfg)

	if kind == "range_number":
		r_a = match.group("r_a")
		r_sep = match.group("r_sep")
		r_b = match.group("r_b")
		segs_a = _format_simple_decimal_token(r_a, cfg)
		segs_b = _format_simple_decimal_token(r_b, cfg)
		if cfg.announce_separators_in_target_lang:
			if _should_announce_separator("dash", cfg):
				sep_seg = TextSegment(get_separator_word(cfg.target_lang, "dash"), is_number=True)
				combined = segs_a + [sep_seg] + segs_b
			else:
				combined = segs_a + segs_b
			if all(s.is_number for s in combined):
				return [TextSegment(" ".join(s.text for s in combined), is_number=True)]
			return combined
		return segs_a + [TextSegment(r_sep, is_number=False)] + segs_b

	if kind == "plain_number":
		sign = match.group("p_sign")
		int_raw = match.group("p_int")
		dsep = match.group("p_dsep") or ""
		frac = match.group("p_frac")
		return _format_decimal_segments(sign, int_raw, dsep, frac, cfg)

	if kind == "leading_decimal":
		sign = match.group("ld_sign")
		dsep = match.group("ld_sep") or "."
		frac = match.group("ld_frac")
		return _format_decimal_segments(sign, "0", dsep, frac, cfg)

	return [TextSegment(raw_slice, is_number=False)]


def _preceding_ends_sentence(out: list[TextSegment]) -> bool:
	"""Return True if the accumulated text in `out` ends with sentence-ending punctuation + space."""
	if not out:
		return False
	# Look at the tail of the last 2 segments (covers both `"سلام. "` and `["five.", " "]`).
	tail = "".join(s.text for s in out[-2:])
	return bool(_PRECEDING_SENTENCE_END_RE.search(tail))


def _append_segment_with_spacing(
	out: list[TextSegment],
	seg: TextSegment,
	add_word_boundaries: bool,
	attach_trailing_punct: bool = False,
) -> None:
	"""Append `seg` to `out`, coalescing adjacent same-kind segments and inserting spacing if needed."""
	if not seg.text:
		return
	if add_word_boundaries and seg.is_number and _preceding_ends_sentence(out):
		if seg.text[0].islower():
			seg = TextSegment(seg.text[0].upper() + seg.text[1:], is_number=True)
	if out:
		prev = out[-1]
		if attach_trailing_punct and prev.is_number and not seg.is_number:
			punct_match = _TRAILING_SENTENCE_PUNCT_RE.match(seg.text)
			if punct_match:
				punct = punct_match.group(1)
				out[-1] = TextSegment(prev.text + punct, is_number=True)
				rest = seg.text[len(punct) :]
				if not rest:
					return
				seg = TextSegment(rest, is_number=False)
				prev = out[-1]

		if (
			add_word_boundaries
			and (prev.is_number != seg.is_number)
			and _needs_word_boundary_space(prev.text, seg.text)
		):
			if not prev.is_number:
				out[-1] = TextSegment(prev.text + " ", is_number=False)
			else:
				seg = TextSegment(" " + seg.text, is_number=False)

		prev = out[-1]
		if prev.is_number == seg.is_number:
			if prev.is_number and _needs_word_boundary_space(prev.text, seg.text):
				out[-1] = TextSegment(prev.text + " " + seg.text, is_number=True)
			else:
				out[-1] = TextSegment(prev.text + seg.text, is_number=prev.is_number)
			return
	out.append(seg)


def segment_text(text: str, cfg: ProcessorConfig | None = None) -> list[TextSegment]:
	"""Tokenize `text` into plain and converted numeric `TextSegment`s."""
	if cfg is None:
		cfg = ProcessorConfig()
	if not text or not contains_decimal_digits(text):
		return [TextSegment(text, is_number=False)] if text else []

	norm_text = normalize_digits(text)
	add_word_boundaries = cfg.mode in ("num2words", "hybrid")
	segments: list[TextSegment] = []
	last_end = 0

	for match in _TOKEN_PATTERN.finditer(norm_text):
		start, end = match.span()
		if start > last_end:
			_append_segment_with_spacing(
				segments,
				TextSegment(text[last_end:start], is_number=False),
				add_word_boundaries,
				attach_trailing_punct=True,
			)
		for seg in _format_match(match, text, cfg):
			_append_segment_with_spacing(segments, seg, add_word_boundaries)
		last_end = end

	if last_end < len(text):
		_append_segment_with_spacing(
			segments,
			TextSegment(text[last_end:], is_number=False),
			add_word_boundaries,
			attach_trailing_punct=True,
		)

	return segments


def convert_text(text: str, cfg: ProcessorConfig | None = None) -> str:
	"""Return `text` with all recognized numbers converted according to `cfg`."""
	if cfg is None:
		cfg = ProcessorConfig()
	return "".join(seg.text for seg in segment_text(text, cfg))
