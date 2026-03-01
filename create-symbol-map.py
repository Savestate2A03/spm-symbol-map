# written by rei wolf march 1st 2026 :3

import re
from typing import Any, get_args
import urllib.request
from typing import TypedDict, Literal, TypeAlias, cast

# --- types ------------------------------------------------------------------

class SectionInfo(TypedDict):
    address: int
    size: int

class Map(TypedDict):
    address: int
    label: str
    size: int
    kind: Literal["function", "data", "unknown"]
    module: int
    section: int
    offset: int
    type: Literal["symbol", "linker", "linker_relF", "relF"]

class ResolvedMap(TypedDict):
    address: int
    label: str
    size: int
    kind: Literal["function", "data"]

Version: TypeAlias = Literal["EU0", "KR0", "JP0"]
SectionName: TypeAlias = Literal["unknown", ".text", ".ctors", ".dtors", ".rodata", ".data", ".bss"]
Section: TypeAlias = dict[SectionName, SectionInfo]
RegionInfo: TypeAlias = dict[Version, Section]

get_section_names = get_args(SectionName)

# --- constants --------------------------------------------------------------

# note: GitHub open API limits you to 60 requests per hour! be careful ^^

API = "https://api.github.com/repos"
USER = "SeekyCt"
REPO = "spm-decomp"
SYMBOLS = "symbols.txt"
VERSIONS: list[Version] = ["JP0", "EU0", "KR0"]  # currently only JP0, EU0, and KR0

# dolphin game IDs per region
GAME_IDS: dict[Version, str] = {
    "JP0": "R8PJ01",
    "EU0": "R8PP01",
    "KR0": "R8PK01",
}

# auto-generated label prefixes to normalize
AUTO_LABEL = re.compile(r"^(?:func_|fn_|fn_1_|lbl_|lbl_1_|lbl_1_rodata_|lbl_1_data_|lbl_1_bss_)", re.IGNORECASE, )

# --- functions --------------------------------------------------------------

