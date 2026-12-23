from typing import TYPE_CHECKING, Final

import msgspec
import pytest

from validators.marketplace_layout import (
	Dependency,
	DisallowedMarketplace,
	DuplicateEntry,
	Entry,
	InvalidFile,
	ManifestNameMismatch,
	Marketplace,
	MarketplaceManifest,
	MissingEntry,
	MissingFile,
	MissingPlugin,
	NotKebabCase,
	Plugin,
	PluginManifest,
	TopLevelBin,
	Violation,
	WrongSource,
	describe,
	main,
	read_marketplace,
	violations,
)

if TYPE_CHECKING:
	from pathlib import Path

KICAD_ENTRY: Final = Entry("kicad", "./plugins/kicad")
KICAD_PLUGIN: Final = Plugin(
	name="kicad",
	manifest=PluginManifest("kicad"),
	has_bin=False,
)
VALID: Final = Marketplace(
	manifest=MarketplaceManifest("jphutchins", (KICAD_ENTRY,)), plugins=(KICAD_PLUGIN,)
)
DEPENDENT: Final = VALID._replace(
	plugins=(
		KICAD_PLUGIN._replace(
			manifest=PluginManifest("kicad", (Dependency("grilling", "skills"), "tdd@skills@^2.0"))
		),
	)
)
KICAD_PLUGIN_JSON: Final = "plugins/kicad/.claude-plugin/plugin.json"


@pytest.mark.parametrize(
	("marketplace", "expected"),
	[
		pytest.param(VALID, (), id="every plugin listed by relative path"),
		pytest.param(
			VALID._replace(manifest=MarketplaceManifest("jphutchins", ())),
			(MissingEntry("kicad"),),
			id="a marketplace installs only listed plugins",
		),
		pytest.param(
			VALID._replace(plugins=()),
			(MissingPlugin("kicad"),),
			id="an entry without a directory fails to install",
		),
		pytest.param(
			VALID._replace(manifest=MarketplaceManifest("jphutchins", (KICAD_ENTRY, KICAD_ENTRY))),
			(DuplicateEntry("kicad"),),
			id="install ids are unique per marketplace",
		),
		pytest.param(
			VALID._replace(manifest=MarketplaceManifest("jphutchins", (Entry("kicad", "kicad"),))),
			(WrongSource("kicad", "kicad"),),
			id="a bare pluginRoot name is not a plugins/ path",
		),
		pytest.param(
			VALID._replace(
				manifest=MarketplaceManifest("jphutchins", (Entry("kicad", "./tools/kicad"),))
			),
			(WrongSource("kicad", "./tools/kicad"),),
			id="plugins live under plugins/",
		),
		pytest.param(
			Marketplace(
				manifest=MarketplaceManifest("jphutchins", (Entry("KiCad", "./plugins/KiCad"),)),
				plugins=(KICAD_PLUGIN._replace(name="KiCad", manifest=PluginManifest("KiCad")),),
			),
			(NotKebabCase("KiCad"),),
			id="claude.ai sync requires kebab-case names",
		),
		pytest.param(
			VALID._replace(
				plugins=(KICAD_PLUGIN._replace(manifest=PluginManifest("kicad-tools")),)
			),
			(ManifestNameMismatch("kicad", "kicad-tools"),),
			id="manifest name must match the install id",
		),
		pytest.param(
			VALID._replace(
				plugins=(KICAD_PLUGIN._replace(manifest=MissingFile(KICAD_PLUGIN_JSON)),)
			),
			(),
			id="the marketplace entry stands in for a missing plugin.json",
		),
		pytest.param(
			DEPENDENT,
			(
				DisallowedMarketplace("kicad", "grilling", "skills"),
				DisallowedMarketplace("kicad", "tdd", "skills"),
			),
			id="a dependency on another marketplace needs that marketplace allowed",
		),
		pytest.param(
			VALID._replace(
				manifest=MarketplaceManifest(
					"jphutchins", (Entry("kicad", "./plugins/kicad", ("grilling@skills",)),)
				),
				plugins=(KICAD_PLUGIN._replace(manifest=MissingFile(KICAD_PLUGIN_JSON)),),
			),
			(DisallowedMarketplace("kicad", "grilling", "skills"),),
			id="the marketplace entry may declare the dependency",
		),
		pytest.param(
			DEPENDENT._replace(
				manifest=MarketplaceManifest("jphutchins", (KICAD_ENTRY,), ("skills",))
			),
			(),
			id="an allowed marketplace may be depended on",
		),
		pytest.param(
			VALID._replace(
				plugins=(
					KICAD_PLUGIN._replace(
						manifest=PluginManifest(
							"kicad",
							(
								"wind-down",
								"wind-down@^1.0",
								"wind-down@jphutchins",
								Dependency("wind-down"),
								Dependency("wind-down", "jphutchins"),
							),
						)
					),
				)
			),
			(),
			id="a dependency within the marketplace needs no permission",
		),
		pytest.param(
			VALID._replace(plugins=(KICAD_PLUGIN._replace(has_bin=True),)),
			(TopLevelBin("kicad"),),
			id="claude.ai rejects a top-level bin",
		),
		pytest.param(
			VALID._replace(manifest=MissingFile(".claude-plugin/marketplace.json")),
			(MissingFile(".claude-plugin/marketplace.json"),),
			id="an unreadable marketplace doesn't report every plugin as unlisted",
		),
		pytest.param(
			Marketplace(
				manifest=InvalidFile(".claude-plugin/marketplace.json", "JSON is malformed"),
				plugins=(
					KICAD_PLUGIN._replace(
						manifest=InvalidFile(KICAD_PLUGIN_JSON, "missing `name`"), has_bin=True
					),
				),
			),
			(
				InvalidFile(".claude-plugin/marketplace.json", "JSON is malformed"),
				InvalidFile(KICAD_PLUGIN_JSON, "missing `name`"),
				TopLevelBin("kicad"),
			),
			id="unreadable manifests don't hide other violations",
		),
	],
)
def test_violations(marketplace: Marketplace, expected: tuple[Violation, ...]) -> None:
	assert violations(marketplace) == expected


