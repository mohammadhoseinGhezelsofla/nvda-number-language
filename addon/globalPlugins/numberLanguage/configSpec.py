# -*- coding: UTF-8 -*-
"""NVDA configuration specification and helpers for Number Language."""

from __future__ import annotations

import characterProcessing
import config
import speech

from .numberProcessor import (
	ProcessorConfig,
	SYMBOL_LEVEL_NONE,
	SYMBOL_LEVEL_SOME,
	VALID_MODES,
)
from .separators import normalize_lang_code

SECTION_NAME = "numberLanguage"

CONFIG_SPEC: dict[str, str] = {
	"enabled": "boolean(default=True)",
	"targetLanguage": 'string(default="en")',
	"mode": 'option("hybrid", "num2words", "langChange", default="hybrid")',
	"processCharacterMode": "boolean(default=True)",
	"digitByDigitLeadingZero": "boolean(default=True)",
	"maxDigitsForWholeNumber": "integer(min=1, max=30, default=9)",
	"announceSeparatorsInTargetLang": "boolean(default=True)",
	"colloquialStyle": "boolean(default=True)",
	"quickCycleLanguages": 'string(default="en,fa,ar,de,fr,es,ru,tr")',
}


def register_config_spec() -> None:
	"""Register the add-on section inside NVDA's global `config.conf.spec`."""
	config.conf.spec[SECTION_NAME] = CONFIG_SPEC


def get_section():
	"""Return the validated configuration section for Number Language."""
	if SECTION_NAME not in config.conf.spec:
		register_config_spec()
	return config.conf[SECTION_NAME]


def get_nvda_separator_min_levels(locale: str | None = None) -> dict[str, int]:
	"""Read user-customized symbol levels from NVDA's Punctuation/symbol pronunciation data.

	Uses NVDA's cached `characterProcessing._localeSpeechSymbolProcessors`, which automatically
	merges built-in locale symbol dictionaries with user overrides and refreshes whenever the
	user saves changes in the Punctuation/symbol pronunciation dialog.
	"""
	try:
		active_locale = locale or speech.getCurrentLanguage()
		try:
			processor = characterProcessing._localeSpeechSymbolProcessors.fetchLocaleData(active_locale)
		except LookupError:
			processor = characterProcessing._localeSpeechSymbolProcessors.fetchLocaleData("en")
		symbols = processor.computedSymbols
	except Exception:
		return {}

	levels: dict[str, int] = {}

	def _sym_level(identifier: str) -> int | None:
		sym = symbols.get(identifier)
		if sym is None or sym.level is None:
			return None
		return int(sym.level)

	# Decimal point (e.g. 3.14)
	dec_level = _sym_level("decimal point")
	dot_level = _sym_level(".")
	if dec_level is not None:
		levels["point"] = dec_level
	elif dot_level is not None:
		levels["point"] = dot_level

	# Dotted compounds (IPs, versions): NVDA's `decimal point` complex symbol matches dots between
	# digits, so take the lower of `decimal point` and `.` to mirror NVDA's native behavior.
	dot_candidates = [lvl for lvl in (dec_level, dot_level) if lvl is not None]
	if dot_candidates:
		levels["dot"] = min(dot_candidates)

	# Unary minus / negative number
	neg_level = _sym_level("negative number")
	dash_level = _sym_level("-")
	if neg_level is not None:
		levels["minus"] = neg_level
	elif dash_level is not None:
		levels["minus"] = dash_level

	# Dash between numbers (ranges, ISO dates, phones, cards)
	if dash_level is not None:
		levels["dash"] = dash_level

	# Slash (dates, CIDR)
	slash_level = _sym_level("/")
	if slash_level is not None:
		levels["slash"] = slash_level

	# Unary plus
	plus_level = _sym_level("+")
	if plus_level is not None:
		levels["plus"] = plus_level

	# Colon (times like 00:23, ports like :8080):
	# If NVDA preserves raw `:` for the synthesizer (SYMPRES_ALWAYS or SYMPRES_NOREP), synths like
	# eSpeak NG speak `:` even at level NONE; if the user changed preserve to NEVER, honor `sym.level`.
	colon_sym = symbols.get(":")
	if colon_sym is not None and colon_sym.level is not None:
		preserve_sent = colon_sym.preserve in (
			characterProcessing.SYMPRES_ALWAYS,
			characterProcessing.SYMPRES_NOREP,
		)
		levels["colon"] = SYMBOL_LEVEL_NONE if preserve_sent else int(colon_sym.level)

	return levels


def get_processor_config() -> ProcessorConfig:
	"""Build a `ProcessorConfig` snapshot from current NVDA configuration."""
	sect = get_section()
	mode = sect["mode"]
	if mode not in VALID_MODES:
		mode = "hybrid"
	max_digits = int(sect["maxDigitsForWholeNumber"])
	if max_digits < 1:
		max_digits = 9
	try:
		symbol_level = int(config.conf["speech"]["symbolLevel"])
	except Exception:
		symbol_level = SYMBOL_LEVEL_SOME
	separator_min_levels = get_nvda_separator_min_levels() or None
	return ProcessorConfig(
		target_lang=normalize_lang_code(sect["targetLanguage"]) or "en",
		mode=mode,
		digit_by_digit_leading_zero=bool(sect["digitByDigitLeadingZero"]),
		max_digits_for_whole_number=max_digits,
		announce_separators_in_target_lang=bool(sect["announceSeparatorsInTargetLang"]),
		colloquial_style=bool(sect["colloquialStyle"]),
		symbol_level=symbol_level,
		separator_min_levels=separator_min_levels,
	)


def parse_quick_cycle_languages(raw: str) -> list[str]:
	"""Parse comma-separated language codes into a deduplicated non-empty list."""
	items: list[str] = []
	seen: set[str] = set()
	for part in (raw or "").split(","):
		code = normalize_lang_code(part)
		if code and code.lower() not in seen:
			seen.add(code.lower())
			items.append(code)
	return items or ["en", "fa"]
