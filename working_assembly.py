"""Publish the actual guide with illustrated hardware, an A4 book and an offline viewer."""
import copy
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont
import yaml

from guide_catalogue import PROJECT_URL, ROOT, records, title, viewer_url, write_file
from oomp_labels import printed_codes, digest_for
from presentation import assembly_booklet, assembly_viewer
import working_fit
import working_printed_pieces as pieces

STUDIO = ROOT / "presentation"


def prepare_scene(**kwargs):
    folder = kwargs["folder"]
    part = kwargs["part"]
    scratch = kwargs["scratch"]
    output = kwargs["output"]
    recipe = part["assembly_details"]
    meshes = working_fit.geometry(folder=folder, part=part)
    checks = working_fit.verify(meshes=meshes, steps=recipe["steps"])
    colors = {
        "guide": [0.0, 0.44, 0.47],
        "screw": [0.042, 0.046, 0.05],
        "nut": [0.46, 0.48, 0.51],
        "shank": [0.28, 0.32, 0.36],
    }
    side = -1 if part["oobb_details"]["nut_side"] == "right" else 1
    items = []
    views = []
    for key, mesh in meshes.items():
        path = folder / "3dpr.stl"
        if key != "guide":
            path = scratch / f"{key}.stl"
            mesh.export(path)
        items.append({
            "key": key,
            "source": str(path),
            "pos": [0, 0, 0],
            "color": colors[key],
            "metallic": 0 if key == "guide" else 0.7,
        })
        views.append({"name": "part_" + key, "show": [key]})
    steps = []
    added = []
    exploded = {}
    for number, spec in enumerate(recipe["steps"], 1):
        step = copy.deepcopy(spec)
        step.update(number=number, key=f"step_{number:02d}", loose_parts={})
        for key in step["add"]:
            step["loose_parts"][key] = 1
            added.append(key)
        steps.append(step)
        views.append({"name": step["key"], "show": list(added), "move": step.get("move", {})})
        exploded.update(step.get("move", {}))
    if sorted(added) != sorted(meshes) or sorted(added) != sorted(recipe["inventory"]):
        raise ValueError("Each item must be introduced exactly once")
    views.append({"name": "book_cover", "show": added})
    views.append({"name": "exploded", "show": added, "move": exploded})
    job = dict(output=str(output), items=items, views=views, eye=[0.95, side * 0.76, 0.56])
    return job, steps, checks


def run_blender(**kwargs):
    job = kwargs["job"]
    scratch = kwargs["scratch"]
    stamp = scratch / "render_hashes.json"
    paths = [Path(job["output"]) / (view["name"]+".png") for view in job["views"]]
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    sources = {item["source"]:digest(Path(item["source"])) for item in job["items"]}
    fingerprint = hashlib.sha256(json.dumps([job, sources, digest(STUDIO/"render_guide.py")],
                                            sort_keys=True).encode()).hexdigest()
    previous = json.loads(stamp.read_bytes()) if stamp.exists() else {}
    if previous.get("fingerprint") == fingerprint and all(
            p.is_file() and previous["images"].get(p.name) == digest(p) for p in paths):
        print(f"Verified {len(paths)} cached Blender views", flush=True)
        return
    executable = kwargs.get("blender") or os.environ.get("BLENDER_EXE") or shutil.which("blender")
    if not executable:
        installed = sorted(Path("C:/Program Files/Blender Foundation").glob("Blender */blender.exe"))
        if not installed:
            raise FileNotFoundError("Put Blender on PATH or set BLENDER_EXE")
        executable = str(installed[-1])
    job_path = scratch / "render.json"
    write_file(job_path, json.dumps(job, indent=2))
    log = scratch / "blender.log"
    command = [executable, "--background", "--factory-startup", "--python-exit-code", "1",
               "--python", str(STUDIO / "render_guide.py"), "--", str(job_path)]
    with log.open("w", encoding="utf-8") as handle:
        result = subprocess.run(command, stdout=handle, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"Blender failed. See {log}")
    for path in paths:
        with Image.open(path) as image:
            if not image.getchannel("A").getbbox():
                raise ValueError(f"Empty render at {path}")
    write_file(stamp, json.dumps(dict(fingerprint=fingerprint, images={p.name:digest(p) for p in paths})))