@pytest.mark.parametrize(
	("left", "right"),
	[
		(MissingEntry("kicad"), TopLevelBin("kicad")),
		(ManifestNameMismatch("kicad", "kicad-tools"), WrongSource("kicad", "kicad-tools")),
	],
)
def test_violations_with_equal_fields_differ_by_type(left: Violation, right: Violation) -> None:
	assert left != right


@pytest.mark.parametrize(
	("violation", "message"),
	[
		(
			MissingFile(".claude-plugin/marketplace.json"),
			".claude-plugin/marketplace.json: missing",
		),
		(
			InvalidFile(KICAD_PLUGIN_JSON, "Object missing required field `name`"),
			"plugins/kicad/.claude-plugin/plugin.json: Object missing required field `name`",
		),
		(MissingEntry("kicad"), "plugins/kicad: no entry in .claude-plugin/marketplace.json"),
		(
			MissingPlugin("kicad"),
			'.claude-plugin/marketplace.json: entry "kicad" has no plugins/kicad directory',
		),
		(
			DuplicateEntry("kicad"),
			'.claude-plugin/marketplace.json: entry "kicad" is listed more than once',
		),
		(
			WrongSource("kicad", "kicad"),
			'.claude-plugin/marketplace.json: entry "kicad" source is "kicad", expected "./plugins/kicad"',
		),
		(NotKebabCase("KiCad"), "plugins/KiCad: name must be kebab-case"),
		(
			ManifestNameMismatch("kicad", "kicad-tools"),
			'plugins/kicad/.claude-plugin/plugin.json: name is "kicad-tools", expected "kicad"',
		),
		(
			DisallowedMarketplace("kicad", "grilling", "skills"),
			'.claude-plugin/marketplace.json: allowCrossMarketplaceDependenciesOn lacks "skills", which plugins/kicad needs for "grilling"',
		),
		(
			TopLevelBin("kicad"),
			"plugins/kicad/bin: claude.ai rejects a top-level bin/, move it to scripts/",
		),
	],
)
def test_describe(violation: Violation, message: str) -> None:
	assert describe(violation) == message


def write(path: Path, content: bytes) -> None:
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_bytes(content)


def write_marketplace(root: Path, *entries: Entry) -> None:
	write(
		root / ".claude-plugin/marketplace.json",
		msgspec.json.encode({"name": "jphutchins", "plugins": entries}),
	)


def write_kicad_plugin(root: Path, *skills: str) -> None:
	write(root / KICAD_PLUGIN_JSON, msgspec.json.encode(PluginManifest("kicad")))
	for skill in skills:
		write(root / "plugins/kicad/skills" / skill / "SKILL.md", b"")


