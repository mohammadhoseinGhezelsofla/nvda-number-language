# -*- coding: UTF-8 -*-
"""Build script to compile translations, validate manifest, and package `.nvda-addon`."""

from __future__ import annotations

import ast
from configparser import ConfigParser
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zipfile

ROOT_DIR = Path(__file__).resolve().parent
ADDON_DIR = ROOT_DIR / "addon"
PLUGIN_DIR = ADDON_DIR / "globalPlugins" / "numberLanguage"
LIB_DIR = PLUGIN_DIR / "lib"
DIST_DIR = ROOT_DIR / "dist"

_API_VERSION_RE = re.compile(r"^(0|\d{4})\.(\d)(?:\.(\d))?$")
_EXCLUDED_DIR_NAMES = {"__pycache__", ".git", ".pytest_cache"}
_EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
_EXCLUDED_FILENAMES = {".DS_Store", "Thumbs.db"}


def ensure_vendored_num2words() -> None:
	"""Install pure-Python `num2words` into `lib/` if not already present."""
	if (LIB_DIR / "num2words" / "__init__.py").is_file():
		return
	LIB_DIR.mkdir(parents=True, exist_ok=True)
	subprocess.check_call(
		[
			sys.executable,
			"-m",
			"pip",
			"install",
			"--no-deps",
			"--target",
			str(LIB_DIR),
			"num2words",
		],
	)
	for dist_info in LIB_DIR.glob("*.dist-info"):
		for license_name in ("COPYING", "LICENSE", "LICENSE.txt"):
			candidate = dist_info / license_name
			if candidate.is_file():
				shutil.copy2(candidate, LIB_DIR / "NUM2WORDS_LICENSE.txt")
				break
		shutil.rmtree(dist_info, ignore_errors=True)
	shutil.rmtree(LIB_DIR / "bin", ignore_errors=True)


def _unquote_po_fragment(fragment: str) -> str:
	return ast.literal_eval(fragment)


def compile_po_to_mo(po_path: Path, mo_path: Path) -> None:
	"""Compile a UTF-8 `.po` file into GNU gettext binary `.mo` format."""
	messages: dict[str, str] = {}
	current_section: str | None = None
	current_msgid: list[str] = []
	current_msgstr: list[str] = []
	fuzzy = False

	def flush() -> None:
		nonlocal current_section, current_msgid, current_msgstr, fuzzy
		if current_section is not None:
			msgid = "".join(current_msgid)
			msgstr = "".join(current_msgstr)
			if not fuzzy and msgstr:
				messages[msgid] = msgstr
		current_section = None
		current_msgid = []
		current_msgstr = []
		fuzzy = False

	for raw_line in po_path.read_text(encoding="utf-8").splitlines():
		line = raw_line.strip()
		if not line:
			flush()
			continue
		if line.startswith("#"):
			if line.startswith("#,") and "fuzzy" in line:
				fuzzy = True
			continue
		if line.startswith("msgid "):
			flush()
			current_section = "msgid"
			current_msgid.append(_unquote_po_fragment(line[6:].strip()))
		elif line.startswith("msgstr "):
			current_section = "msgstr"
			current_msgstr.append(_unquote_po_fragment(line[7:].strip()))
		elif line.startswith('"') and line.endswith('"'):
			text = _unquote_po_fragment(line)
			if current_section == "msgid":
				current_msgid.append(text)
			elif current_section == "msgstr":
				current_msgstr.append(text)

	flush()

	# Sort by encoded msgid bytes as required by the GNU gettext .mo specification.
	sorted_items = sorted(
		((k.encode("utf-8"), v.encode("utf-8")) for k, v in messages.items()),
		key=lambda pair: pair[0],
	)

	count = len(sorted_items)
	header_size = 7 * 4
	key_table_offset = header_size
	val_table_offset = key_table_offset + count * 8
	data_offset = val_table_offset + count * 8

	key_entries: list[tuple[int, int]] = []
	val_entries: list[tuple[int, int]] = []
	ids_blob = bytearray()
	strs_blob = bytearray()

	cursor = data_offset
	for msgid_bytes, _ in sorted_items:
		key_entries.append((len(msgid_bytes), cursor))
		ids_blob.extend(msgid_bytes)
		ids_blob.append(0)
		cursor += len(msgid_bytes) + 1

	for _, msgstr_bytes in sorted_items:
		val_entries.append((len(msgstr_bytes), cursor))
		strs_blob.extend(msgstr_bytes)
		strs_blob.append(0)
		cursor += len(msgstr_bytes) + 1

	output = bytearray()
	output.extend(
		struct.pack(
			"<7I",
			0x950412DE,  # GNU gettext magic
			0,  # file format revision
			count,
			key_table_offset,
			val_table_offset,
			0,  # hash table size
			0,  # hash table offset
		),
	)
	for length, offset in key_entries:
		output.extend(struct.pack("<2I", length, offset))
	for length, offset in val_entries:
		output.extend(struct.pack("<2I", length, offset))
	output.extend(ids_blob)
	output.extend(strs_blob)

	mo_path.parent.mkdir(parents=True, exist_ok=True)
	mo_path.write_bytes(bytes(output))


