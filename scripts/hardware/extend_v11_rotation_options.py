#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Append rigid half-turns to seven asymmetric camera groups, without relaxation.

Run with the repository KiCad environment. The source PCB is read only; native
footprint duplicates are transformed in memory and never saved. Existing option
indices remain stable so previous placement vectors retain their interpretation.
"""
from pathlib import Path
import copy
import hashlib
import json

import pcbnew as p

from placement_origins import allowed_origins


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "hardware/v10/research/molex-camera-candidate"
OUTPUT = ROOT / "hardware/v10/research/nrf9151-packing-extension/rotation-candidate"
TARGETS = tuple(f"U70{i}" for i in range(1, 8))
ANCHOR_UM = 100000


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def half_turn(rect, width, height):
    a, b, c, d = rect
    return [width - c, height - d, width - a, height - b]


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def courtyard(footprint):
    layer = p.B_CrtYd if footprint.GetLayer() == p.B_Cu else p.F_CrtYd
    boxes = [g.GetBoundingBox() for g in footprint.GraphicalItems() if g.GetLayer() == layer]
    assert boxes, footprint.GetReference()
    return [min(q.GetLeft() for q in boxes) // 1000,
            min(q.GetTop() for q in boxes) // 1000,
            -(-max(q.GetRight() for q in boxes) // 1000),
            -(-max(q.GetBottom() for q in boxes) // 1000)]


def main():
    inputs = [SOURCE / "problem.json", SOURCE / "initial-hint.json",
              SOURCE / "rehber-molex-camera.kicad_pcb", SOURCE / "design.json",
              Path(__file__), ROOT / "scripts/common/placement_origins.py"]
    input_hashes = {str(path.relative_to(ROOT)): sha(path) for path in inputs}
    original = read(SOURCE / "problem.json")
    problem = copy.deepcopy(original)
    original_entries = {entry["ref"]: entry for entry in original["entries"]}
    entries = {entry["ref"]: entry for entry in problem["entries"]}
    assert len(entries) == 185 and set(TARGETS) <= set(entries)
    board = p.LoadBoard(str(SOURCE / "rehber-molex-camera.kicad_pcb"))
    native = {f.GetReference(): f for f in board.GetFootprints()}
    design = {part["ref"]: part for part in read(SOURCE / "design.json")}
    assert len(native) == 238 and set(native) == set(design)

    # No group is mechanically anchored, a gap endpoint or an optical/cable
    # reservation. The whole group, including its bypasses, rotates together.
    gap_refs = {ref for rule in original.get("functional_gaps", []) for ref in rule["entries"]}
    assert not set(TARGETS) & gap_refs
    option_map = {}
    for ref in TARGETS:
        entry = entries[ref]
        assert entry.get("region") is None
        assert len(entry["options"]) == 4
        assert [(o["side"], o["rotation"]) for o in entry["options"]] == [
            ("F", 0), ("F", 1), ("B", 0), ("B", 1)]
        assert all(not o["shadows"] and len(o["members"]) == 3 for o in entry["options"])
        option_map[ref] = []
        for source_index, old in enumerate(original_entries[ref]["options"]):
            new = copy.deepcopy(old)
            new["rotation"] = (old["rotation"] + 2) % 4
            for member in new["members"] + new["shadows"]:
                member["rect"] = half_turn(member["rect"], old["w"], old["h"])
                if "absolute_angle" in member:
                    member["absolute_angle"] = (member["absolute_angle"] + 180) % 360
                assert member.get("rotate_relative", False) is False
            new_index = len(entry["options"])
            entry["options"].append(new)
            option_map[ref].append({"source_option": source_index, "new_option": new_index,
                                    "rigid_rotation_degrees": 180,
                                    "result_side": new["side"], "result_rotation": new["rotation"]})
            for point in problem.get("functional_points", {}).values():
                if point.get("entry") == ref:
                    offset = copy.deepcopy(point["options"][source_index])
                    x, y = offset["offset_um"]
                    offset["offset_um"] = [old["w"] - x, old["h"] - y]
                    point["options"].append(offset)

    # Exact preservation checks include every legacy option and all mechanical,
    # height, face, functional, fixed-obstacle and exclusion metadata.
    for ref, entry in entries.items():
        old = original_entries[ref]
        assert entry["options"][:len(old["options"])] == old["options"]
        assert {k: v for k, v in entry.items() if k != "options"} == {
            k: v for k, v in old.items() if k != "options"}
        if ref not in TARGETS:
            assert entry == old
    for key in original:
        if key not in ("entries", "functional_points"):
            assert problem[key] == original[key], key
    covered = []
    for entry in problem["entries"]:
        covered.extend(m["ref"] for m in entry["options"][0]["members"])
    covered.extend(row["ref"] for row in problem["fixed"] if row["ref"] in native)
    assert len(covered) == len(set(covered)) == 238 and set(covered) == set(native)

    def native_snapshot(member):
        footprint = native[member["ref"]].Duplicate()
        board.Add(footprint)
        try:
            if ("B" if footprint.GetLayer() == p.B_Cu else "F") != member["side"]:
                footprint.Flip(footprint.GetPosition(), False)
            footprint.SetOrientation(p.EDA_ANGLE(member["absolute_angle"], p.DEGREES_T))
            left, top, _, _ = courtyard(footprint)
            x, y = member["rect"][:2]
            footprint.Move(p.VECTOR2I((ANCHOR_UM + x + 2 - left) * 1000,
                                      (ANCHOR_UM + y + 2 - top) * 1000))
            bounds = [v - ANCHOR_UM for v in courtyard(footprint)]
            a, b, c, d = member["rect"]
            assert bounds == [a + 2, b + 2, c - 2, d - 2], (member["ref"], bounds)
            pads = []
            for index, pad in enumerate(footprint.Pads()):
                number = pad.GetNumber()
                net = pad.GetNetname()
                if number:
                    assert net == (design[member["ref"]]["pins"][number] or "")
                pads.append({"pad_item": index, "number": number, "net": net,
                             "offset_um": [round(pad.GetPosition().x / 1000) - ANCHOR_UM,
                                           round(pad.GetPosition().y / 1000) - ANCHOR_UM]})
            return {"ref": member["ref"], "side": member["side"],
                    "absolute_angle": member["absolute_angle"],
                    "reservation_rect_um": member["rect"],
                    "native_courtyard_um": bounds, "pad_items": pads}
        finally:
            board.DeleteNative(footprint)

    native_checks = []
    pad_checks = 0
    functional_checks = 0
    for ref in TARGETS:
        for mapping in option_map[ref]:
            old = original_entries[ref]["options"][mapping["source_option"]]
            new = entries[ref]["options"][mapping["new_option"]]
            rectangles = new["members"] + new["shadows"]
            for index, member in enumerate(rectangles):
                a, b, c, d = member["rect"]
                assert 0 <= a < c <= new["w"] and 0 <= b < d <= new["h"]
                assert all(member["side"] != other["side"] or not overlaps(member["rect"], other["rect"])
                           for other in rectangles[index + 1:])
            cells = allowed_origins(problem, entries[ref], new)
            assert cells, (ref, mapping)
            members = []
            for old_member, new_member in zip(old["members"], new["members"]):
                assert old_member["ref"] == new_member["ref"]
                before, after = native_snapshot(old_member), native_snapshot(new_member)
                assert after["native_courtyard_um"] == half_turn(before["native_courtyard_um"], old["w"], old["h"])
                assert len(before["pad_items"]) == len(after["pad_items"])
                for old_pad, new_pad in zip(before["pad_items"], after["pad_items"]):
                    assert (old_pad["pad_item"], old_pad["number"], old_pad["net"]) == (
                        new_pad["pad_item"], new_pad["number"], new_pad["net"])
                    x, y = old_pad["offset_um"]
                    assert new_pad["offset_um"] == [old["w"] - x, old["h"] - y]
                    pad_checks += 1
                    name = new_member["ref"] + ":" + new_pad["number"]
                    point = problem.get("functional_points", {}).get(name)
                    if point is not None:
                        expected = point["options"][mapping["new_option"]]
                        assert expected["offset_um"] == new_pad["offset_um"]
                        assert expected["side"] in (after["side"], int(after["side"] == "B"))
                        functional_checks += 1
                members.append(after)
            native_checks.append({"entry": ref, **mapping, "allowed_origin_cells": len(cells),
                                  "members": members})

    transformed_points = [name for name, point in problem.get("functional_points", {}).items()
                          if point.get("entry") in TARGETS]
    if not transformed_points:
        assert problem["functional_points"] == original["functional_points"]
    assert len(native_checks) == 28 and sum(len(row["members"]) for row in native_checks) == 84
    assert len(list(board.GetFootprints())) == 238
    for path, digest in input_hashes.items():
        assert sha(ROOT / path) == digest, path

    problem["rotation_extension"] = {
        "status": "ADDITIONAL_RIGID_OPTIONS_ONLY_NOT_A_PLACEMENT_SOLUTION",
        "base_problem": str((SOURCE / "problem.json").relative_to(ROOT)),
        "base_problem_sha256": input_hashes[str((SOURCE / "problem.json").relative_to(ROOT))],
        "changed_entries": list(TARGETS), "appended_options": 28,
        "physical_parts": 238, "entries": 185,
        "original_option_indices_unchanged": True,
        "preserved_rules": "All original geometry, margins, fixed regions, exclusions, faces, heights, functional pairs and separations.",
        "option_mapping": option_map,
        "transformed_functional_points": transformed_points,
        "source_sha256": input_hashes,
        "native_PCB_modified": False, "full_fit_proven": False,
        "physical_test": False, "routing_qualified": False}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    write(OUTPUT / "problem.json", problem)
    initial = read(SOURCE / "initial-hint.json")
    placements = copy.deepcopy(initial["placements"])
    assert len(placements) == 185 and {row["ref"] for row in placements} == set(entries)
    hint = {"status": "UNVERIFIED_HINT", "placements": placements,
            "problem_sha256": sha(OUTPUT / "problem.json"),
            "source_hint": str((SOURCE / "initial-hint.json").relative_to(ROOT)),
            "source_hint_sha256": sha(SOURCE / "initial-hint.json"),
            "scope": "Original 185 poses copied unchanged; mutual overlap and functional feasibility are not asserted.",
            "legacy_seed_mapping": "Identity: keep every original ref, option index, x and y. New options are appended only.",
            "full_fit_proven": False, "applied": False}
    write(OUTPUT / "initial-hint.json", hint)
    record = {"status": "PASS", "kicad_version": p.GetBuildVersion(),
              "entries": 185, "physical_parts": 238, "changed_entries": list(TARGETS),
              "original_options_preserved": True, "all_original_rules_preserved": True,
              "new_options": 28, "new_native_member_courtyard_checks": 84,
              "new_native_pad_item_rotation_and_net_checks": pad_checks,
              "transformed_functional_point_names": transformed_points,
              "new_native_functional_point_checks": functional_checks,
              "exact_pad_rotation_tolerance_um": 0,
              "source_PCB_saved_or_modified": False,
              "all_input_hashes_unchanged": True,
              "seed_mapping": "All legacy option indices and coordinates retain their original meaning; 0->4, 1->5, 2->6, 3->7 are the new half-turn alternatives for each target group.",
              "source_sha256": input_hashes,
              "problem_sha256": sha(OUTPUT / "problem.json"),
              "initial_hint_sha256": sha(OUTPUT / "initial-hint.json"),
              "checks": native_checks,
              "full_fit_proven": False, "routing_qualified": False, "physical_test": False}
    write(OUTPUT / "validation.json", record)
    print(json.dumps({key: record[key] for key in ["status", "entries", "physical_parts", "new_options",
          "new_native_member_courtyard_checks", "new_native_pad_item_rotation_and_net_checks",
          "new_native_functional_point_checks", "exact_pad_rotation_tolerance_um", "full_fit_proven"]}))


if __name__ == "__main__":
    main()
