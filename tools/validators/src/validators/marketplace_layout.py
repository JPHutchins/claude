"""Layout rules for a marketplace whose plugins are installed one at a time.

claude.ai and Claude Code turn skills on and off per plugin, never per skill.
"""

import re
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Final, NamedTuple, assert_never

import msgspec

MARKETPLACE_JSON: Final = PurePosixPath(".claude-plugin/marketplace.json")
PLUGIN_JSON: Final = PurePosixPath(".claude-plugin/plugin.json")
PLUGINS: Final = PurePosixPath("plugins")
KEBAB_CASE: Final = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class Dependency(msgspec.Struct, frozen=True):
	name: str
	marketplace: str | None = None


class Entry(msgspec.Struct, frozen=True):
	name: str
	source: str
	dependencies: tuple[str | Dependency, ...] = ()


class MarketplaceManifest(msgspec.Struct, frozen=True):
	name: str
	plugins: tuple[Entry, ...]
	allowed_marketplaces: tuple[str, ...] = msgspec.field(
		name="allowCrossMarketplaceDependenciesOn", default=()
	)


class PluginManifest(msgspec.Struct, frozen=True):
	name: str
	dependencies: tuple[str | Dependency, ...] = ()


class MissingFile(msgspec.Struct, frozen=True):
	"""A marketplace is a directory with a ``.claude-plugin/marketplace.json``."""

	path: str


class InvalidFile(msgspec.Struct, frozen=True):
	"""Claude Code can't load a manifest that doesn't decode."""

	path: str
	error: str


class Plugin(NamedTuple):
	name: str
	manifest: PluginManifest | MissingFile | InvalidFile
	has_bin: bool


class Marketplace(NamedTuple):
	manifest: MarketplaceManifest | MissingFile | InvalidFile
	plugins: tuple[Plugin, ...]


class MissingEntry(msgspec.Struct, frozen=True):
	"""A marketplace installs only the plugins it lists."""

	plugin: str


class MissingPlugin(msgspec.Struct, frozen=True):
	"""Installing an entry whose source path doesn't exist fails."""

	entry: str


class DuplicateEntry(msgspec.Struct, frozen=True):
	"""A plugin installs as ``<name>@<marketplace>``, so each name is listed once."""

	entry: str


class WrongSource(msgspec.Struct, frozen=True):
	"""Each plugin installs from its own directory under ``plugins/`` in this repository."""

	entry: str
	source: str


class NotKebabCase(msgspec.Struct, frozen=True):
	"""The claude.ai marketplace sync requires kebab-case plugin names."""

	plugin: str


class ManifestNameMismatch(msgspec.Struct, frozen=True):
	"""Installing by a manifest name that differs from the entry name fails."""

	plugin: str
	manifest_name: str


class DisallowedMarketplace(msgspec.Struct, frozen=True):
	"""A plugin doesn't load where such a dependency isn't installed, and Claude Code doesn't install it."""

	plugin: str
	dependency: str
	marketplace: str


class TopLevelBin(msgspec.Struct, frozen=True):
	"""claude.ai rejects a plugin that has a top-level ``bin/`` directory."""

	plugin: str


type Violation = (
	MissingFile
	| InvalidFile
	| MissingEntry
	| MissingPlugin
	| DuplicateEntry
	| WrongSource
	| NotKebabCase
	| ManifestNameMismatch
	| DisallowedMarketplace
	| TopLevelBin
)


def if_violated(condition: bool, violation: Violation) -> tuple[Violation, ...]:
	return (violation,) if condition else ()


def manifest_violations(plugin: Plugin) -> tuple[Violation, ...]:
	match plugin.manifest:
		case PluginManifest(manifest_name):
			return if_violated(
				manifest_name != plugin.name, ManifestNameMismatch(plugin.name, manifest_name)
			)
		case MissingFile():
			return ()
		case InvalidFile() as invalid:
			return (invalid,)
		case _:
			assert_never(plugin.manifest)


def plugin_violations(plugin: Plugin) -> tuple[Violation, ...]:
	return (
		*if_violated(KEBAB_CASE.fullmatch(plugin.name) is None, NotKebabCase(plugin.name)),
		*manifest_violations(plugin),
		*if_violated(plugin.has_bin, TopLevelBin(plugin.name)),
	)


def entry_violations(
	entries: tuple[Entry, ...], plugins: tuple[Plugin, ...]
) -> tuple[Violation, ...]:
	return (
		*map(
			MissingEntry,
			sorted({plugin.name for plugin in plugins} - {entry.name for entry in entries}),
		),
		*map(
			MissingPlugin,
			sorted({entry.name for entry in entries} - {plugin.name for plugin in plugins}),
		),
		*(
			DuplicateEntry(name)
			for name, count in Counter(entry.name for entry in entries).items()
			if count > 1
		),
		*(
			WrongSource(entry.name, entry.source)
			for entry in entries
			if entry.source != f"./{PLUGINS / entry.name}"
		),
	)


