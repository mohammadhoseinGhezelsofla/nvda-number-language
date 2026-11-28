# -*- coding: UTF-8 -*-
"""Global plugin for announcing numbers in a user-selected language."""

from __future__ import annotations

try:
	import addonHandler
	import globalPluginHandler
except ImportError:  # Standalone CLI / unit tests outside NVDA
	_IN_NVDA = False
else:
	_IN_NVDA = True

if _IN_NVDA:
	import gui
	from logHandler import log
	import scriptHandler
	import speech.extensions
	import ui
	import wx

	from .configSpec import (
		get_processor_config,
		get_section,
		parse_quick_cycle_languages,
		register_config_spec,
	)
	from .separators import get_language_label, normalize_lang_code
	from .settingsPanel import NumberLanguageSettingsPanel
	from .speechFilter import filter_speech_sequence

	try:
		addonHandler.initTranslation()
	except Exception:
		pass

	register_config_spec()

	class GlobalPlugin(globalPluginHandler.GlobalPlugin):
		"""NVDA global plugin hooking `filter_speechSequence` to customize number language."""

		# Translators: Input gesture category for Number Language scripts.
		scriptCategory = _("Number Language")

		def __init__(self) -> None:
			super().__init__()
			speech.extensions.filter_speechSequence.register(self._onFilterSpeechSequence)
			if NumberLanguageSettingsPanel not in gui.settingsDialogs.NVDASettingsDialog.categoryClasses:
				gui.settingsDialogs.NVDASettingsDialog.categoryClasses.append(NumberLanguageSettingsPanel)

		def terminate(self) -> None:
			try:
				speech.extensions.filter_speechSequence.unregister(self._onFilterSpeechSequence)
			except Exception:
				log.debug("Failed to unregister filter_speechSequence", exc_info=True)
			try:
				gui.settingsDialogs.NVDASettingsDialog.categoryClasses.remove(NumberLanguageSettingsPanel)
			except ValueError:
				pass
			super().terminate()

		def _onFilterSpeechSequence(self, speechSequence):
			try:
				sect = get_section()
				enabled = bool(sect["enabled"])
				if not enabled:
					return speechSequence
				cfg = get_processor_config()
				process_char_mode = bool(sect["processCharacterMode"])
				return filter_speech_sequence(
					speechSequence,
					cfg,
					enabled=enabled,
					process_character_mode=process_char_mode,
				)
			except Exception:
				log.exception("Error in Number Language speech filter")
				return speechSequence

		@scriptHandler.script(
			# Translators: Script description for toggling Number Language on/off.
			description=_("Toggle custom number language on or off"),
			gesture="kb:NVDA+shift+n",
			speakOnDemand=True,
		)
		def script_toggleEnabled(self, gesture) -> None:
			sect = get_section()
			new_state = not bool(sect["enabled"])
			sect["enabled"] = new_state
			if new_state:
				# Translators: Spoken feedback when Number Language is enabled.
				ui.message(_("Number language enabled"))
			else:
				# Translators: Spoken feedback when Number Language is disabled.
				ui.message(_("Number language disabled"))

		@scriptHandler.script(
			# Translators: Script description for cycling the target language for numbers.
			description=_("Cycle target language for numbers"),
			gesture="kb:NVDA+control+shift+n",
			speakOnDemand=True,
		)
		def script_cycleLanguage(self, gesture) -> None:
			sect = get_section()
			cycle_list = parse_quick_cycle_languages(str(sect["quickCycleLanguages"]))
			cur_lang = normalize_lang_code(str(sect["targetLanguage"])).lower()
			next_lang = cycle_list[0]
			for idx, code in enumerate(cycle_list):
				if code.lower() == cur_lang:
					next_lang = cycle_list[(idx + 1) % len(cycle_list)]
					break
			sect["targetLanguage"] = next_lang
			label = get_language_label(next_lang)
			# Translators: Spoken feedback when cycling the number target language.
			ui.message(_("Number language: {language}").format(language=label))

		@scriptHandler.script(
			# Translators: Script description for cycling the number announcement mode.
			description=_("Cycle number announcement mode"),
			gesture="kb:NVDA+alt+shift+n",
			speakOnDemand=True,
		)
		def script_cycleMode(self, gesture) -> None:
			sect = get_section()
			modes: list[tuple[str, str]] = [
				# Translators: Short spoken name for hybrid mode.
				("hybrid", _("Convert to words + switch synth language")),
				# Translators: Short spoken name for num2words mode.
				("num2words", _("Convert to words only")),
				# Translators: Short spoken name for LangChangeCommand mode.
				("langChange", _("Switch synth language only")),
			]
			cur_mode = str(sect["mode"])
			next_idx = 0
			for idx, (mode_key, _label) in enumerate(modes):
				if mode_key == cur_mode:
					next_idx = (idx + 1) % len(modes)
					break
			next_key, next_label = modes[next_idx]
			sect["mode"] = next_key
			# Translators: Spoken feedback when cycling the number announcement mode.
			ui.message(_("Number mode: {mode}").format(mode=next_label))

		@scriptHandler.script(
			# Translators: Script description for opening Number Language settings.
			description=_("Open Number Language settings"),
			speakOnDemand=True,
		)
		def script_openSettings(self, gesture) -> None:
			wx.CallAfter(
				gui.mainFrame.popupSettingsDialog,
				gui.settingsDialogs.NVDASettingsDialog,
				NumberLanguageSettingsPanel,
			)
