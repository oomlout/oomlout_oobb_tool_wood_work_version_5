# Woodworking tools

- Use the project_base pipeline for every design. Declare each printable size in
  `working_oomp_populate.py`, materialise its full taxonomy ID through
  `working_oomp.py`, then consume the resulting `parts/<id>/working.yaml` in
  `working_scad.py` and other `working_<function>.py` stages.
- Put editable `**kwargs` defaults at the top of each generation routine.
  Start lists of dictionaries with a named empty list such as `ddict_parts = []`.
  Use a separate `ddict_parts.append(...)` for each entry.
- Wire every generated output into `python action_make_all.py`. Keep this build
  unattended and independent of AI. Publish individual files in the part folder.
  Use the shared OOBB v5 presentation renderer for studio views.
- Run `python -m unittest discover -s tests` and check the generated geometry.
  Distinguish digital checks from physical fit tests.
