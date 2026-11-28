# -*- coding: UTF-8 -*-
"""NVDA speech-sequence filter built on top of `numberProcessor`."""

from __future__ import annotations

from typing import Any

from .numberProcessor import (
	ProcessorConfig,
	contains_decimal_digits,
	convert_single_digit,
	convert_text,
	segment_text,
)
from .separators import normalize_lang_code

try:
	from speech.commands import CharacterModeCommand, LangChangeCommand
except ImportError:  # Standalone tests / CLI outside NVDA
	CharacterModeCommand = None  # type: ignore[assignment]
	LangChangeCommand = None  # type: ignore[assignment]


def _should_switch_lang(
	current_lang: str | None,
	target_lang: str,
	lang_cmd_cls: type[Any] | None,
) -> bool:
	"""Return True if a `LangChangeCommand` should be emitted around target-language text."""
	if lang_cmd_cls is None:
		return False
	if current_lang is None:
		return True
	return normalize_lang_code(current_lang).lower() != normalize_lang_code(target_lang).lower()


def _append_chunk_item(chunk: list[Any], value: Any) -> None:
	"""Append `value` to a single-item chunk, merging adjacent strings within that item."""
	if isinstance(value, str):
		if not value:
			return
		if chunk and isinstance(chunk[-1], str):
			chunk[-1] += value
			return
	chunk.append(value)


def _compact_sequence(
	seq: list[Any],
	lang_cmd_cls: type[Any] | None,
) -> list[Any]:
	"""Drop back-to-back and redundant `LangChangeCommand` items without fusing separate chunks."""
	compacted: list[Any] = []
	# Track active language stack of emitted LangChangeCommands so popping a trailing
	# back-to-back command can still detect whether the next one is redundant.
	lang_history: list[str | None] = []

	for item in seq:
		if isinstance(item, str):
			if not item:
				continue
			compacted.append(item)
		elif lang_cmd_cls is not None and isinstance(item, lang_cmd_cls):
			if compacted and isinstance(compacted[-1], lang_cmd_cls):
				compacted.pop()
				if lang_history:
					lang_history.pop()
			if lang_history and lang_history[-1] == item.lang:
				continue
			compacted.append(item)
			lang_history.append(item.lang)
		else:
			compacted.append(item)
	return compacted


def filter_speech_sequence(
	speech_sequence: list[Any],
	cfg: ProcessorConfig,
	*,
	enabled: bool = True,
	process_character_mode: bool = True,
	lang_cmd_cls: type[Any] | None = LangChangeCommand,
	char_mode_cmd_cls: type[Any] | None = CharacterModeCommand,
) -> list[Any]:
	"""Transform numbers inside an NVDA `SpeechSequence` according to `cfg`."""
	if not enabled or not speech_sequence:
		return speech_sequence

	result: list[Any] = []
	current_lang: str | None = None
	in_char_mode = False

	for item in speech_sequence:
		if lang_cmd_cls is not None and isinstance(item, lang_cmd_cls):
			current_lang = item.lang
			result.append(item)
			continue

		if char_mode_cmd_cls is not None and isinstance(item, char_mode_cmd_cls):
			in_char_mode = bool(item.state)
			result.append(item)
			continue

		if not isinstance(item, str):
			result.append(item)
			continue

		if not contains_decimal_digits(item):
			result.append(item)
			continue

		if in_char_mode:
			if not process_character_mode:
				result.append(item)
				continue

			if len(item) == 1 and item.isdecimal():
				digit_out = convert_single_digit(item, cfg)
				switch_lang = cfg.mode in ("langChange", "hybrid") and _should_switch_lang(
					current_lang,
					cfg.target_lang,
					lang_cmd_cls,
				)
				if cfg.mode == "langChange":
					if switch_lang:
						result.extend((lang_cmd_cls(cfg.target_lang), digit_out, lang_cmd_cls(current_lang)))
					else:
						result.append(digit_out)
				else:
					# Exit CharacterMode temporarily so converted words like "five" are not spelled letter-by-letter.
					if char_mode_cmd_cls is not None:
						result.append(char_mode_cmd_cls(False))
					if switch_lang:
						result.append(lang_cmd_cls(cfg.target_lang))
					result.append(digit_out)
					if switch_lang:
						result.append(lang_cmd_cls(current_lang))
					if char_mode_cmd_cls is not None:
						result.append(char_mode_cmd_cls(True))
				continue

			# Multi-character string inside character mode
			chunk: list[Any] = []
			if cfg.mode == "langChange":
				for seg in segment_text(item, cfg):
					if not seg.text:
						continue
					if seg.is_number and _should_switch_lang(current_lang, cfg.target_lang, lang_cmd_cls):
						_append_chunk_item(chunk, lang_cmd_cls(cfg.target_lang))
						_append_chunk_item(chunk, seg.text)
						_append_chunk_item(chunk, lang_cmd_cls(current_lang))
					else:
						_append_chunk_item(chunk, seg.text)
			else:
				for seg in segment_text(item, cfg):
					if not seg.text:
						continue
					if seg.is_number:
						if char_mode_cmd_cls is not None:
							_append_chunk_item(chunk, char_mode_cmd_cls(False))
						switch_lang = cfg.mode == "hybrid" and _should_switch_lang(
							current_lang,
							cfg.target_lang,
							lang_cmd_cls,
						)
						if switch_lang:
							_append_chunk_item(chunk, lang_cmd_cls(cfg.target_lang))
						_append_chunk_item(chunk, seg.text)
						if switch_lang:
							_append_chunk_item(chunk, lang_cmd_cls(current_lang))
						if char_mode_cmd_cls is not None:
							_append_chunk_item(chunk, char_mode_cmd_cls(True))
					else:
						_append_chunk_item(chunk, seg.text)
			result.extend(chunk)
			continue

		# Normal speech mode (not in CharacterMode)
		if cfg.mode == "num2words":
			result.append(convert_text(item, cfg))
			continue

		chunk = []
		for seg in segment_text(item, cfg):
			if not seg.text:
				continue
			if seg.is_number and _should_switch_lang(current_lang, cfg.target_lang, lang_cmd_cls):
				_append_chunk_item(chunk, lang_cmd_cls(cfg.target_lang))
				_append_chunk_item(chunk, seg.text)
				_append_chunk_item(chunk, lang_cmd_cls(current_lang))
			else:
				_append_chunk_item(chunk, seg.text)
		result.extend(chunk)

	return _compact_sequence(result, lang_cmd_cls)