def compile_all_locales() -> list[Path]:
	"""Compile all `.po` files under `addon/locale/*/LC_MESSAGES/*.po` to `.mo`."""
	compiled: list[Path] = []
	locale_dir = ADDON_DIR / "locale"
	if not locale_dir.is_dir():
		return compiled
	for po_path in sorted(locale_dir.glob("*/LC_MESSAGES/*.po")):
		mo_path = po_path.with_suffix(".mo")
		compile_po_to_mo(po_path, mo_path)
		compiled.append(mo_path)
	return compiled


def _parse_api_version(raw: str) -> tuple[int, int, int]:
	m = _API_VERSION_RE.match(raw)
	if not m:
		raise ValueError(f"Invalid NVDA API version: {raw!r}")
	return tuple(int(part) if part is not None else 0 for part in m.groups())  # type: ignore[return-value]


def parse_and_validate_manifest(manifest_path: Path) -> tuple[str, str]:
	"""Validate required fields in `manifest.ini` and return `(name, version)`."""
	if not manifest_path.is_file():
		raise FileNotFoundError(f"Missing manifest: {manifest_path}")

	# Wrap with dummy section so ConfigParser parses flat NVDA manifest key=value pairs.
	raw_text = manifest_path.read_text(encoding="utf-8")
	parser = ConfigParser()
	parser.read_string("[manifest]\n" + raw_text)
	sec = parser["manifest"]

	required = ("name", "summary", "author", "version", "minimumNVDAVersion", "lastTestedNVDAVersion")
	for key in required:
		if not sec.get(key, "").strip():
			raise ValueError(f"Manifest missing required key: {key}")

	min_ver = _parse_api_version(sec["minimumNVDAVersion"].strip())
	max_ver = _parse_api_version(sec["lastTestedNVDAVersion"].strip())
	if min_ver > max_ver:
		raise ValueError(f"minimumNVDAVersion ({min_ver}) > lastTestedNVDAVersion ({max_ver})")

	return sec["name"].strip(), sec["version"].strip()


def _should_exclude(rel_path: Path) -> bool:
	if any(part in _EXCLUDED_DIR_NAMES for part in rel_path.parts):
		return True
	if rel_path.suffix.lower() in _EXCLUDED_SUFFIXES:
		return True
	if rel_path.name in _EXCLUDED_FILENAMES:
		return True
	return False


def build_addon() -> Path:
	"""Build the installable `.nvda-addon` archive in `dist/`."""
	ensure_vendored_num2words()
	compile_all_locales()
	name, version = parse_and_validate_manifest(ADDON_DIR / "manifest.ini")

	DIST_DIR.mkdir(parents=True, exist_ok=True)
	output_path = DIST_DIR / f"{name}-{version}.nvda-addon"

	with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
		for file_path in sorted(ADDON_DIR.rglob("*")):
			if not file_path.is_file():
				continue
			rel_path = file_path.relative_to(ADDON_DIR)
			if _should_exclude(rel_path):
				continue
			zf.write(file_path, arcname=rel_path.as_posix())

	return output_path


def main() -> int:
	out = build_addon()
	print(f"Built NVDA add-on: {out}")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