def get(path: list[str]) -> Any:
    headers = {
        "Accept": "application/vnd.github.raw+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    print(f'Fetching from GitHub API: {"/".join(path)}')

    with urllib.request.urlopen(
        urllib.request.Request("/".join(path), None, headers), timeout=10
    ) as response:
        return response.read().decode("utf-8")

def path_github_api(path: list[str]) -> list[str]:
    return [API, USER, REPO, "contents", *path]

def path_symbols(version: Version) -> list[str]:
    return path_github_api(["config", version, "symbols.txt"])

def path_linker_script(version: Version) -> list[str]:
    return path_github_api(["spm-headers", "linker", f"spm.{version.lower()}.lst"])

def path_relF(version: Version) -> list[str]:
    return path_github_api(["config", version, "relF", "symbols.txt"])

def contents(path: list[str]) -> str:
    return get(path)

def is_auto_label(label: str) -> bool:
    return bool(AUTO_LABEL.match(label))

def normalize_label(label: str, address: int, kind: Literal["function", "data"]) -> str:
    if not is_auto_label(label):
        return label
    prefix = "fn" if kind == "function" else "d"
    return f"{prefix}_{address:08X}"

# --- merge ------------------------------------------------------------------

def merge(symbols: str, linker_script: str, relF: str, version: Version):
    # from VERSION/relF/splits.txt
    # Sections:
    # .text       type:code align:4
    # .ctors      type:rodata align:4
    # .dtors      type:rodata align:4
    # .rodata     type:rodata align:8
    # .data       type:data align:32
    # .bss        type:bss align:8

    # example:
    # JP0 relMain @ 0x8023BDF8
    # 800030c8:firstRel (from linker script)

    # Taken from firstRel (RelHeader) -> sectionInfo
    # bit 0 of .text address is an executable flag, masked off with & ~1

    sections: RegionInfo = {
        "JP0": {
            "unknown": {"address": 0x00000000, "size": 0x00000000},
            # remove executable flag
            ".text": { "address": 0x80C3183D & ~1, "size": 0x00063D2C, },
            ".ctors": {"address": 0x80C95568, "size": 0x00000004},
            ".dtors": {"address": 0x80C9556C, "size": 0x0000000C},
            ".rodata": {"address": 0x80C95578, "size": 0x0004B4CC},
            ".data": {"address": 0x80CE0A60, "size": 0x0016AC10},
            ".bss": {"address": 0x80F4D560, "size": 0x00000EBC},
        },
        "EU0": {
            "unknown": {"address": 0x00000000, "size": 0x00000000},
            # remove executable flag
            ".text": { "address": 0x80C458FD & ~1, "size": 0x000641DC, },
            ".ctors": {"address": 0x80CA9AD8, "size": 0x00000004},
            ".dtors": {"address": 0x80CA9ADC, "size": 0x0000000C},
            ".rodata": {"address": 0x80CA9AE8, "size": 0x0004B68C},
            ".data": {"address": 0x80CF5180, "size": 0x0016C408},
            ".bss": {"address": 0x80F64340, "size": 0x000018BC},
        },
        "KR0": {
            "unknown": {"address": 0x00000000, "size": 0x00000000},
            # remove executable flag
            ".text": { "address": 0x80C5F15D & ~1, "size": 0x000643AC, },
            ".ctors": {"address": 0x80CC3508, "size": 0x00000004},
            ".dtors": {"address": 0x80CC350C, "size": 0x0000000C},
            ".rodata": {"address": 0x80CC3518, "size": 0x0004B784},
            ".data": {"address": 0x80D0ECA0, "size": 0x0016C8C8},
            ".bss": {"address": 0x80F7E760, "size": 0x00002DBC},
        },
    }

    section_id_names: dict[int, SectionName] = {
        0: "unknown",
        1: ".text",
        2: ".ctors",
        3: ".dtors",
        4: ".rodata",
        5: ".data",
        6: ".bss",
    }

    section_name_to_id = {v: k for k, v in section_id_names.items()}

    # extracts labels, sections, addresses/offsetes (hex), types (function/object), size (hex)
    # note: @ prefixed local symbols are excluded by the [a-z] start
    matchers = {
        # symbols.txt (matches functions and objects)
        # -> label, section, address (hex), type, size (hex)
        "symbols": r"^([a-z_0-9\.]+)\s*?=\s*?[a-z_0-9\.]+:0x([0-9a-f]+).*?//.*?type:(function|object)\s*?size:0x([0-9a-f]+).*?$",
        # linker script
        # -> label, address (hex)
        "linker_script": r"^([0-9a-f]+)\s*?:\s*?([a-z0-9_\.]+).*?$",
        # linker script
        # -> label, module (hex?), section (hex?), offset (hex)
        "linker_script_relF": r"^\s*?([0-9a-f]+),\s*?([0-9a-f]+),\s*?([0-9a-f]+):\s*?([a-z0-9_\.]+)\s*?$",
        # relF symbols.txt (matches both functions and objects)
        # -> label, section, offset (hex), type, size (hex)
        "relf": r"^\s*?([a-z0-9_\.]+)\s*?=\s*?([a-z0-9_\.]+):\s*?0x([a-f0-9]+).*?type\s*?:\s*?(function|object).*?size\s*?:\s*?0x([0-9a-f]+).*?$",
    }

    region: Section = sections[version]

    map: list[Map] = []
    resolved: list[ResolvedMap] = []

    # --- symbols.txt (functions and objects with absolute addresses) ---

    for match in re.finditer(
        matchers["symbols"], symbols, re.MULTILINE | re.IGNORECASE
    ):
        sym_type = match.group(3).lower()
        map.append(
            {
                "address": int(match.group(2), 16),
                "label": match.group(1),
                "size": int(match.group(4), 16),
                "kind": "function" if sym_type == "function" else "data",
                "module": 0,
                "section": 0,
                "offset": 0,
                "type": "symbol",
            }
        )

    # --- linker script (absolute addresses with label and no size) ---

    for match in re.finditer(
        matchers["linker_script"], linker_script, re.MULTILINE | re.IGNORECASE
    ):
        map.append(
            {
                "address": int(match.group(1), 16),
                "label": match.group(2),
                "size": 0,
                "kind": "unknown",  # determined during resolution from other entries at this address
                "module": 0,
                "section": 0,
                "offset": 0,
                "type": "linker",
            }
        )

    # --- linker script relF entries (module, section, offset, label, no size) ---

    for match in re.finditer(
        matchers["linker_script_relF"], linker_script, re.MULTILINE | re.IGNORECASE
    ):
        module_id = int(match.group(1))
        section_id = int(match.group(2))
        offset = int(match.group(3), 16)
        raw_section = section_id_names.get(section_id)
        section_name: SectionName = (
            cast(SectionName, raw_section)
            if raw_section in get_section_names
            else "unknown"
        )
        base = region.get(section_name, {}).get("address", 0)
        map.append(
            {
                "address": base + offset,
                "label": match.group(4),
                "size": 0,
                "kind": "unknown",  # figured out later when resolving other entries at this address
                "module": module_id,
                "section": section_id,
                "offset": offset,
                "type": "linker_relF",
            }
        )

    # --- relF symbols.txt (relative, resolved later) ---

    for match in re.finditer(matchers["relf"], relF, re.MULTILINE | re.IGNORECASE):
        raw_section = match.group(2)
        section_name: SectionName = (
            cast(SectionName, raw_section)
            if raw_section in get_section_names
            else "unknown"
        )
        offset = int(match.group(3), 16)
        sym_type = match.group(4).lower()
        section_id = section_name_to_id.get(section_name, 0)
        base = region.get(section_name, {}).get("address", 0)
        map.append(
            {
                "address": base + offset,
                "label": match.group(1),
                "size": int(match.group(5), 16),
                "kind": "function" if sym_type == "function" else "data",
                "module": 1,
                "section": section_id,
                "offset": offset,
                "type": "relF",
            }
        )

    # --- stats ---

    by_type: dict[str, int] = {}

    for entry in map:
        by_type[entry["type"]] = by_type.get(entry["type"], 0) + 1

    print(f"parsed {len(map)} total entries")

    for type, count in by_type.items():
        print(f"  {type}: {count}")

    by_kind: dict[str, int] = {}
    for entry in map:
        by_kind[entry["kind"]] = by_kind.get(entry["kind"], 0) + 1
    for k, c in by_kind.items():
        print(f"  {k}: {c}")

    # --- group by address for de-duping ---

    by_addr: dict[int, list[Map]] = {}

    for entry in map:
        by_addr.setdefault(entry["address"], []).append(entry)

    conflicts = {addr: entries for addr, entries in by_addr.items() if len(entries) > 1}

    print(f"\n{len(conflicts)} addresses with multiple entries")

    # --- resolve by picking the best label, best size, and determine what it is (function or object) ---

    named_inherited = 0
    size_inherited = 0

    for addr, entries in sorted(by_addr.items()):
        named = [e for e in entries if not is_auto_label(e["label"])]
        sized = [e for e in entries if e["size"] > 0]

        best_label = named[0]["label"] if named else entries[0]["label"]
        best_size = sized[0]["size"] if sized else 0

        # kind is inherited from entries that actually know (symbol/relF have real types)
        # linker entries are "unknown", gets overridden
        # if no entry has a known kind then default to data
        known_kinds = [e["kind"] for e in entries if e["kind"] != "unknown"]
        best_kind: Literal["function", "data"] = (
            "function" if "function" in known_kinds else "data"
        )

        if named and any(is_auto_label(e["label"]) for e in entries):
            named_inherited += 1

        if best_size > 0 and any(e["size"] == 0 for e in entries):
            size_inherited += 1

        resolved.append(
            {
                "address": addr,
                "label": normalize_label(best_label, addr, best_kind),
                "size": best_size,
                "kind": best_kind,
            }
        )

    # --- functions with size 0 get retyped, it can happen but as of now it doesn't seem to be happening ---

    retyped = 0
    for entry in resolved:
        if entry["kind"] == "function" and entry["size"] == 0:
            entry["kind"] = "data"
            retyped += 1

    auto_remaining = sum(1 for e in resolved if e["label"].startswith("fn_") or e["label"].startswith("d_"))

    print(f"\n{len(resolved)} resolved unique addresses")
    print(f"  {named_inherited} auto-labels replaced by named labels")
    print(f"  {size_inherited} sizes inherited from conflicts")
    if retyped > 0:
        print(f"  {retyped} zero-size functions retyped to data")
    print(f"  {auto_remaining} still unnamed (normalized to fn_/d_XXXXXXXX)")

    funcs = sum(1 for e in resolved if e["kind"] == "function")
    data = sum(1 for e in resolved if e["kind"] == "data")
    print(f"  {funcs} .text entries, {data} .data entries")

    return resolved

# --- output -----------------------------------------------------------------

def output_dolphin_map(resolved: list[ResolvedMap], version: Version):
    filename = f"{GAME_IDS[version]}.map"

    text_entries = [e for e in resolved if e["kind"] == "function"]
    data_entries = [e for e in resolved if e["kind"] == "data"]

    lines: list[str] = []

    lines.append(".text section layout")
    for entry in text_entries:
        addr = entry["address"]
        size = entry["size"]
        label = entry["label"]
        lines.append(f"{addr:08x} {size:06x} {addr:08x} 0 {label}")

    lines.append(".data section layout")
    for entry in data_entries:
        addr = entry["address"]
        size = entry["size"]
        label = entry["label"]
        lines.append(f"{addr:08x} {size:06x} {addr:08x} 0 {label}")

    with open(filename, "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"\nwrote {len(text_entries)} .text + {len(data_entries)} .data = {len(text_entries) + len(data_entries)} symbols to {filename}")

# --- main -------------------------------------------------------------------

def main() -> None:

    for version in VERSIONS:
        print(f'--- GENERATING SYMBOL MAP FOR {version} -----------------------------')
        symbols = contents(path_symbols(version))
        linker_script = contents(path_linker_script(version))
        relF = contents(path_relF(version))

        resolved = merge(symbols, linker_script, relF, version)
        output_dolphin_map(resolved, version)
        print('')
        print(f'--- FINISHED GENERATING SYMBOL MAP FOR {version} -----------------------------')
        print('')

main()