def parse_dependency(dependency: str | Dependency) -> Dependency:
	"""A dependency that names no marketplace comes from its plugin's own.

	>>> parse_dependency("grilling"), parse_dependency("grilling@^2.0")
	(Dependency(name='grilling', marketplace=None), Dependency(name='grilling', marketplace=None))
	>>> parse_dependency("grilling@skills") == parse_dependency("grilling@skills@^2.0")
	True
	>>> parse_dependency("grilling@skills") == Dependency("grilling", "skills")
	True
	"""
	match dependency:
		case str():
			name, _, marketplace = dependency.partition("@^")[0].partition("@")
			return Dependency(name, marketplace or None)
		case Dependency():
			return dependency
		case _:
			assert_never(dependency)


def declared_dependencies(
	manifest: MarketplaceManifest, plugins: tuple[Plugin, ...]
) -> tuple[tuple[str, tuple[str | Dependency, ...]], ...]:
	return (
		*((entry.name, entry.dependencies) for entry in manifest.plugins),
		*(
			(plugin.name, plugin.manifest.dependencies)
			for plugin in plugins
			if isinstance(plugin.manifest, PluginManifest)
		),
	)


def dependency_violations(
	manifest: MarketplaceManifest, plugins: tuple[Plugin, ...]
) -> tuple[Violation, ...]:
	return tuple(
		dict.fromkeys(
			DisallowedMarketplace(plugin, dependency.name, dependency.marketplace)
			for plugin, dependencies in declared_dependencies(manifest, plugins)
			for dependency in map(parse_dependency, dependencies)
			if dependency.marketplace is not None
			and dependency.marketplace not in {manifest.name, *manifest.allowed_marketplaces}
		)
	)


def marketplace_violations(marketplace: Marketplace) -> tuple[Violation, ...]:
	match marketplace.manifest:
		case MarketplaceManifest() as manifest:
			return (
				*entry_violations(manifest.plugins, marketplace.plugins),
				*dependency_violations(manifest, marketplace.plugins),
			)
		case MissingFile() | InvalidFile() as unreadable:
			return (unreadable,)
		case _:
			assert_never(marketplace.manifest)


def violations(marketplace: Marketplace) -> tuple[Violation, ...]:
	return (
		*marketplace_violations(marketplace),
		*(violation for plugin in marketplace.plugins for violation in plugin_violations(plugin)),
	)


def describe(violation: Violation) -> str:
	match violation:
		case MissingFile(path):
			return f"{path}: missing"
		case InvalidFile(path, error):
			return f"{path}: {error}"
		case MissingEntry(plugin):
			return f"{PLUGINS / plugin}: no entry in {MARKETPLACE_JSON}"
		case MissingPlugin(entry):
			return f'{MARKETPLACE_JSON}: entry "{entry}" has no {PLUGINS / entry} directory'
		case DuplicateEntry(entry):
			return f'{MARKETPLACE_JSON}: entry "{entry}" is listed more than once'
		case WrongSource(entry, source):
			return f'{MARKETPLACE_JSON}: entry "{entry}" source is "{source}", expected "./{PLUGINS / entry}"'
		case NotKebabCase(plugin):
			return f"{PLUGINS / plugin}: name must be kebab-case"
		case ManifestNameMismatch(plugin, manifest_name):
			return (
				f'{PLUGINS / plugin / PLUGIN_JSON}: name is "{manifest_name}", expected "{plugin}"'
			)
		case DisallowedMarketplace(plugin, dependency, marketplace):
			return f'{MARKETPLACE_JSON}: allowCrossMarketplaceDependenciesOn lacks "{marketplace}", which {PLUGINS / plugin} needs for "{dependency}"'
		case TopLevelBin(plugin):
			return f"{PLUGINS / plugin / 'bin'}: claude.ai rejects a top-level bin/, move it to scripts/"
		case _:
			assert_never(violation)


def decode[T](root: Path, path: PurePosixPath, kind: type[T]) -> T | MissingFile | InvalidFile:
	if not (root / path).is_file():
		return MissingFile(str(path))
	try:
		return msgspec.json.decode((root / path).read_bytes(), type=kind)
	except msgspec.DecodeError as error:
		return InvalidFile(str(path), str(error))


def plugin_directories(root: Path) -> tuple[PurePosixPath, ...]:
	return tuple(
		sorted(
			PurePosixPath(directory.relative_to(root).as_posix())
			for directory in (root / PLUGINS).glob("*/")
			if not directory.name.startswith(".")
		)
	)


def read_plugin(root: Path, directory: PurePosixPath) -> Plugin:
	return Plugin(
		name=directory.name,
		manifest=decode(root, directory / PLUGIN_JSON, PluginManifest),
		has_bin=(root / directory / "bin").exists(),
	)


def read_marketplace(root: Path) -> Marketplace:
	return Marketplace(
		manifest=decode(root, MARKETPLACE_JSON, MarketplaceManifest),
		plugins=tuple(read_plugin(root, directory) for directory in plugin_directories(root)),
	)


def report(found: tuple[Violation, ...]) -> int:
	sys.stderr.writelines(f"{describe(violation)}\n" for violation in found)
	return 1 if found else 0


def main() -> int:
	return report(violations(read_marketplace(Path.cwd())))
