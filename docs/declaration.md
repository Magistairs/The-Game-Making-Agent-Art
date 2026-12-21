# Process declaration

Each process declares how it meets the tgma criteria in `processes/<id>/process.json`, so
tgma, a craft skill or the user can choose between processes by reading these files. The
same format is described for machines by
[`processes/declaration.schema.json`](../processes/declaration.schema.json) (JSON Schema,
draft 2020-12).

The file is one JSON object in UTF-8. Every field is required, and no other field is
allowed. A list holds no duplicate. A text field is never empty.

`python3 tools/lint_declarations.py` checks every process folder: one line per error, and a
non-zero exit code on any. A folder without `process.json` is an error. The unit tests run
it, so an invalid declaration fails them.

## Fields

| Field | Type | Definition |
|---|---|---|
| `formatVersion` | integer | Version of this declaration format that the file follows: `1`. It is bumped when a field is removed, renamed or made stricter. |
| `id` | string | Identifier of the process, the same as its folder name `processes/<id>/`. Matches `^[a-z0-9]+(-[a-z0-9]+)*$`. |
| `name` | string | Name shown to the user. |
| `assetKinds` | list of strings | What the process makes, among `sprites`, `icons`, `ui`, `effects`, `backgrounds`. Empty for a process that makes no asset (`setup`): choose among the others by asset kind. |
| `styles` | list of strings | Styles the process covers, in free text, at least one. There is no preset list: the project's own style rules apply. |
| `mode` | string | `unattended`: an agent runs the whole process alone. `human-step`: a human must do at least one step. |
| `backend` | string | Outside generator the process calls, such as `agy`, or `none` when it calls none (code-drawn art). The list is open. Matches `^[a-z0-9]+(-[a-z0-9]+)*$`. |
| `cost` | string | `free`: costs nothing (includes free tiers). `subscription-quota`: uses the quota of a subscription the user already has. A process billed per use is not allowed. |
| `keys` | list of strings | Names of the environment variables the process needs, never their values. Empty when it needs none. Each matches `^[A-Z_][A-Z0-9_]*$`. |
| `outputLicence` | string | Licence or terms that apply to the assets produced, such as an SPDX identifier or a sentence naming the backend's terms. |
| `verification` | string | How the output is checked: the script to run, or what a human looks at. |
| `replay` | string | What is committed with the output so it can be made again in the same style, such as the script and its seed, or the prompt. |

## Scripts for unattended runs

TGMA discovers script paths such as `${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_asset.py`
in every `SKILL.md`. It does not scan linked guides. [runnable-scripts.json](../runnable-scripts.json)
adds only the Python scripts that guides under `processes/` call and no `SKILL.md` names.
Use one path per script, relative to the plugin root. When moving a command, check the
whole plugin for other references and run `python3 -m unittest tests.test_plugin` to verify the list.

When a host controls image generation, [step 4](../processes/agy-sprite/SKILL.md#4-run-agy-headless)
uses its command once per image. It replaces both generation and retrieval. The calling
process still determines the output path and checks, including for tile and sprite sheets.

## Example

An illustrative process, not one of the catalogue:

```json
{
  "formatVersion": 1,
  "id": "example-icons",
  "name": "Example code-drawn icons",
  "assetKinds": ["icons", "ui"],
  "styles": ["flat shapes"],
  "mode": "unattended",
  "backend": "none",
  "cost": "free",
  "keys": [],
  "outputLicence": "Belongs to the project: drawn by its own script, no third-party material.",
  "verification": "A check script compares the size and colours of each PNG with the project's palette file.",
  "replay": "The drawing script, its parameters and its seed."
}
```
