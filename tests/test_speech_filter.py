# -*- coding: UTF-8 -*-
"""Unit tests for the `speechFilter` module using lightweight NVDA command stubs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
import unittest

_PLUGIN_ROOT = Path(__file__).resolve().parent.parent / "addon" / "globalPlugins"
if str(_PLUGIN_ROOT) not in sys.path:
	sys.path.insert(0, str(_PLUGIN_ROOT))

from numberLanguage.numberProcessor import ProcessorConfig  # noqa: E402
from numberLanguage.speechFilter import filter_speech_sequence  # noqa: E402


@dataclass(eq=True)
class FakeLangChangeCommand:
	lang: str | None


@dataclass(eq=True)
class FakeCharacterModeCommand:
	state: bool


@dataclass(eq=True)
class FakeBreakCommand:
	time: int


class TestSpeechFilter(unittest.TestCase):
	def _filter(self, seq, cfg: ProcessorConfig, *, enabled: bool = True, process_char_mode: bool = True):
		return filter_speech_sequence(
			seq,
			cfg,
			enabled=enabled,
			process_character_mode=process_char_mode,
			lang_cmd_cls=FakeLangChangeCommand,
			char_mode_cmd_cls=FakeCharacterModeCommand,
		)

	def test_disabled_passthrough(self) -> None:
		seq = ["قیمت ۱۲۳٬۴۵۶ تومان", FakeBreakCommand(100)]
		cfg = ProcessorConfig(target_lang="en", mode="hybrid")
		self.assertIs(self._filter(seq, cfg, enabled=False), seq)

	def test_preserves_other_commands_and_restores_default_language(self) -> None:
		cfg = ProcessorConfig(target_lang="en", mode="hybrid")
		seq = ["تعداد ", FakeBreakCommand(50), "42 است"]
		out = self._filter(seq, cfg)
		self.assertEqual(
			out,
			[
				"تعداد ",
				FakeBreakCommand(50),
				FakeLangChangeCommand("en"),
				"forty-two",
				FakeLangChangeCommand(None),
				" است",
			],
		)

	def test_restores_non_default_active_language(self) -> None:
		cfg = ProcessorConfig(target_lang="en", mode="hybrid")
		seq = [FakeLangChangeCommand("fa"), "نسخه 2026.3.1 آماده است"]
		out = self._filter(seq, cfg)
		self.assertEqual(
			out,
			[
				FakeLangChangeCommand("fa"),
				"نسخه ",
				FakeLangChangeCommand("en"),
				"two thousand twenty-six dot three dot one",
				FakeLangChangeCommand("fa"),
				" آماده است",
			],
		)

	def test_skips_redundant_lang_switch_when_already_in_target_lang(self) -> None:
		cfg = ProcessorConfig(target_lang="en", mode="hybrid")
		seq = [FakeLangChangeCommand("en"), "Page 42"]
		out = self._filter(seq, cfg)
		self.assertEqual(out, [FakeLangChangeCommand("en"), "Page forty-two"])

	def test_num2words_mode_never_emits_lang_change(self) -> None:
		cfg = ProcessorConfig(target_lang="en", mode="num2words")
		seq = ["شماره ۱۲۳", FakeBreakCommand(20)]
		out = self._filter(seq, cfg)
		self.assertEqual(out, ["شماره one hundred twenty-three", FakeBreakCommand(20)])

	def test_character_mode_num2words_and_hybrid_disable_char_mode_around_word(self) -> None:
		seq = [FakeCharacterModeCommand(True), FakeLangChangeCommand("fa"), "۵", FakeCharacterModeCommand(False)]

		out_hybrid = self._filter(seq, ProcessorConfig(target_lang="en", mode="hybrid"), process_char_mode=True)
		self.assertEqual(
			out_hybrid,
			[
				FakeCharacterModeCommand(True),
				FakeLangChangeCommand("fa"),
				FakeCharacterModeCommand(False),
				FakeLangChangeCommand("en"),
				"five",
				FakeLangChangeCommand("fa"),
				FakeCharacterModeCommand(True),
				FakeCharacterModeCommand(False),
			],
		)

		out_num2words = self._filter(
			[FakeCharacterModeCommand(True), "۵", FakeCharacterModeCommand(False)],
			ProcessorConfig(target_lang="en", mode="num2words"),
			process_char_mode=True,
		)
		self.assertEqual(
			out_num2words,
			[
				FakeCharacterModeCommand(True),
				FakeCharacterModeCommand(False),
				"five",
				FakeCharacterModeCommand(True),
				FakeCharacterModeCommand(False),
			],
		)

	def test_character_mode_lang_change_keeps_char_mode_active(self) -> None:
		seq = [FakeCharacterModeCommand(True), FakeLangChangeCommand("fa"), "۵", FakeCharacterModeCommand(False)]
		out = self._filter(seq, ProcessorConfig(target_lang="en", mode="langChange"), process_char_mode=True)
		self.assertEqual(
			out,
			[
				FakeCharacterModeCommand(True),
				FakeLangChangeCommand("en"),
				"5",
				FakeLangChangeCommand("fa"),
				FakeCharacterModeCommand(False),
			],
		)

	def test_character_mode_disabled_leaves_single_digits_untouched(self) -> None:
		seq = [FakeCharacterModeCommand(True), "۵", FakeCharacterModeCommand(False)]
		out = self._filter(seq, ProcessorConfig(target_lang="en", mode="hybrid"), process_char_mode=False)
		self.assertEqual(out, seq)

	def test_compacts_adjacent_lang_commands_between_mixed_chunks(self) -> None:
		cfg = ProcessorConfig(target_lang="en", mode="langChange")
		seq = [FakeLangChangeCommand("fa"), "کد 123", FakeLangChangeCommand("en"), "test"]
		out = self._filter(seq, cfg)
		self.assertEqual(
			out,
			[
				FakeLangChangeCommand("fa"),
				"کد ",
				FakeLangChangeCommand("en"),
				"123",
				"test",
			],
		)

	def test_preserves_sentence_period_pause_before_and_after_numbers(self) -> None:
		cfg = ProcessorConfig(target_lang="en", mode="hybrid")

		# Period after a number stays attached to the number segment (no artificial BreakCommand)
		out_after = self._filter(["تعداد 5. سلام"], cfg)
		self.assertEqual(
			out_after,
			[
				"تعداد ",
				FakeLangChangeCommand("en"),
				"five.",
				FakeLangChangeCommand(None),
				" سلام",
			],
		)

		# Period before space and a number capitalizes the first letter so eSpeak NG pauses natively
		out_before = self._filter(["سلام. 5"], cfg)
		self.assertEqual(
			out_before,
			[
				"سلام. ",
				FakeLangChangeCommand("en"),
				"Five",
				FakeLangChangeCommand(None),
			],
		)

		# Period at the very end of utterance
		out_end = self._filter(["تعداد 5."], cfg)
		self.assertEqual(
			out_end,
			[
				"تعداد ",
				FakeLangChangeCommand("en"),
				"five.",
				FakeLangChangeCommand(None),
			],
		)

		# Ellipsis before a number does not capitalize
		out_ellipsis = self._filter(["سلام... 5"], cfg)
		self.assertEqual(
			out_ellipsis,
			[
				"سلام... ",
				FakeLangChangeCommand("en"),
				"five",
				FakeLangChangeCommand(None),
			],
		)


if __name__ == "__main__":
	unittest.main()
