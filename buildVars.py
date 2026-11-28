# Build customizations
# Change this file instead of sconstruct or manifest files, whenever possible.

from site_scons.site_tools.NVDATool.typings import AddonInfo, BrailleTables, SymbolDictionaries, SpeechDictionaries
from site_scons.site_tools.NVDATool.utils import _

addon_info = AddonInfo(
	addon_name="numberLanguage",
	# Translators: Summary/title for this add-on
	addon_summary=_("Number Language"),
	# Translators: Long description to be shown for this add-on on add-on information from add-on store
	addon_description=_(
		"""Announces numbers in any script using your chosen language by converting numbers to words and/or switching synthesizer language, with smart handling for decimals, thousands separators, IPs, versions, dates, times, ordinals, and phone numbers."""
	),
	addon_version="1.0.0",
	# Translators: what's new content for the add-on version to be shown in the add-on store
	addon_changelog=_(
		"""Initial release:
- Supports digits from any Unicode script (Latin, Persian, Arabic-Indic, Devanagari, Thai, Fullwidth, etc.).
- Three announcement modes: Hybrid (words + LangChangeCommand), words only, or LangChangeCommand only.
- Smart handling of thousands separators, decimals, IPv4 addresses, versions, dates, times, ordinals, phone numbers, and leading zeros.
- Optional natural/colloquial phrasing and automatic sync with NVDA's symbol level and Punctuation/symbol pronunciation settings.
- NVDA settings panel and quick keyboard shortcuts."""
	),
	addon_author="Mohammadhosein Ghezelsofla <mohammadhosein.ghezelsofla@gmail.com>",
	addon_url="https://github.com/mohammadhoseinGhezelsofla/nvda-number-language",
	addon_sourceURL="https://github.com/mohammadhoseinGhezelsofla/nvda-number-language",
	addon_docFileName="readme.html",
	addon_minimumNVDAVersion="2024.1.0",
	addon_lastTestedNVDAVersion="2026.3.1",
	addon_updateChannel=None,
	addon_license="GPL v2",
	addon_licenseURL="https://www.gnu.org/licenses/gpl-2.0.html",
)

pythonSources: list[str] = ["addon/globalPlugins/numberLanguage/*.py"]

i18nSources: list[str] = pythonSources + ["buildVars.py"]

excludedFiles: list[str] = [
	"**/__pycache__/**",
	"**/*.pyc",
	"**/*.pyo",
]

baseLanguage: str = "en"

markdownExtensions: list[str] = []

brailleTables: BrailleTables = {}
symbolDictionaries: SymbolDictionaries = {}
speechDictionaries: SpeechDictionaries = {}