def test_read_marketplace(tmp_path: Path) -> None:
	write_marketplace(tmp_path, KICAD_ENTRY)
	write_kicad_plugin(tmp_path, "drc")
	(tmp_path / "plugins/orphan/bin").mkdir(parents=True)
	(tmp_path / "plugins/.idea").mkdir()
	assert read_marketplace(tmp_path) == Marketplace(
		manifest=MarketplaceManifest("jphutchins", (KICAD_ENTRY,)),
		plugins=(
			KICAD_PLUGIN,
			Plugin(
				name="orphan",
				manifest=MissingFile("plugins/orphan/.claude-plugin/plugin.json"),
				has_bin=True,
			),
		),
	)


def test_read_marketplace_reads_dependencies(tmp_path: Path) -> None:
	write(
		tmp_path / ".claude-plugin/marketplace.json",
		msgspec.json.encode(
			{
				"name": "jphutchins",
				"plugins": [KICAD_ENTRY],
				"allowCrossMarketplaceDependenciesOn": ["skills"],
			}
		),
	)
	write(
		tmp_path / KICAD_PLUGIN_JSON,
		msgspec.json.encode(
			{
				"name": "kicad",
				"dependencies": ["wind-down", {"name": "grilling", "marketplace": "skills"}],
			}
		),
	)
	assert read_marketplace(tmp_path) == Marketplace(
		manifest=MarketplaceManifest("jphutchins", (KICAD_ENTRY,), ("skills",)),
		plugins=(
			KICAD_PLUGIN._replace(
				manifest=PluginManifest("kicad", ("wind-down", Dependency("grilling", "skills")))
			),
		),
	)


def test_a_plugin_needs_no_skill(tmp_path: Path) -> None:
	write_marketplace(tmp_path, KICAD_ENTRY)
	write_kicad_plugin(tmp_path)
	write(tmp_path / "plugins/kicad/.mcp.json", msgspec.json.encode({"mcpServers": {}}))
	assert violations(read_marketplace(tmp_path)) == ()


def test_a_single_skill_may_sit_at_the_plugin_root(tmp_path: Path) -> None:
	write_marketplace(tmp_path, KICAD_ENTRY)
	write(tmp_path / "plugins/kicad/SKILL.md", b"")
	assert violations(read_marketplace(tmp_path)) == ()


@pytest.mark.parametrize(
	("content", "error"),
	[
		pytest.param(
			b"{ not json",
			"JSON is malformed: object keys must be strings (byte 2)",
			id="malformed JSON",
		),
		pytest.param(
			msgspec.json.encode({"name": "jphutchins"}),
			"Object missing required field `plugins`",
			id="a marketplace lists its plugins",
		),
		pytest.param(
			msgspec.json.encode({"plugins": [{"source": "./plugins/kicad"}]}),
			"Object missing required field `name` - at `$.plugins[0]`",
			id="every entry has a name",
		),
		pytest.param(
			msgspec.json.encode(
				{"plugins": [{"name": "kicad", "source": {"source": "github", "repo": "a/kicad"}}]}
			),
			"Expected `str`, got `object` - at `$.plugins[0].source`",
			id="every source is a relative path",
		),
	],
)
def test_read_marketplace_reports_an_invalid_manifest(
	tmp_path: Path, content: bytes, error: str
) -> None:
	write(tmp_path / ".claude-plugin/marketplace.json", content)
	assert read_marketplace(tmp_path).manifest == InvalidFile(
		".claude-plugin/marketplace.json", error
	)


def test_read_marketplace_reports_a_missing_manifest(tmp_path: Path) -> None:
	assert read_marketplace(tmp_path).manifest == MissingFile(".claude-plugin/marketplace.json")


def test_read_plugin_reports_a_nameless_manifest(tmp_path: Path) -> None:
	write_marketplace(tmp_path, KICAD_ENTRY)
	write(tmp_path / KICAD_PLUGIN_JSON, msgspec.json.encode({"description": "kicad"}))
	assert read_marketplace(tmp_path).plugins[0].manifest == InvalidFile(
		KICAD_PLUGIN_JSON, "Object missing required field `name`"
	)


def test_main_passes_a_valid_checkout(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
	write_marketplace(tmp_path, KICAD_ENTRY)
	write_kicad_plugin(tmp_path, "drc")
	monkeypatch.chdir(tmp_path)
	assert main() == 0
	assert capsys.readouterr().err == ""


def test_main_reports_each_violation(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
	write_marketplace(tmp_path)
	write_kicad_plugin(tmp_path, "drc")
	(tmp_path / "plugins/kicad/bin").mkdir()
	monkeypatch.chdir(tmp_path)
	assert main() == 1
	assert capsys.readouterr().err == (
		"plugins/kicad: no entry in .claude-plugin/marketplace.json\n"
		"plugins/kicad/bin: claude.ai rejects a top-level bin/, move it to scripts/\n"
	)
