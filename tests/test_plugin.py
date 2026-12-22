import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def manifest(name):
    return json.loads((ROOT / ".claude-plugin" / name).read_text(encoding="utf-8"))


def markdown_files():
    files = sorted(ROOT.glob("*.md")) + [ROOT / ".claude" / "CLAUDE.md"]
    for folder in ("docs", "processes", "skills", "examples"):
        files += sorted((ROOT / folder).rglob("*.md"))
    return files


class TestPlugin(unittest.TestCase):
    def test_manifests_name_the_same_plugin(self):
        names = [entry["name"] for entry in manifest("marketplace.json")["plugins"]]
        self.assertEqual(manifest("plugin.json")["name"], "tgma-art")
        self.assertEqual(names, ["tgma-art"])

    def test_manifests_have_author_and_description(self):
        author = {"name": "Magistairs"}
        marketplace = manifest("marketplace.json")
        self.assertEqual(manifest("plugin.json")["author"], author)
        self.assertEqual(marketplace["plugins"][0]["author"], author)
        self.assertTrue(marketplace["description"])

    def test_project_rules_are_not_at_the_plugin_root(self):
        # The repository root is the plugin root: a CLAUDE.md there ships with the plugin.
        self.assertFalse((ROOT / "CLAUDE.md").exists())

    def test_processes_are_loaded_as_skills(self):
        self.assertIn("./processes/", manifest("plugin.json")["skills"])

    def test_descriptions_lead_with_the_trigger(self):
        for folder in ("processes", "skills"):
            for skill in (ROOT / folder).glob("*/SKILL.md"):
                header = skill.read_text(encoding="utf-8").split("---")[1]
                description = re.search(r"^description: (Use when .+)$", header, re.MULTILINE)
                self.assertIsNotNone(description, skill)
                self.assertLessEqual(len(description[1]), 300, skill)

    def test_setup_skill_and_declaration_are_found(self):
        folder = ROOT / "processes" / "setup"
        skill = (folder / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill, r"\A---\nname: setup\ndescription: .*Use .*\n---\n")
        declaration = json.loads((folder / "process.json").read_text(encoding="utf-8"))
        self.assertEqual(declaration["id"], "setup")
        # The kit plan template, and the fallback without a game design document.
        self.assertIn("| Done | Name | Kind | Size | Process | Colours | Description |", skill)
        self.assertRegex(skill, r"With no game design document\W+ask\s+the user for the list of assets")
        # Pixel art: the four open questions, and the shades built by ramp.py.
        questions = " ".join(skill.split("## 2.")[1].split("## 3.")[0].split())
        for asked in ("no list to pick from", "how many shades a material has",
                      "where the light comes from", "what kind of outline", "dithering"):
            self.assertIn(asked, questions)
        # Step 2: "not decided yet" is an answer, and the two wordings that raised questions.
        for said in ('"Not decided yet" is a valid answer to any question',
                     "the field is `null` in the contract", "Ask first only what the first asset needs",
                     "not the game's only ground", "buildings are seen strictly from the front"):
            self.assertIn(said, questions)
        flat = " ".join(skill.split())
        self.assertNotIn("cannot leave a field open", flat)
        self.assertNotIn("ask for any the answers left open", flat)
        self.assertIn("one `undecided:` line per field left open", flat)
        self.assertIn("or `?` when the contract leaves that size undecided", flat)
        self.assertIn('scripts/ramp.py" make <material>', skill)
        # Step 6: the undecided fields first, then the game data, the kit check and the scene.
        step = skill.split("## 6.")[1].split("## Lit variants")[0]
        self.assertLess(step.index("Settle what the entry needs"), step.index("tgma-art:<process id>"))
        self.assertLess(step.index("asset_data.py"), step.index("kit_check.py"))
        self.assertLess(step.index("kit_check.py"), step.index("scene.py"))

    def test_runnable_scripts_cover_all_process_guides(self):
        # The host already discovers scripts in any SKILL.md, including other processes.
        direct, guided = set(), set()
        for path in (ROOT / "processes").rglob("*.md"):
            scripts = direct if path.name == "SKILL.md" else guided
            scripts.update(re.findall(r'\$\{CLAUDE_PLUGIN_ROOT\}/([\w./+-]+\.py)\b',
                                      path.read_text(encoding="utf-8")))
        declared = json.loads((ROOT / "runnable-scripts.json").read_text(encoding="utf-8"))["scripts"]
        self.assertCountEqual(declared, guided - direct)
        for script in guided | direct:
            self.assertTrue((ROOT / script).is_file(), script)

    def test_runnable_scripts_is_a_sensitive_path(self):
        # It lists the scripts an unattended agent may run: a change needs a sensitive review.
        config = json.loads((ROOT / ".tgma" / "config.json").read_text(encoding="utf-8"))
        self.assertIn("runnable-scripts.json", config["sensitivePaths"])

    def test_agy_sprite_links_to_readme_process_requirements(self):
        skill = (ROOT / "processes/agy-sprite/SKILL.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("](../../README.md#what-each-process-needs)", skill)
        self.assertIn("\n## What each process needs\n", readme)

    def test_agy_sprite_runs_headless_for_one_image(self):
        skill = (ROOT / "processes/agy-sprite/SKILL.md").read_text(encoding="utf-8")
        command = re.search(r'^agy -p "(.*)"$', skill, re.MULTILINE).group(1)
        self.assertIn("exactly once: no variants, no edits, no retries", command)
        self.assertIn("Run no shell command", command)
        self.assertIn("~/.gemini/antigravity-cli/brain/", skill)
        template = skill.split("```markdown")[1].split("```")[0]
        self.assertIn("#ff00ff", template)
        self.assertNotIn("Not verified yet", skill)

    def test_controlled_image_command_replaces_generation_and_fetch(self):
        skill = (ROOT / "processes/agy-sprite/SKILL.md").read_text(encoding="utf-8")
        step = skill.split("## 4. Run agy headless")[1].split("Otherwise,")[0]
        for rule in ("run it once", "Skip the timestamp, direct agy call and fetch",
                     "one unambiguous image", "Never retry directly", "real extension", "checks"):
            self.assertIn(rule, " ".join(step.split()))
        tiles = (ROOT / "processes/agy-tiles/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("](../agy-sprite/SKILL.md#4-run-agy-headless)", tiles)

    def test_sprite_guides_route_offline_work_and_failed_checks(self):
        folder = ROOT / "processes/agy-sprite"
        entry = (folder / "SKILL.md").read_text(encoding="utf-8")
        for guide in folder.glob("*.md"):
            if guide.name != "SKILL.md":
                self.assertIn(f"]({guide.name})", entry)
                self.assertNotIn(f"]({guide.name})", guide.read_text(encoding="utf-8"))
        recolour = (folder / "recolour.md").read_text(encoding="utf-8")
        self.assertIn("](redo.md)", recolour)
        self.assertIn("](SKILL.md#5-convert-check-and-commit)", recolour)
        breathe = (folder / "breathe.md").read_text(encoding="utf-8")
        for script in ("breathe", "check_frames", "motion_sheet", "check_asset"):
            self.assertIn(f'processes/setup/scripts/{script}.py"', breathe)
        self.assertIn("](../code-drawn/motion-checklist.md)", breathe)
        sheet = (folder / "sheet.md").read_text(encoding="utf-8")
        self.assertNotIn("](recolour.md)", sheet)
        self.assertNotIn("--view", sheet)

    def test_agy_sprite_reviews_the_motion_of_a_sheet(self):
        skill = (ROOT / "processes/agy-sprite/sheet.md").read_text(encoding="utf-8")
        self.assertIn('processes/setup/scripts/motion_sheet.py"', skill)
        self.assertIn("](../code-drawn/motion-checklist.md)", skill)
        self.assertTrue((ROOT / "processes/code-drawn/motion-checklist.md").is_file())
        self.assertIn("motion review", (ROOT / "processes/agy-sprite/process.json").read_text(encoding="utf-8"))

    def test_drawing_skills_check_each_asset(self):
        # A failed check blocks the commit, of a drawn asset and of an agy sprite alike.
        for process, rule in (("code-drawn", "commit only once the check exits 0"),
                              ("rig", "commit the strip only once the check exits 0"),
                              ("agy-sprite", "Commit only once both exit 0. When one does not, "
                                             "commit nothing, and put the failing lines")):
            skill = (ROOT / "processes" / process / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn('"${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_asset.py"', skill, process)
            self.assertIn(rule, " ".join(skill.split()), process)

    def test_install_commands_match_the_manifests(self):
        # Every doc, not only the README: PR #79 added an install line with the old name.
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        expected = "{}@{}".format(manifest("plugin.json")["name"], manifest("marketplace.json")["name"])
        self.assertIn("claude plugin marketplace add Magistairs/The-Game-Making-Agent-Art", readme)
        self.assertIn(f"claude plugin install {expected}", readme)
        for path in markdown_files():
            for found in re.findall(r"plugin install ([\w.-]+@[\w.-]+)", path.read_text(encoding="utf-8")):
                self.assertEqual(found, expected, path.relative_to(ROOT))

    def test_local_links_and_images_exist(self):
        # A doc must not show an image that is not committed (PR #84).
        for path in markdown_files():
            text = path.read_text(encoding="utf-8")
            for target in re.findall(r'\]\(([^)\s]+)\)|src="([^"]+)"', text):
                link = target[0] or target[1]
                if "://" in link or link.startswith("mailto:"):
                    continue
                name, _, anchor = link.partition("#")
                dest = path.parent / name if name else path
                message = f"{path.relative_to(ROOT)}: {link}"
                self.assertTrue(dest.exists(), message)
                if anchor and dest.suffix == ".md":
                    headings = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.MULTILINE)
                    anchors = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
                    self.assertIn(anchor, anchors, message)

    def test_readme_links_the_game_making_agent_once(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(readme.count("](https://github.com/Magistairs/The-Game-Making-Agent)"), 1)

    def test_readme_prose_says_antigravity(self):
        # "agy" only where it is literal: code and link targets. Alt texts are prose.
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        prose = re.sub(r'```.*?```|`[^`\n]*`|\]\([^)]*\)|(?:src|href)="[^"]*"', "", readme, flags=re.DOTALL)
        self.assertIn("Antigravity", prose)
        self.assertNotRegex(prose, r"(?i)\bagy\b")

    def test_no_external_tool_selects_the_processes_without_backend(self):
        # The README example: the declarations alone must lead to this choice.
        declarations = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in (ROOT / "processes").glob("*/process.json")
        ]
        # assetKinds is empty for setup, which makes no asset.
        selected = [d["id"] for d in declarations if d["assetKinds"] and d["backend"] == "none"]
        self.assertEqual(sorted(selected), ["code-drawn", "rig", "transition-tiles"])

    def test_pixel_art_sprite_selects_code_drawn_and_agy_sprite(self):
        # M4 exit criterion: the declarations alone offer both ways of making pixel art.
        declarations = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in (ROOT / "processes").glob("*/process.json")
        ]
        pixel_art = [d for d in declarations if "sprites" in d["assetKinds"] and "pixel art" in d["styles"]]
        self.assertEqual(sorted(d["id"] for d in pixel_art), ["agy-sprite", "code-drawn"])
        # With the constraint `backend: none`, agy-sprite is dropped.
        self.assertEqual([d["id"] for d in pixel_art if d["backend"] == "none"], ["code-drawn"])

    def test_changelog_version_matches_plugin_version(self):
        # The newest version section in CHANGELOG.md (ignoring Unreleased) must match
        # the version in .claude-plugin/plugin.json.
        plugin_version = manifest("plugin.json")["version"]
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        # Find all ## <version> sections, skip Unreleased
        versions = re.findall(r"^##\s+v?([0-9]+\.[0-9]+\.[0-9]+)", changelog, re.MULTILINE)
        self.assertTrue(versions, "CHANGELOG.md has no version sections")
        self.assertEqual(versions[0], plugin_version,
            f"CHANGELOG.md newest version ({versions[0]}) does not match plugin.json ({plugin_version})")


if __name__ == "__main__":
    unittest.main()
