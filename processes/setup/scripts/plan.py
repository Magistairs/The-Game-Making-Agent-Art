"""Checks an asset kit plan and prints its next entry. It only reads.

Usage: python plan.py check <plan.md>
       python plan.py next <plan.md>

check prints one line per fault and exits 1 when there is one. next prints the first entry
whose Done is "no", or "all done"; it exits 1 on a row it cannot trust before that entry.
Both exit 2 when the plan, its contract or (check) its palette cannot be read.

A plan may name its style contract (docs/style-contract.md) on a line of its own,
"Contract: <path>", relative to the plan. check then takes the kinds and their sizes from it,
and only requires the process to be "none" or a known one. The Size of a kind whose size is
undecided in the contract may be "?"; a size given there is not compared, which check says in a
"skip" line that is no fault. next adds one "undecided:" line per undecided field of the kind.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HEADER = ["Done", "Name", "Kind", "Size", "Process", "Colours", "Description"]
# Kind of an entry -> its name in the assetKinds of a process declaration.
KINDS = {"sprite": "sprites", "icon": "icons", "UI": "ui", "effect": "effects",
         "background": "backgrounds"}
PROCESSES = Path(__file__).resolve().parents[2]


def cells(line):
    line = line.strip().removeprefix("|")
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line)]


def is_separator(line):
    return all(re.fullmatch(r":?-+:?", cell) for cell in cells(line))


def table(text):
    """The rows under the header row, each a list of cells."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if cells(line) == HEADER), None)
    if start is None:
        raise ValueError("no table with the header: | " + " | ".join(HEADER) + " |")
    rows, blank = [], False
    for line, following in zip(lines[start + 1:], lines[start + 2:] + [""]):
        # A blank line left between two rows by a hand edit must not hide the rows after it.
        if not line.strip():
            blank = True
            continue
        # After a blank line, a header followed by its separator starts another table.
        if "|" not in line or (blank and (not line.lstrip().startswith("|")
                                          or is_separator(following))):
            break
        blank = False
        if rows or not is_separator(line):
            rows.append(cells(line))
    return rows


def row_name(row, number):
    return row[1] if len(row) > 1 and row[1] else f"row {number}"


def shape_faults(row):
    """The faults that make the cells of a row unsafe to read."""
    if len(row) != len(HEADER):
        return [f"{len(row)} cells instead of {len(HEADER)} cells"]
    faults = []
    if row[0] not in ("yes", "no"):
        faults.append(f"Done is '{row[0]}', not yes or no")
    # The name becomes a file name and a command argument: no path, space or shell character,
    # and no leading "-" that a command would read as an option.
    if not row[1]:
        faults.append("Name is empty")
    elif not re.fullmatch(r"\w[\w-]*", row[1]):
        faults.append(f"Name '{row[1]}' is not a plain file name (letters, digits, - and _, "
                      "not starting with -)")
    return faults


def row_faults(row, palette, processes, sizes):
    """sizes is {kind: "<width>x<height>", or None when undecided} of the plan's contract, None
    without one."""
    faults = shape_faults(row)
    if len(row) != len(HEADER):
        return faults
    _, _, kind, size, process, colours, _ = row
    if sizes is None:
        if kind not in KINDS:
            faults.append(f"kind '{kind}' is not one of {', '.join(KINDS)}")
    elif kind not in sizes:
        faults.append(f"kind '{kind}' is not a kind of the contract ({', '.join(sizes)})")
    undecided = bool(sizes) and kind in sizes and sizes[kind] is None
    if not re.fullmatch(r"[1-9][0-9]*x[1-9][0-9]*", size) and not (undecided and size == "?"):
        faults.append(f"size '{size}' is not <width>x<height> with two positive integers")
    elif sizes and kind in sizes and not undecided and size != sizes[kind]:
        faults.append(f"size '{size}' is not the contract's {sizes[kind]} for kind '{kind}'")
    if process != "none":
        if process not in processes:
            faults.append(f"unknown process '{process}'")
        elif sizes is None and kind in KINDS and KINDS[kind] not in processes[process]:
            faults.append(f"process '{process}' does not make {KINDS[kind]}")
    for colour in filter(None, (name.strip() for name in colours.split(","))):
        if colour not in palette:
            faults.append(f"colour '{colour}' is not in the palette file")
    return faults


def named_path(plan, found):
    """The file that a "Palette:" or "Contract:" line of the plan names."""
    return plan.parent / found[1].strip().rstrip(".").strip("`")


def contract_kinds(plan, text):
    """The kinds of the contract the plan names, which contract.py accepts, None without one."""
    # At the start of a line only: a description may hold the word.
    found = re.search(r"^[ \t]*Contract:[ \t]*(.+)", text, re.MULTILINE)
    if not found:
        return None
    # Imported here: a plan without a contract does not need Pillow.
    sys.dont_write_bytecode = True  # this script only reads
    from check_asset import UsageError, read_contract
    try:
        return read_contract(named_path(plan, found))[0]["kinds"]
    except UsageError as error:
        raise ValueError(error) from None


def undecided_fields(kinds, name):
    """The undecided fields of a kind, such as "kinds.house.size"."""
    if not kinds or name not in kinds:
        return []
    from contract import undecided_of_kind  # needs Pillow, as contract_kinds
    return undecided_of_kind(name, kinds[name])


def check(plan, text):
    found = re.search(r"Palette:[ \t]*(.+)", text)
    if not found:
        raise ValueError("no 'Palette: <path>' line")
    path = named_path(plan, found)
    palette = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(palette, dict):
        raise ValueError(f"{path}: not a JSON object of colour names")
    kinds = contract_kinds(plan, text)
    sizes = None if kinds is None else {
        name: kind["size"] and "{}x{}".format(*kind["size"]) for name, kind in kinds.items()}
    processes = {}
    for declaration in PROCESSES.glob("*/process.json"):
        data = json.loads(declaration.read_text(encoding="utf-8"))
        processes[data["id"]] = data["assetKinds"]
    names, status = set(), 0
    for number, row in enumerate(table(text), 1):
        name = row_name(row, number)
        faults = row_faults(row, palette, processes, sizes)
        if name in names:
            faults.append("two rows have the same name")
        names.add(name)
        for fault in faults:
            print(f"{name}: {fault}")
            status = 1
        if not faults and row[3] != "?" and sizes and sizes[row[2]] is None:
            print(f"skip size {name}: {undecided_fields(kinds, row[2])[0]} is undecided")
    return status


def next_entry(plan, text):
    for number, row in enumerate(table(text), 1):
        faults = shape_faults(row)
        if faults:
            print(f"{row_name(row, number)}: {faults[0]}; fix the plan (plan.py check)")
            return 1
        if row[0] == "no":
            undecided = undecided_fields(contract_kinds(plan, text), row[2])
            for key, value in zip(HEADER[1:], row[1:]):
                print(f"{key.lower()}: {value}")
            for field in undecided:
                print(f"undecided: {field}")
            return 0
    print("all done")
    return 0


def main(command, plan):
    plan = Path(plan)
    try:
        text = plan.read_text(encoding="utf-8-sig")
        return check(plan, text) if command == "check" else next_entry(plan, text)
    except (OSError, ValueError) as error:
        print(f"cannot read: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    # A description may hold characters the Windows console encoding lacks.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["check", "next"])
    parser.add_argument("plan")
    arguments = parser.parse_args()
    sys.exit(main(arguments.command, arguments.plan))
