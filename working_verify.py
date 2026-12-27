"""Check the drill guide meshes, printable piece, projects and guide links."""
import argparse
import csv
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import fitz
import numpy as np
import trimesh
import yaml

import subprocess
from guide_catalogue import ROOT, records
from working_assembly import digest, source_hashes
from working_populate import definition
from working_fit import geometry, verify


def metadata(node):
    return {m.get("key"): m.get("value") for m in node.findall("metadata") if m.get("key")}


def plates(folder, *, require_slice):
    data = yaml.safe_load((folder / "plates.yaml").read_bytes())
    reports = {r["file"]:r for r in data.get("slice_validation", [])}
    selection = {}
    for volume in data["files"]:
        archive = folder / volume["file"]
        assert digest(archive) == volume["sha256"]
        with ZipFile(archive) as z:
            xml = ET.fromstring(z.read("Metadata/model_settings.config"))
        objects = {o.get("id"):metadata(o) for o in xml.findall("object")}
        for row, node in zip(volume["plates"], xml.findall("plate"), strict=True):
            assert metadata(node)["plater_name"] == row["name"]
            assert int(metadata(node)["plater_id"]) == row["plate"]
            entries = []
            for child in node.findall("model_instance"):
                obj = objects[metadata(child)["object_id"]]
                entries.append(dict(name=obj["name"], filament=int(obj["extruder"])))
            assert entries == row["objects"] and len(entries) == row["printed_pieces"] == 1
            assert [o["name"] for o in entries] == ["Drill guide"]
            assert row["source_stls"] == [f"parts/{row['part_id']}/3dpr.stl"]
            assert row["source_sha256"] == [digest(ROOT/row["source_stls"][0])]
            assert row["part_id"] not in selection
            selection[row["part_id"]] = row["source_sha256"]
        if require_slice or reports:
            report = reports[volume["file"]]
            assert report["sha256"] == volume["sha256"]
            for row, result in zip(volume["plates"], report["plates"], strict=True):
                assert row["plate"] == result["plate"] and result["objects"] == 1
                assert result["filament_slots"] == [1] and not result["warnings"] and result["gcode_bytes"] > 0
    assert len(selection) == data["total_plates"]
    return selection


def check_prints(folder, part, *, compile_scad):
    spec = definition(identity=folder.name)
    for key, value in spec.items():
        assert value == part["oobb_details"][key], key
    pieces = json.loads((folder / "pieces.json").read_bytes())
    piece, = pieces
    assert piece["step"] == piece["index"] == 1 and piece["role"] == "guide"
    leaf = folder / "part_1"
    assert piece == yaml.safe_load((leaf / "piece.yaml").read_bytes())
    for ext in ("scad", "stl", "png"):
        assert digest(leaf / f"3dpr.{ext}") == piece[ext + "_sha256"]
        if ext != "png":
            assert digest(leaf / f"3dpr.{ext}") == digest(folder / f"3dpr.{ext}")
    for mode in ("3dpr", "true"):
        mesh = trimesh.load_mesh(folder / f"{mode}.stl")
        assert mesh.is_volume and mesh.body_count == 1
        assert np.allclose(mesh.extents, [spec["collar_diameter"]] * 2 + [spec["thickness"]], atol=.001)
        z = spec["thickness"] - spec["bevel_depth"] / 2
        hits, _, _ = mesh.ray.intersects_location([[0, 0, z]], [[1, 0, 0]])
        expected = spec["drill_bit_size"] + (spec["bit_clearance"] if mode == "3dpr" else 0)
        assert np.isclose(hits[:, 0].min() * 2, expected, atol=.001)
        if compile_scad:
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / f"{mode}.scad"
                shutil.copyfile((leaf if mode == "3dpr" else folder) / path.name, path)
                stl = path.with_suffix(".stl")
                subprocess.run(["openscad", "--backend", "CGAL", "--export-format", "binstl",
                                "-o", str(stl), str(path)], check=True)
                test = trimesh.load_mesh(stl)
                assert test.is_volume and np.allclose(mesh.bounds, test.bounds)
                assert np.isclose(mesh.volume, test.volume, atol=.001)
    return pieces


def check_guide(folder, prints):
    guide = folder / "assembly"
    data = json.loads((guide/"assembly_manifest.json").read_bytes())
    validation = json.loads((guide/"validation.json").read_bytes())
    for name, sha in data["source_hashes"].items():
        assert digest(ROOT/name) == sha, name
    assert data["source_hashes"] == source_hashes(folder)
    part = yaml.safe_load((folder / "working.yaml").read_bytes())
    assert data["intersections_mm3"] == verify(meshes=geometry(folder=folder,part=part),
                                               steps=part["assembly_details"]["steps"])
    assert len(data["steps"]) == 4
    assert data["print_layout_sha256"] == digest(folder/"3dpr.stl")
    assert data["book"]["viewer_start"] == "page-01"
    for ext in ("html", "pdf"):
        assert digest(guide/f"assembly_instructions.{ext}") == validation[f"{ext}_sha256"]
    with fitz.open(guide/"assembly_instructions.pdf") as book:
        assert len(book) == 8
        assert "Parts" in book[2].get_text() and "Build notes" in book[5].get_text()
        assert "Sketches" in book[6].get_text()
        assert validation["page_roles"] == ["cover", "details", "parts", "instructions",
                                             "summary", "spacer", "spacer", "back"]
        links = [{link.get("uri") for link in page.get_links()} for page in book]
    with (guide/"parts.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 4 and sum(int(r["quantity"]) for r in rows) == 4
    assert links[2] == {r["identity_source"] for r in rows}
    for row in rows:
        key, step = row["key"], int(row["step"])
        assert data["steps"][step-1]["loose_parts"][key] == int(row["quantity"])
        assert row["identity_source"] in links[3+(step-1)//4]
        assert row["identity_source"].endswith("/"+row["id"])
        if key == "guide":
            piece = prints[int(row["index"])-1]
            assert row["id"] == folder.name+"/"+piece["folder"]
            assert key == piece["role"] and step == piece["step"]


def main(**kwargs):
    compile_scad = kwargs.get("scad", False)
    require_slice = kwargs.get("require_slice", False)
    selected = {}
    for folder, part in records():
        leaf = ROOT.joinpath("navigation_oobb", *(part[f"taxonomy_{n}"] for n in range(1,9)))
        assert folder.name in (leaf/"README.md").read_text(encoding="utf8")
        assert digest(leaf/"3dpr.stl") == digest(folder/"3dpr.stl")
        project = plates(folder, require_slice=require_slice)
        assert list(project) == [folder.name]
        selected.update(project)
        check_guide(folder, check_prints(folder, part, compile_scad=compile_scad))
    assert selected == plates(ROOT/"output/main", require_slice=require_slice)
    docs = [ROOT/"README.md", ROOT/"README_AI.md", ROOT/"output/main/README.md"]
    docs.extend((ROOT/"parts").rglob("*.md"))
    docs.extend((ROOT/"navigation_oobb").rglob("README.md"))
    count = 0
    for doc in docs:
        for link in re.findall(r'(?:\]\(|(?:src|href)=")([^)"]+)', doc.read_text(encoding="utf-8")):
            if not link.startswith(("http:", "https:")):
                assert (doc.parent / unquote(link.split("#")[0])).exists(), (doc,link)
                count += 1
    print("Checked",len(selected),"models and",count,"local links")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scad",action="store_true")
    parser.add_argument("--require-slice",action="store_true")
    main(**vars(parser.parse_args()))
