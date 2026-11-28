# -*- coding: UTF-8 -*-
"""NVDA Settings panel for the Number Language add-on."""

from __future__ import annotations

import addonHandler
import gui
from gui import guiHelper, nvdaControls
from gui.settingsDialogs import SettingsPanel
import wx

from .configSpec import get_section, parse_quick_cycle_languages
from .separators import get_supported_languages, normalize_lang_code

try:
	addonHandler.initTranslation()
except Exception:
	pass


class NumberLanguageSettingsPanel(SettingsPanel):
	"""Settings panel integrated into NVDA's Settings dialog."""

	# Translators: Title of the Number Language settings category.
	title = _("Number Language")

	def makeSettings(self, settingsSizer: wx.BoxSizer) -> None:
		sect = get_section()
		helper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)

		# Translators: Checkbox to enable or disable custom number language announcements.
		self.enabledCheckBox = helper.addItem(
			wx.CheckBox(self, label=_("&Enable custom number language")),
		)
		self.enabledCheckBox.SetValue(bool(sect["enabled"]))

		self._languages = get_supported_languages()
		lang_labels = [label for _, label in self._languages]
		# Translators: Choice label for the target language used to speak numbers.
		self.languageChoice = helper.addLabeledControl(
			_("Number &language:"),
			wx.Choice,
			choices=lang_labels,
		)
		cur_lang = normalize_lang_code(sect["targetLanguage"]).lower()
		selected_lang_idx = 0
		for idx, (code, _label) in enumerate(self._languages):
			if code.lower() == cur_lang:
				selected_lang_idx = idx
				break
		if lang_labels:
			self.languageChoice.SetSelection(selected_lang_idx)

		self._modes: list[tuple[str, str]] = [
			# Translators: Announcement mode that converts numbers to words and switches synth language.
			("hybrid", _("Convert to words + switch synth language (Recommended)")),
			# Translators: Announcement mode that only converts numbers to words via num2words.
			("num2words", _("Convert to words only (num2words)")),
			# Translators: Announcement mode that only switches synth language via LangChangeCommand.
			("langChange", _("Switch synth language only (LangChangeCommand)")),
		]
		# Translators: Choice label for how numbers are announced.
		self.modeChoice = helper.addLabeledControl(
			_("Announcement &mode:"),
			wx.Choice,
			choices=[label for _, label in self._modes],
		)
		cur_mode = sect["mode"]
		selected_mode_idx = 0
		for idx, (mode_key, _label) in enumerate(self._modes):
			if mode_key == cur_mode:
				selected_mode_idx = idx
				break
		self.modeChoice.SetSelection(selected_mode_idx)

		# Translators: Checkbox to apply number language when navigating character by character.
		self.charModeCheckBox = helper.addItem(
			wx.CheckBox(
				self,
				label=_("Apply when navigating &character by character (single digits)"),
			),
		)
		self.charModeCheckBox.SetValue(bool(sect["processCharacterMode"]))

		# Translators: Checkbox to read numbers starting with 0 digit by digit.
		self.leadingZeroCheckBox = helper.addItem(
			wx.CheckBox(
				self,
				label=_("Read numbers starting with &zero digit by digit (e.g. phone numbers)"),
			),
		)
		self.leadingZeroCheckBox.SetValue(bool(sect["digitByDigitLeadingZero"]))

		# Translators: Spin control label for maximum digits read as one whole number.
		self.maxDigitsSpin = helper.addLabeledControl(
			_("&Maximum digits to read as a whole number:"),
			nvdaControls.SelectOnFocusSpinCtrl,
			min=1,
			max=30,
			initial=int(sect["maxDigitsForWholeNumber"]),
		)

		# Translators: Checkbox to announce separators like dot and slash in target language.
		self.separatorsCheckBox = helper.addItem(
			wx.CheckBox(
				self,
				label=_("Announce &separators between numbers in target language (dot, slash, etc.)"),
			),
		)
		self.separatorsCheckBox.SetValue(bool(sect["announceSeparatorsInTargetLang"]))

		# Translators: Checkbox to use natural/colloquial number phrasing (omit 'and' in English, colloquial 'ُ' in Persian).
		self.colloquialCheckBox = helper.addItem(
			wx.CheckBox(
				self,
				label=_("Use &natural/colloquial number style (omit 'and' in English, colloquial 'ُ' in Persian)"),
			),
		)
		self.colloquialCheckBox.SetValue(bool(sect["colloquialStyle"]))

		# Translators: Text box for quick-cycle target language codes.
		self.quickCycleEdit = helper.addLabeledControl(
			_("&Quick-cycle languages (comma-separated codes, e.g. en,fa,ar):"),
			wx.TextCtrl,
			value=str(sect["quickCycleLanguages"]),
		)

	def onSave(self) -> None:
		sect = get_section()
		sect["enabled"] = self.enabledCheckBox.GetValue()

		lang_idx = self.languageChoice.GetSelection()
		if 0 <= lang_idx < len(self._languages):
			sect["targetLanguage"] = self._languages[lang_idx][0]

		mode_idx = self.modeChoice.GetSelection()
		if 0 <= mode_idx < len(self._modes):
			sect["mode"] = self._modes[mode_idx][0]

		sect["processCharacterMode"] = self.charModeCheckBox.GetValue()
		sect["digitByDigitLeadingZero"] = self.leadingZeroCheckBox.GetValue()
		sect["maxDigitsForWholeNumber"] = self.maxDigitsSpin.GetValue()
		sect["announceSeparatorsInTargetLang"] = self.separatorsCheckBox.GetValue()
		sect["colloquialStyle"] = self.colloquialCheckBox.GetValue()

		parsed_cycle = parse_quick_cycle_languages(self.quickCycleEdit.GetValue())
		sect["quickCycleLanguages"] = ",".join(parsed_cycle)
