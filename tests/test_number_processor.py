# -*- coding: UTF-8 -*-
"""Unit tests for the pure-Python `numberProcessor` module."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

_PLUGIN_ROOT = Path(__file__).resolve().parent.parent / "addon" / "globalPlugins"
if str(_PLUGIN_ROOT) not in sys.path:
	sys.path.insert(0, str(_PLUGIN_ROOT))

from numberLanguage.numberProcessor import (  # noqa: E402
	ProcessorConfig,
	SYMBOL_LEVEL_ALL,
	SYMBOL_LEVEL_MOST,
	SYMBOL_LEVEL_NONE,
	SYMBOL_LEVEL_SOME,
	TextSegment,
	convert_single_digit,
	convert_text,
	normalize_digits,
	segment_text,
)


class TestMultilingualDigits(unittest.TestCase):
	def test_unicode_digit_normalization(self) -> None:
		self.assertEqual(normalize_digits("0123456789"), "0123456789")
		self.assertEqual(normalize_digits("۰۱۲۳۴۵۶۷۸۹"), "0123456789")
		self.assertEqual(normalize_digits("٠١٢٣٤٥٦٧٨٩"), "0123456789")
		self.assertEqual(normalize_digits("१२३"), "123")
		self.assertEqual(normalize_digits("๑๒๓"), "123")
		self.assertEqual(normalize_digits("１２３"), "123")
		self.assertEqual(normalize_digits("۱۲3"), "123")
		# Non-decimal numeric characters (superscripts, vulgar fractions) stay untouched.
		self.assertEqual(normalize_digits("m² ½"), "m² ½")

	def test_multilingual_conversion_to_target_languages(self) -> None:
		for sample in ("123", "۱۲۳", "١٢٣", "१२३", "๑๒๓", "１２３", "۱۲3"):
			self.assertEqual(
				convert_text(sample, ProcessorConfig(target_lang="en")),
				"one hundred twenty-three",
			)
		self.assertEqual(
			convert_text("123", ProcessorConfig(target_lang="fa")),
			"صدُ بیستُ سه",
		)
		self.assertEqual(
			convert_text("۱۲۳", ProcessorConfig(target_lang="ar")),
			"مائة و ثلاثة و عشرون",
		)
		self.assertEqual(
			convert_text("۱۲۳", ProcessorConfig(target_lang="de")),
			"einhundertdreiundzwanzig",
		)
		self.assertEqual(
			convert_text("۱۲۳", ProcessorConfig(target_lang="fr")),
			"cent vingt-trois",
		)


class TestColloquialAndFormalStyle(unittest.TestCase):
	def test_english_colloquial_vs_formal(self) -> None:
		colloq = ProcessorConfig(target_lang="en", colloquial_style=True)
		formal = ProcessorConfig(target_lang="en", colloquial_style=False)

		self.assertEqual(convert_text("1405", colloq), "one thousand four hundred five")
		self.assertEqual(convert_text("1405", formal), "one thousand four hundred and five")
		self.assertEqual(
			convert_text("123,456", colloq),
			"one hundred twenty-three thousand four hundred fifty-six",
		)
		self.assertEqual(
			convert_text("123,456", formal),
			"one hundred and twenty-three thousand four hundred and fifty-six",
		)

	def test_persian_colloquial_vs_formal(self) -> None:
		colloq = ProcessorConfig(target_lang="fa", colloquial_style=True)
		formal = ProcessorConfig(target_lang="fa", colloquial_style=False)

		self.assertEqual(convert_text("1234", colloq), "هزارُ دویستُ سیُ چهار")
		self.assertEqual(convert_text("1234", formal), "هزار و دویست و سی و چهار")
		self.assertEqual(convert_text("31", colloq), "سیُ یک")
		self.assertEqual(convert_text("31", formal), "سی و یک")


class TestThousandsSeparators(unittest.TestCase):
	def setUp(self) -> None:
		self.cfg = ProcessorConfig(target_lang="en", mode="hybrid")

	def test_grouped_thousands_are_merged(self) -> None:
		self.assertEqual(
			convert_text("1405", self.cfg),
			"one thousand four hundred five",
		)
		self.assertEqual(
			convert_text("123,456", self.cfg),
			"one hundred twenty-three thousand four hundred fifty-six",
		)
		self.assertEqual(
			convert_text("1,234,567", self.cfg),
			"one million two hundred thirty-four thousand five hundred sixty-seven",
		)
		self.assertEqual(
			convert_text("۱۲۳٬۴۵۶", self.cfg),
			"one hundred twenty-three thousand four hundred fifty-six",
		)
		self.assertEqual(
			convert_text("۱۰۰،۰۰۰", self.cfg),
			"one hundred thousand",
		)
		self.assertEqual(
			convert_text("-1,234,567.89", self.cfg),
			"minus one million two hundred thirty-four thousand five hundred sixty-seven point eight nine",
		)

	def test_non_thousands_commas_stay_separate(self) -> None:
		self.assertEqual(convert_text("1,2,3", self.cfg), "one,two,three")
		self.assertEqual(convert_text("12,34", self.cfg), "twelve,thirty-four")
		self.assertEqual(
			convert_text("1234,567", self.cfg),
			"one thousand two hundred thirty-four,five hundred sixty-seven",
		)
		self.assertEqual(
			convert_text("123,4567", self.cfg),
			"one hundred twenty-three,four thousand five hundred sixty-seven",
		)
		self.assertEqual(
			convert_text("123, 456", self.cfg),
			"one hundred twenty-three, four hundred fifty-six",
		)
		self.assertEqual(
			convert_text("123,456,78", self.cfg),
			"one hundred twenty-three,four hundred fifty-six,seventy-eight",
		)


class TestDecimals(unittest.TestCase):
	def setUp(self) -> None:
		self.cfg = ProcessorConfig(target_lang="en", mode="hybrid")

	def test_standard_and_persian_decimals(self) -> None:
		self.assertEqual(convert_text("3.14", self.cfg), "three point one four")
		self.assertEqual(convert_text("0.05", self.cfg), "zero point zero five")
		self.assertEqual(convert_text("3.10", self.cfg), "three point one zero")
		self.assertEqual(convert_text("۳٫۱۴", self.cfg), "three point one four")
		self.assertEqual(convert_text("-0.25", self.cfg), "minus zero point two five")
		self.assertEqual(convert_text(".5", self.cfg), "zero point five")
		self.assertEqual(convert_text("-.5", self.cfg), "minus zero point five")
		self.assertEqual(
			convert_text("۳٫۱۴", ProcessorConfig(target_lang="fa")),
			"سه ممیز یک چهار",
		)

	def test_non_decimal_dots_not_corrupted(self) -> None:
		self.assertEqual(convert_text("foo.5", self.cfg), "foo.five")
		self.assertEqual(convert_text("..5", self.cfg), "..five")
		self.assertEqual(convert_text("تعداد ۳.", self.cfg), "تعداد three.")
		# Sentence-ending period after a number stays attached to the number segment so NVDA
		# recognizes `. sentence ending` instead of dropping the period at symbol level none.
		self.assertEqual(
			segment_text("تعداد 5. سلام", self.cfg),
			[
				TextSegment("تعداد ", is_number=False),
				TextSegment("five.", is_number=True),
				TextSegment(" سلام", is_number=False),
			],
		)
		self.assertEqual(
			segment_text("5. 10", self.cfg),
			[
				TextSegment("five.", is_number=True),
				TextSegment(" ", is_number=False),
				TextSegment("Ten", is_number=True),
			],
		)
		self.assertEqual(
			segment_text("سلام. 5", self.cfg),
			[
				TextSegment("سلام. ", is_number=False),
				TextSegment("Five", is_number=True),
			],
		)


class TestStructuredNumbers(unittest.TestCase):
	def setUp(self) -> None:
		self.cfg = ProcessorConfig(target_lang="en", mode="hybrid", symbol_level=SYMBOL_LEVEL_ALL)

	def test_ipv4_and_ports_and_cidr(self) -> None:
		self.assertEqual(
			convert_text("192.168.1.1", self.cfg),
			"one hundred ninety-two dot one hundred sixty-eight dot one dot one",
		)
		self.assertEqual(
			convert_text("10.0.0.1:8080", self.cfg),
			"ten dot zero dot zero dot one colon eight thousand eighty",
		)
		self.assertEqual(
			convert_text("192.168.1.0/24", self.cfg),
			"one hundred ninety-two dot one hundred sixty-eight dot one dot zero slash twenty-four",
		)
		self.assertEqual(
			convert_text("۱۹۲.۱۶۸.۱.۱", self.cfg),
			"one hundred ninety-two dot one hundred sixty-eight dot one dot one",
		)
		self.assertEqual(
			convert_text("999.888.777.666", self.cfg),
			"nine hundred ninety-nine dot eight hundred eighty-eight dot seven hundred seventy-seven dot six hundred sixty-six",
		)

	def test_versions(self) -> None:
		self.assertEqual(convert_text("3.11.5", self.cfg), "three dot eleven dot five")
		self.assertEqual(convert_text("2026.3.1", self.cfg), "two thousand twenty-six dot three dot one")
		self.assertEqual(convert_text("v2.4.1", self.cfg), "v two dot four dot one")
		self.assertEqual(convert_text("1.2.3.4.5", self.cfg), "one dot two dot three dot four dot five")

	def test_dates_and_times(self) -> None:
		self.assertEqual(
			convert_text("1405/09/07", self.cfg),
			"one thousand four hundred five slash zero nine slash zero seven",
		)
		self.assertEqual(
			convert_text("2026-11-28", self.cfg),
			"two thousand twenty-six dash eleven dash twenty-eight",
		)
		self.assertEqual(
			convert_text("28/11/2026", self.cfg),
			"twenty-eight slash eleven slash two thousand twenty-six",
		)
		self.assertEqual(convert_text("00:23", self.cfg), "zero colon twenty-three")
		self.assertEqual(convert_text("08:05", self.cfg), "eight colon zero five")
		self.assertEqual(convert_text("14:30", self.cfg), "fourteen colon thirty")
		self.assertEqual(convert_text("08:05:12", self.cfg), "eight colon zero five colon twelve")
		# Invalid clock minute (>59) falls back to two plain numbers separated by colon.
		self.assertEqual(convert_text("14:75", self.cfg), "fourteen:seventy-five")

	def test_symbol_level_controls_dash_and_slash(self) -> None:
		none_cfg = ProcessorConfig(target_lang="en", mode="hybrid", symbol_level=SYMBOL_LEVEL_NONE)
		some_cfg = ProcessorConfig(target_lang="en", mode="hybrid", symbol_level=SYMBOL_LEVEL_SOME)
		most_cfg = ProcessorConfig(target_lang="en", mode="hybrid", symbol_level=SYMBOL_LEVEL_MOST)

		# At NONE: dash & slash are omitted; dot, point, colon, minus stay spoken.
		self.assertEqual(convert_text("10-20", none_cfg), "ten twenty")
		self.assertEqual(convert_text("2026-11-28", none_cfg), "two thousand twenty-six eleven twenty-eight")
		self.assertEqual(convert_text("1405/09/07", none_cfg), "one thousand four hundred five zero nine zero seven")
		self.assertEqual(convert_text("00:23", none_cfg), "zero colon twenty-three")
		self.assertEqual(convert_text("3.14", none_cfg), "three point one four")
		self.assertEqual(
			convert_text("192.168.1.1", none_cfg),
			"one hundred ninety-two dot one hundred sixty-eight dot one dot one",
		)
		self.assertEqual(convert_text("-5", none_cfg), "minus five")

		# At SOME: slash is spoken, dash is still omitted.
		self.assertEqual(
			convert_text("1405/09/07", some_cfg),
			"one thousand four hundred five slash zero nine slash zero seven",
		)
		self.assertEqual(convert_text("10-20", some_cfg), "ten twenty")

		# At MOST: both slash and dash are spoken.
		self.assertEqual(convert_text("10-20", most_cfg), "ten dash twenty")
		self.assertEqual(
			convert_text("2026-11-28", most_cfg),
			"two thousand twenty-six dash eleven dash twenty-eight",
		)

		# Custom per-symbol levels (mirroring NVDA Punctuation/symbol pronunciation overrides):
		# e.g., user lowers '-' to NONE, raises ':' to MOST, and raises '+' to SOME.
		custom_cfg = ProcessorConfig(
			target_lang="en",
			mode="hybrid",
			symbol_level=SYMBOL_LEVEL_NONE,
			separator_min_levels={
				"dash": SYMBOL_LEVEL_NONE,
				"colon": SYMBOL_LEVEL_MOST,
				"plus": SYMBOL_LEVEL_SOME,
			},
		)
		self.assertEqual(convert_text("10-20", custom_cfg), "ten dash twenty")
		self.assertEqual(convert_text("00:23", custom_cfg), "zero twenty-three")
		self.assertEqual(convert_text("+5", custom_cfg), "five")

	def test_phones_cards_leading_zeros_and_long_numbers(self) -> None:
		self.assertEqual(
			convert_text("09123456789", self.cfg),
			"zero nine one two three four five six seven eight nine",
		)
		self.assertEqual(convert_text("0045", self.cfg), "zero zero four five")
		self.assertEqual(
			convert_text("021-88776655", self.cfg),
			"zero two one dash eight eight seven seven six six five five",
		)
		self.assertEqual(
			convert_text("+98-912-345-6789", self.cfg),
			"plus nine eight dash nine one two dash three four five dash six seven eight nine",
		)
		self.assertEqual(
			convert_text("6037-9971-1234-5678", self.cfg),
			"six zero three seven dash nine nine seven one dash one two three four dash five six seven eight",
		)
		# 9 digits -> whole number; 10 digits -> digit by digit
		self.assertEqual(
			convert_text("123456789", self.cfg),
			"one hundred twenty-three million four hundred fifty-six thousand seven hundred eighty-nine",
		)
		self.assertEqual(
			convert_text("1234567890", self.cfg),
			"one two three four five six seven eight nine zero",
		)
		# Toggling leading zero and max_digits options
		cfg_custom = ProcessorConfig(
			target_lang="en",
			digit_by_digit_leading_zero=False,
			max_digits_for_whole_number=4,
		)
		self.assertEqual(convert_text("0045", cfg_custom), "forty-five")
		self.assertEqual(convert_text("12345", cfg_custom), "one two three four five")

	def test_negatives_ranges_identifiers_and_hex(self) -> None:
		self.assertEqual(convert_text("-5", self.cfg), "minus five")
		self.assertEqual(convert_text("(-42)", self.cfg), "(minus forty-two)")
		self.assertEqual(convert_text("10-20", self.cfg), "ten dash twenty")
		self.assertEqual(convert_text("۱۰–۲۰", self.cfg), "ten dash twenty")
		self.assertEqual(convert_text("1.5-2.5", self.cfg), "one point five dash two point five")
		self.assertEqual(convert_text("UTF-8", self.cfg), "UTF-eight")
		self.assertEqual(convert_text("5 - 3", self.cfg), "five - three")
		self.assertEqual(convert_text("1-2-3", self.cfg), "one-two-three")
		self.assertEqual(convert_text("0x1A2F", self.cfg), "0x1A2F")
		self.assertEqual(convert_text("0XFF", self.cfg), "0XFF")

	def test_ordinals(self) -> None:
		self.assertEqual(convert_text("1st", self.cfg), "first")
		self.assertEqual(convert_text("2nd", self.cfg), "second")
		self.assertEqual(convert_text("3rd", self.cfg), "third")
		self.assertEqual(convert_text("4th", self.cfg), "fourth")
		self.assertEqual(convert_text("11th", self.cfg), "eleventh")
		self.assertEqual(convert_text("12th", self.cfg), "twelfth")
		self.assertEqual(convert_text("13th", self.cfg), "thirteenth")
		self.assertEqual(convert_text("21st", self.cfg), "twenty-first")
		self.assertEqual(convert_text("22nd", self.cfg), "twenty-second")
		self.assertEqual(convert_text("23rd", self.cfg), "twenty-third")
		self.assertEqual(convert_text("100th", self.cfg), "one hundredth")
		self.assertEqual(convert_text("1,000th", self.cfg), "one thousandth")
		self.assertEqual(convert_text("2ND", self.cfg), "second")
		self.assertEqual(convert_text("Audio Box2nd (1)", self.cfg), "Audio Box second (one)")
		self.assertEqual(convert_text("Audio Box3rd (1)", self.cfg), "Audio Box third (one)")
		self.assertEqual(convert_text("رتبه 1st و 2nd", self.cfg), "رتبه first و second")
		# Persian target language
		fa_cfg = ProcessorConfig(target_lang="fa", mode="hybrid")
		self.assertEqual(convert_text("1st 2nd 3rd 21st", fa_cfg), "یکم دوم سوم بیستُ یکم")
		# langChange mode keeps ordinal token intact for synth
		lc_cfg = ProcessorConfig(target_lang="en", mode="langChange")
		self.assertEqual(segment_text("رتبه 1st", lc_cfg), [TextSegment("رتبه ", False), TextSegment("1st", True)])
		# Non-ordinals / word boundaries / invalid suffix pairings must not falsely turn into ordinals
		self.assertEqual(convert_text("1step", self.cfg), "one step")
		self.assertEqual(convert_text("4st", self.cfg), "four st")


class TestSpacingSegmentsAndModes(unittest.TestCase):
	def test_glued_persian_text_and_punctuation_spacing(self) -> None:
		cfg = ProcessorConfig(target_lang="en", mode="hybrid")
		self.assertEqual(
			convert_text("قیمت123,456تومان", cfg),
			"قیمت one hundred twenty-three thousand four hundred fifty-six تومان",
		)
		self.assertEqual(
			convert_text("قیمت 123 تومان", cfg),
			"قیمت one hundred twenty-three تومان",
		)
		self.assertEqual(convert_text("(50)", cfg), "(fifty)")
		self.assertEqual(convert_text("۵۰٪", cfg), "fifty٪")

	def test_announce_separators_false_splits_segments(self) -> None:
		cfg = ProcessorConfig(
			target_lang="en",
			mode="hybrid",
			announce_separators_in_target_lang=False,
		)
		segs = segment_text("192.168.1.1", cfg)
		self.assertEqual(
			segs,
			[
				TextSegment("one hundred ninety-two", is_number=True),
				TextSegment(".", is_number=False),
				TextSegment("one hundred sixty-eight", is_number=True),
				TextSegment(".", is_number=False),
				TextSegment("one", is_number=True),
				TextSegment(".", is_number=False),
				TextSegment("one", is_number=True),
			],
		)

	def test_lang_change_mode(self) -> None:
		cfg = ProcessorConfig(target_lang="en", mode="langChange")
		self.assertEqual(
			segment_text("قیمت ۱۲۳٬۴۵۶ تومان", cfg),
			[
				TextSegment("قیمت ", is_number=False),
				TextSegment("123456", is_number=True),
				TextSegment(" تومان", is_number=False),
			],
		)
		self.assertEqual(
			segment_text("شماره 09123456789 است", cfg),
			[
				TextSegment("شماره ", is_number=False),
				TextSegment("0 9 1 2 3 4 5 6 7 8 9", is_number=True),
				TextSegment(" است", is_number=False),
			],
		)
		self.assertEqual(
			segment_text("نسخه ۳.۱۰", cfg),
			[
				TextSegment("نسخه ", is_number=False),
				TextSegment("3.10", is_number=True),
			],
		)
		self.assertEqual(convert_single_digit("۵", cfg), "5")


if __name__ == "__main__":
	unittest.main()