def presentation_sheet(**kwargs):
    raw = kwargs["raw"]
    title = kwargs["title"]
    sheet = Image.new("RGB", (1280, 650), "#f6f4ef")
    draw = ImageDraw.Draw(sheet)
    for column, (stem, label) in enumerate([("book_cover", "Assembled"), ("exploded", "Exploded")]):
        with Image.open(raw / (stem + ".png")) as image:
            image = image.convert("RGBA")
            image = image.crop(image.getchannel("A").getbbox())
            image.thumbnail((588, 474), Image.Resampling.LANCZOS)
            sheet.paste(image, (320 + 640 * column - image.width // 2, 328 - image.height // 2), image)
        draw.text((28 + 640 * column, 594), label, fill="#293838", font=ImageFont.load_default(size=23))
    draw.text((28, 22), title, fill="#203535", font=ImageFont.load_default(size=32))
    return sheet


def write_png(path, image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    write_file(path, buffer.getvalue())


def digest(path):
    data = path.read_bytes()
    if path.suffix in {".py", ".yaml", ".svg", ".txt", ".html", ".scad", ".json"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def source_hashes(folder):
    paths = []
    for pattern in ("working_*.py", "action_make_all.py", "working.py", "guide_catalogue.py",
                    "oomp_labels.py", "bip_39_wordlist.txt", "scad_help.py", "presentation/*.py",
                    "presentation/*.html", "source_file/assembly/*.svg", "source_file/print_profiles/*.3mf",
                    "components/print_profiles/*.py", f"config/part_details/{folder.name}/working.yaml",
                    f"parts_source/{folder.name}/working.yaml"):
        paths.extend(sorted(ROOT.glob(pattern)))
    for name in ("3dpr.stl", "3dpr.scad", "working.yaml", "pieces.json", "working.3mf"):
        paths.append(folder / name)
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def inventory_for(**kwargs):
    folder = kwargs["folder"]
    part = kwargs["part"]
    steps = kwargs["steps"]
    raw = kwargs["raw"]
    inventory = {}
    for step in steps:
        for key in step["add"]:
            item = copy.deepcopy(part["assembly_details"]["inventory"][key])
            item.update(key=key, step=step["number"])
            if item["quantity"] != 1:
                raise ValueError(f"Expected one {key}")
            if key == "guide":
                specs = []
                specs.append(dict(role=key, index=item["index"], name=item["name"], step=item["step"]))
                rows = pieces.describe(folder, specs)
                row, = rows
                leaf = folder / row["folder"]
                for ext in ("scad", "stl", "png"):
                    source = raw / "part_guide.png" if ext == "png" else folder / f"3dpr.{ext}"
                    write_file(leaf / f"3dpr.{ext}", source.read_bytes())
                    row[ext + "_sha256"] = digest(source)
                row["usage"] = "Print one guide with the broad face of the collar on the bed."
                write_file(leaf / "piece.yaml", yaml.safe_dump(row, sort_keys=False))
                pieces.write_exports(folder, rows)
                item.update(pieces.book_part(row, PROJECT_URL), plate=1, md5=part["md5"],
                            md5_url=row["links"]["md5"], oomp_url=row["links"]["oomp"],
                            bip_url=row["links"]["bip"])
            else:
                item["md5"] = digest_for(item["id"])
                code, phrase = printed_codes(item)
                item.update(md5_6_alpha=code, short_label="oom.lt/a/" + code,
                            short_url="https://oom.lt/a/" + code, bip_url="https://oom.lt/bip/" + phrase)
                if item["catalogue"] == "project":
                    item["identity_source"] = f"{PROJECT_URL}/tree/main/parts/{folder.name}/assembly/{item['id']}"
                    reference = folder / "assembly" / item["id"]
                    write_file(reference / "README.md", f"# {item['name']}\n\n"
                               "Project-local reference for checking the smooth shank diameter. "
                               "The illustration omits flutes and shows a shortened length. "
                               "Use the loose bit for a static fit check. Only the collar and guide are printed.\n")
                else:
                    item["identity_source"] = f"https://github.com/oomlout/{item['catalogue']}/tree/main/parts/{item['id']}"
            inventory[key] = item
    return inventory


def build(**kwargs):
    folder = kwargs["folder"]
    part = kwargs["part"]
    d = part["oobb_details"]
    name = f"{d['drill_bit_size']:g} mm drill guide"
    scratch = ROOT / "build" / folder.name
    output = scratch / "assembly"
    raw = output / "render/raw"
    raw.mkdir(parents=True, exist_ok=True)
    job, steps, checks = prepare_scene(folder=folder, part=part, scratch=scratch, output=raw)
    run_blender(job=job, scratch=scratch, blender=kwargs.get("blender"))
    inventory = inventory_for(folder=folder, part=part, steps=steps, raw=raw)
    book = {
        "cover_title": name,
        "cover_subtitle": f"Ø{d['guide_size_diameter']:g} mm guide / {d['guide_depth']:g} mm projection / Ø{d['collar_diameter']:g} mm collar",
        "project_name": PROJECT_URL.rsplit("/", 1)[1],
        "viewer_url": viewer_url(folder),
        "holder_url": f"{PROJECT_URL}/tree/main/parts/{folder.name}",
        "parts_title": "Parts",
        "project_url": PROJECT_URL,
        "logo_svg": "source_file/assembly/oomlout-LOGO-unshaded-vector.svg",
        "logo_symbol_subpaths": 3,
        "details_title": "Print and check the fit",
        "details": [
            "Print one guide at 100% with the broad collar face on the bed. Clear the bore, slot and screw hole.",
            f"The printed bore is Ø{d['drill_bit_size'] + d['bit_clearance']:g} mm. The grey cylinder represents only the smooth part of the drill bit.",
            *[f"{step['number']}. {step['action']}" for step in steps],
            "Static fit check only. The printed fit, thread engagement and retention during rotation have not been tested.",
        ],
        "summary_title": "Printed piece",
        "hardware_title": "Bit and hardware",
        "summary_view": "book_cover",
        "signature_pages": 4,
        "summary_step": True,
        "viewer_layout": "a4-landscape-four-step",
    }
    data = {
        "source_hashes": source_hashes(folder),
        "configuration_title": name,
        "style": part["assembly_details"]["style"],
        "book": book,
        "parts": inventory,
        "steps": steps,
        "printed_keys": ["guide"],
        "physical_item_count": len(inventory),
        "print_layout_sha256": digest(folder / "3dpr.stl"),
        "intersections_mm3": checks,
    }
    assembly_booklet.publish(output=output, data=data)
    assembly_booklet.review_outputs(output=output, data=data)
    buffer = io.StringIO(newline="")
    columns = ["key", "name", "quantity", "id", "md5", "md5_6_alpha", "short_url", "identity_source", "index", "plate", "step",
               "bip_url", "md5_url", "oomp_url", "catalogue"]
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(inventory.values())
    write_file(output / "parts.csv", buffer.getvalue().encode("utf-8-sig"))
    assembly_viewer.publish(output=output, data=data)
    assembly = folder / "assembly"
    for name in ("assembly_instructions.pdf", "assembly_instructions.html", "assembly_manifest.json",
                 "contact_sheet.png", "validation.json", "parts.csv"):
        write_file(assembly / name, (output / name).read_bytes())
    for step in steps:
        card = Path("cards") / f"{step['key']}.png"
        write_file(assembly / card, (output / card).read_bytes())
    sheet = presentation_sheet(raw=raw, title=name)
    write_png(folder / "3dpr_presentation.png", sheet)
    sheet.thumbnail((480, 480), Image.Resampling.LANCZOS)
    write_png(folder / "studio_thumbnail.png", sheet)


def main(**kwargs):
    selected = kwargs.get("filter", "")
    for folder, part in records(filter=selected):
        print(f"Illustrating {title(part)}", flush=True)
        build(folder=folder, part=part, blender=kwargs.get("blender"))


if __name__ == "__main__":
    main()
