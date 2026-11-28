#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Copy the complete frozen circuit; correct only its board thickness to 0.6 mm.

No placement solution is applied and no physical dielectric stack is invented.
Run after scripts/env.sh with the local KiCad Python environment.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pcbnew as p

from kicad_sexpr import parse, children, child, emit


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "hardware/v10/research/molex-camera-candidate"
OUTPUT = ROOT / "hardware/v10/research/nrf9151-packing-extension/spacing-candidate"
OLD_NAME = "rehber-molex-camera"
NAME = "rehber-v11-spacing"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    assert (OUTPUT / "problem.json").exists() and (OUTPUT / "spacing-revision.json").exists()
    protected = [OUTPUT / name for name in ("problem.json", "spacing-revision.json", "initial-hint.json")]
    protected_hashes = {str(path.relative_to(ROOT)): sha(path) for path in protected}
    inputs = {}
    generated = []

    def remember(path):
        inputs[str(path.relative_to(ROOT))] = sha(path)

    def copy_file(source, destination):
        remember(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source.read_bytes())
        assert sha(source) == sha(destination)
        generated.append(destination)

    remember(Path(__file__))
    remember(ROOT / "scripts/common/kicad_sexpr.py")
    mechanical = ROOT / "mechanical/v11/interface.json"
    controls = ROOT / "mechanical/v11/nrf9151-controls/rehber_controls.scad"
    remember(mechanical)
    remember(controls)
    mechanical_board = read(mechanical)["board"]
    assert mechanical_board["z"] == 2.6 and mechanical_board["thickness"] == 0.6
    assert mechanical_board["layers_target"] == 6
    assert "translate([0,0,2.6])linear_extrude(.6)" in controls.read_text(encoding="utf-8")
    remember(SOURCE / "design.json")
    design = {row["ref"]: row for row in read(SOURCE / "design.json")}
    assert len(design) == 238

    for source in sorted(SOURCE.glob("*.kicad_sym")):
        copy_file(source, OUTPUT / source.name)
    sheets = sorted(SOURCE.glob("*.kicad_sch"))
    for source in sheets:
        remember(source)
        target_name = NAME + ".kicad_sch" if source.stem == OLD_NAME else source.name
        text = source.read_text(encoding="utf-8").replace(OLD_NAME, NAME)
        target = OUTPUT / target_name
        target.write_text(text, encoding="utf-8")
        generated.append(target)
        assert target.read_text(encoding="utf-8").replace(NAME, OLD_NAME) == source.read_text(encoding="utf-8")
    copy_file(SOURCE / (OLD_NAME + ".kicad_pro"), OUTPUT / (NAME + ".kicad_pro"))
    rules = SOURCE / (OLD_NAME + ".kicad_dru")
    if rules.exists():
        copy_file(rules, OUTPUT / (NAME + ".kicad_dru"))

    # Local copies of every listed native footprint library make these table
    # paths independent of the source folder depth. No library geometry changes.
    footprint_count = 0
    remember(SOURCE / "fp-lib-table")
    table = parse((SOURCE / "fp-lib-table").read_text(encoding="utf-8"))
    for lib in children(table, "lib"):
        name = child(lib, "name")[1]
        old_uri = child(lib, "uri")[1]
        origin = Path(old_uri.replace("${KIPRJMOD}", str(SOURCE))).resolve()
        assert origin.is_dir(), origin
        destination = OUTPUT / "footprints" / (name + ".pretty")
        for source in sorted(origin.glob("*.kicad_mod")):
            copy_file(source, destination / source.name)
            footprint_count += 1
        assert destination.is_dir()
        child(lib, "uri")[1] = "${KIPRJMOD}/footprints/" + name + ".pretty"
    (OUTPUT / "fp-lib-table").write_text(emit(table) + "\n", encoding="utf-8")
    generated.append(OUTPUT / "fp-lib-table")
    remember(SOURCE / "sym-lib-table")
    symbols = parse((SOURCE / "sym-lib-table").read_text(encoding="utf-8"))
    for lib in children(symbols, "lib"):
        origin = Path(child(lib, "uri")[1].replace("${KIPRJMOD}", str(SOURCE))).resolve()
        destination = OUTPUT / origin.name
        assert destination.is_file() and sha(destination) == sha(origin)
        child(lib, "uri")[1] = "${KIPRJMOD}/" + origin.name
    (OUTPUT / "sym-lib-table").write_text(emit(symbols) + "\n", encoding="utf-8")
    generated.append(OUTPUT / "sym-lib-table")

    source_board = SOURCE / (OLD_NAME + ".kicad_pcb")
    remember(source_board)
    source_text = source_board.read_text(encoding="utf-8")
    pattern = r"(\(general\s*\(thickness\s+)1\.6(\))"
    target_text, changes = re.subn(pattern, r"\g<1>0.6\2", source_text)
    assert changes == 1
    assert target_text.replace("(thickness 0.6)", "(thickness 1.6)", 1) == source_text
    assert "(stackup" not in target_text
    target_board = OUTPUT / (NAME + ".kicad_pcb")
    target_board.write_text(target_text, encoding="utf-8")
    generated.append(target_board)

    # Native readback plus exact text comparison prevents unintended footprint,
    # copper, net, layer, zone, pose or UUID changes during the thickness repair.
    before = p.LoadBoard(str(source_board))
    after = p.LoadBoard(str(target_board))
    assert before.GetCopperLayerCount() == after.GetCopperLayerCount() == 6
    assert before.GetDesignSettings().GetBoardThickness() == p.FromMM(1.6)
    assert after.GetDesignSettings().GetBoardThickness() == p.FromMM(0.6)
    assert not list(before.GetTracks()) and not list(after.GetTracks())

    def signature(footprint):
        return (footprint.GetValue(), str(footprint.GetFPID().GetLibNickname()),
                str(footprint.GetFPID().GetLibItemName()), tuple(footprint.GetPosition()),
                footprint.GetLayer(), footprint.GetOrientationDegrees(),
                sorted((pad.GetNumber(), pad.GetNetname(), tuple(pad.GetPosition()),
                        tuple(pad.GetSize()), pad.GetShape(), str(pad.GetLayerSet().FmtHex()))
                       for pad in footprint.Pads()))

    old = {f.GetReference(): f for f in before.GetFootprints()}
    new = {f.GetReference(): f for f in after.GetFootprints()}
    assert set(old) == set(new) == set(design) and len(new) == 238
    assert all(signature(old[ref]) == signature(new[ref]) for ref in new)
    library_paths = {child(lib, "name")[1]: Path(child(lib, "uri")[1].replace("${KIPRJMOD}", str(OUTPUT)))
                     for lib in children(table, "lib")}
    for footprint in new.values():
        lib = str(footprint.GetFPID().GetLibNickname())
        item = str(footprint.GetFPID().GetLibItemName())
        assert (library_paths[lib] / (item + ".kicad_mod")).exists()

    commands = []
    with tempfile.TemporaryDirectory(prefix="rehber-v11-native-", dir="/tmp") as temporary:
        temp = Path(temporary)
        tasks = [
            ["sch", "erc", "--format", "json", "-o", str(temp / "erc.json"), str(OUTPUT / (NAME + ".kicad_sch"))],
            ["sch", "export", "netlist", "--format", "kicadxml", "-o", str(temp / "netlist.xml"), str(OUTPUT / (NAME + ".kicad_sch"))],
            ["pcb", "drc", "--format", "json", "-o", str(temp / "drc.json"), str(target_board)]]
        for args in tasks:
            process = subprocess.run(["kicad-cli", *args], capture_output=True, text=True, timeout=120)
            assert process.returncode == 0, (args, process.returncode, process.stdout, process.stderr)
            commands.append({"operation": " ".join(args[:2]), "returncode": process.returncode,
                             "stdout": process.stdout, "stderr": process.stderr})
        erc, drc = read(temp / "erc.json"), read(temp / "drc.json")
        erc_violations = [row for sheet in erc["sheets"] for row in sheet["violations"]]
        assert not erc_violations, erc_violations
        xml = ET.parse(temp / "netlist.xml").getroot()
        components = {row.get("ref"): row for row in xml.findall("components/comp")}
        nets = {(node.get("ref"), node.get("pin")): net.get("name")
                for net in xml.findall("nets/net") for node in net.findall("node")}
        assert set(components) == set(new)
        connected = set()
        connected_copper_pads = 0
        total_pad_items = 0
        for ref, footprint in new.items():
            assert footprint.GetValue() == components[ref].findtext("value") == design[ref]["value"]
            assert str(footprint.GetFPID().GetLibNickname()) + ":" + str(footprint.GetFPID().GetLibItemName()) == components[ref].findtext("footprint") == design[ref]["footprint"]
            for pad in footprint.Pads():
                total_pad_items += 1
                number = pad.GetNumber()
                if not number:
                    assert not pad.GetNetname()
                    continue
                net = design[ref]["pins"][number]
                if net:
                    assert nets[ref, number] == pad.GetNetname() == net
                    if pad.GetLayerSet().Contains(p.F_Cu) or pad.GetLayerSet().Contains(p.B_Cu):
                        connected.add((ref, number))
                        connected_copper_pads += 1
                else:
                    assert not pad.GetNetname()
        assert len(connected) == 771 and connected_copper_pads == 785
        report_hashes = {name: sha(temp / name) for name in ("erc.json", "drc.json", "netlist.xml")}

    for rel, digest in inputs.items():
        assert sha(ROOT / rel) == digest, rel
    for rel, digest in protected_hashes.items():
        assert sha(ROOT / rel) == digest, rel
    report = {
        "status": "NATIVE_COPY_AND_THICKNESS_CHECK_PASS_NOT_PLACEMENT_OR_DRC_PASS",
        "root_name": NAME, "kicad_version": p.GetBuildVersion(),
        "components": 238, "physical_footprint_signatures_unchanged": 238,
        "unique_connected_pin_nets": len(connected),
        "numbered_connected_copper_pad_nets": connected_copper_pads,
        "total_native_pad_items_including_paste_and_unconnected": total_pad_items,
        "schematic_sheets_copied": len(sheets),
        "symbol_libraries_copied": len(list(SOURCE.glob("*.kicad_sym"))),
        "footprint_libraries_copied": len(children(table, "lib")),
        "footprint_files_copied": footprint_count,
        "library_paths": "All schematic and footprint libraries resolve locally through ${KIPRJMOD}.",
        "source_board_thickness_mm": 1.6, "candidate_board_thickness_mm": 0.6,
        "copper_layers": 6,
        "board_text_only_change": "general.thickness: 1.6 -> 0.6; every other source board byte preserved.",
        "manufacturer_stackup_defined": False, "stackup_qualified": False,
        "dielectric_thicknesses_or_materials_invented": False,
        "thickness_basis": "mechanical/v11/interface.json pcb thickness0.6 and nrf9151-controls/rehber_controls.scad z2.6 +0.6; target only.",
        "ERC_violations": len(erc_violations),
        "staged_DRC_violations": len(drc["violations"]),
        "DRC_violation_types": dict(Counter(row["type"] for row in drc["violations"])),
        "DRC_violation_severities": dict(Counter(row["severity"] for row in drc["violations"])),
        "unconnected_items": len(drc["unconnected_items"]),
        "tracks": 0, "new_tracking_added": False,
        "ERC_report": erc,
        "DRC_report": drc,
        "temporary_check_report_sha256": report_hashes,
        "check_commands": commands,
        "protected_spacing_inputs_unchanged": protected_hashes,
        "source_sha256": inputs,
        "native_artifact_sha256": {str(path.relative_to(OUTPUT)): sha(path) for path in generated},
        "placement_applied": False, "spacing_budgets_edited": False,
        "full_fit_proven": False, "production_ready": False, "physical_test": False,
        "scope": "Complete original 238-part staged circuit copied with thickness corrected to the mechanical target. No solver placement or local routing coupon is applied. ERC passing does not resolve the reported DRC/unconnected items."
    }
    (OUTPUT / "reports").mkdir(exist_ok=True)
    (OUTPUT / "reports/native-candidate-check.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("status", "components", "unique_connected_pin_nets",
          "numbered_connected_copper_pad_nets", "candidate_board_thickness_mm", "copper_layers",
          "ERC_violations", "staged_DRC_violations", "unconnected_items", "tracks")}))


if __name__ == "__main__":
    main()
