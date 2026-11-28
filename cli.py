# -*- coding: UTF-8 -*-
"""Standalone CLI to test and run the Number Language processor outside NVDA."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

_PLUGIN_ROOT = Path(__file__).resolve().parent / "addon" / "globalPlugins"
if str(_PLUGIN_ROOT) not in sys.path:
	sys.path.insert(0, str(_PLUGIN_ROOT))

from numberLanguage.numberProcessor import (  # noqa: E402
	ProcessorConfig,
	SYMBOL_LEVEL_ALL,
	SYMBOL_LEVEL_MOST,
	SYMBOL_LEVEL_NONE,
	SYMBOL_LEVEL_SOME,
	VALID_MODES,
	convert_text,
	segment_text,
)
from numberLanguage.separators import get_supported_languages  # noqa: E402

_SYMBOL_LEVEL_MAP: dict[str, int] = {
	"none": SYMBOL_LEVEL_NONE,
	"some": SYMBOL_LEVEL_SOME,
	"most": SYMBOL_LEVEL_MOST,
	"all": SYMBOL_LEVEL_ALL,
}


def _configure_utf8_stdio() -> None:
	for stream in (sys.stdout, sys.stderr):
		if hasattr(stream, "reconfigure"):
			try:
				stream.reconfigure(encoding="utf-8")
			except Exception:
				pass


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description="Convert numbers in multilingual text to words or segmented language spans.",
	)
	parser.add_argument(
		"text",
		nargs="*",
		help="Input text to process. If omitted and --file is not set, reads from stdin.",
	)
	parser.add_argument(
		"-l",
		"--lang",
		default="en",
		help="Target language code for numbers (default: en).",
	)
	parser.add_argument(
		"-m",
		"--mode",
		choices=VALID_MODES,
		default="hybrid",
		help="Processing mode: hybrid, num2words, or langChange (default: hybrid).",
	)
	parser.add_argument(
		"--max-digits",
		type=int,
		default=9,
		help="Maximum digits to read as a whole number before switching to digit-by-digit (default: 9).",
	)
	parser.add_argument(
		"--no-leading-zero",
		action="store_false",
		dest="leading_zero",
		help="Do not force digit-by-digit reading for numbers starting with 0.",
	)
	parser.add_argument(
		"--no-target-separators",
		action="store_false",
		dest="target_separators",
		help="Keep structural separators (dot, slash, etc.) as plain non-number segments.",
	)
	parser.add_argument(
		"--formal",
		action="store_false",
		dest="colloquial_style",
		help="Use formal number wording (keep 'and' in English and 'و' in Persian).",
	)
	parser.add_argument(
		"--symbol-level",
		choices=("none", "some", "most", "all"),
		default="all",
		help="NVDA punctuation/symbol level controlling dash/slash announcement (default: all).",
	)
	parser.add_argument(
		"-f",
		"--file",
		type=Path,
		help="Read input text from a UTF-8 file instead of command-line arguments.",
	)
	parser.add_argument(
		"--segments",
		action="store_true",
		help="Print detailed [NUM]/[TXT] segment breakdown instead of joined text.",
	)
	parser.add_argument(
		"--list-langs",
		action="store_true",
		help="List supported target language codes and exit.",
	)
	return parser


def main(argv: list[str] | None = None) -> int:
	_configure_utf8_stdio()
	parser = build_parser()
	args = parser.parse_args(argv)

	if args.list_langs:
		for code, label in get_supported_languages():
			print(f"{code:8s} {label}")
		return 0

	if args.file is not None:
		input_text = args.file.read_text(encoding="utf-8")
	elif args.text:
		input_text = " ".join(args.text)
	else:
		if hasattr(sys.stdin, "reconfigure"):
			try:
				sys.stdin.reconfigure(encoding="utf-8")
			except Exception:
				pass
		input_text = sys.stdin.read()

	cfg = ProcessorConfig(
		target_lang=args.lang,
		mode=args.mode,
		digit_by_digit_leading_zero=args.leading_zero,
		max_digits_for_whole_number=args.max_digits,
		announce_separators_in_target_lang=args.target_separators,
		colloquial_style=args.colloquial_style,
		symbol_level=_SYMBOL_LEVEL_MAP[args.symbol_level],
	)

	if args.segments:
		for seg in segment_text(input_text, cfg):
			tag = "NUM" if seg.is_number else "TXT"
			print(f"[{tag}] {seg.text!r}")
	else:
		print(convert_text(input_text, cfg))
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
