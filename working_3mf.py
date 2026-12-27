"""Build the combined and per-design editable P1S projects."""
import argparse
from pathlib import Path
import sys

import trimesh

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "components/print_profiles"))
from print_projects import publish_print_projects, slice_print_projects
from project_summary import SummaryPlate

from guide_catalogue import records, title

TITLE = "OOBB woodworking tools"


def build_plates(**kwargs):
    kwargs.setdefault("filter", "")
    for folder, record in records(filter=kwargs["filter"]):
        source = folder / "3dpr.stl"
        mesh = trimesh.load_mesh(source)
        if not mesh.is_volume or mesh.body_count != 1 or abs(mesh.bounds[0, 2]) > 0.001:
            raise ValueError(f"Expected one solid with the collar down in {source}")
        yield SummaryPlate(
            folder.name, title(record), [("Drill guide", mesh)],
            [source.relative_to(ROOT).as_posix()],
            "Broad collar down. Keep the centre bore and both side openings clear.",
            keep_layout=True,
        )


def main(**kwargs):
    kwargs.setdefault("filter", "")
    kwargs.setdefault("slice_profiles", False)
    plates = list(build_plates(filter=kwargs["filter"]))
    indexes = publish_print_projects(
        plates=plates, repo_root=ROOT, title=TITLE,
        template=ROOT / "source_file/print_profiles/default.3mf",
        full_catalogue=not kwargs["filter"],
    )
    if kwargs["slice_profiles"]:
        slice_print_projects(indexes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filter", default="")
    parser.add_argument("--slice", action="store_true", dest="slice_profiles")
    main(**vars(parser.parse_args()))
