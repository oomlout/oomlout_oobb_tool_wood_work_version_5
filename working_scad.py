import copy
import oobb
import yaml
import os
import scad_help

def main(**kwargs):
    make_scad(**kwargs)

def make_scad(**kwargs):
    typ = scad_help.get_typ(**kwargs)
    oomp_mode = "project"
    #oomp_mode = "oobb"
    filt = ""
    build_variables = scad_help.get_build_variables(typ, filter=filt)
    if True:
        kwargs.setdefault("filter", build_variables["filter"])
        kwargs.setdefault("save_type", build_variables["save_type"])
        kwargs.setdefault("navigation", build_variables["navigation"])
        kwargs.setdefault("overwrite", build_variables["overwrite"])
        # Allow the part to request nominal CAD alongside the print geometry.
        kwargs.setdefault("default_modes", build_variables["modes"])
        kwargs["oomp_mode"] = oomp_mode
        kwargs["oomp_run"] = build_variables["oomp_run"]
    kwargs["parts"] = get_parts(kwargs, oomp_mode)

    scad_help.make_parts(**kwargs)

    if kwargs["navigation"]:
        oobb_style = False  
        sort = scad_help.get_navigation_sort(oobb_style=oobb_style)
        scad_help.generate_navigation(sort=sort)

def get_parts(kwargs, oomp_mode):
    import working_cad
    ddict_parts = []

    #load parts from parts/folder/working.yaml
    parts_directory = os.path.join(os.path.dirname(__file__), "parts")
    if not os.path.isdir(parts_directory):
        return ddict_parts

    for folder in os.listdir(parts_directory):
        folder_path = os.path.join(parts_directory, folder)
        if not os.path.isdir(folder_path):
            continue

        working_yaml_path = os.path.join(folder_path, "working.yaml")
        if not os.path.isfile(working_yaml_path):
            continue

        with open(working_yaml_path, "r", encoding="utf-8") as infile:
            loaded_part = yaml.safe_load(infile)

        if not isinstance(loaded_part, dict):
            continue

        oobb_details = loaded_part.get("oobb_details")
        if not isinstance(oobb_details, dict):
            continue

        if not working_cad.enabled(oobb_details, "scad"):
            continue
        part = loaded_part

        part_kwargs = copy.deepcopy(kwargs)
        part_kwargs.update(copy.deepcopy(loaded_part.get("kwargs", {})))
        part_kwargs.update(copy.deepcopy(oobb_details))
        part_kwargs.setdefault("modes", part_kwargs.pop("default_modes", ["3dpr"]))
        for key in ("modes", "save_type", "overwrite", "filter", "navigation", "oomp_run"):
            if key in kwargs:
                part_kwargs[key] = copy.deepcopy(kwargs[key])
        part["kwargs"] = working_cad.geometry_parameters(part_kwargs)
        part["oobb_name"] = part.get("oobb_name", oobb_details.get("oobb_name", oobb_details.get("oobb_type", "default")))

        if oomp_mode == "oobb":
            part["kwargs"]["oomp_size"] = part["oobb_name"]

        ddict_parts.append(part)


    return ddict_parts

def get_drill_guide(thing, **kwargs):
    drill_bit_size = kwargs.get("drill_bit_size", 2)
    guide_size_diameter = kwargs.get("guide_size_diameter", 6)
    guide_depth = kwargs.get("guide_depth", 6)
    collar_diameter = kwargs.get("collar_diameter", 20)
    collar_depth = kwargs.get("collar_depth", 10)
    bevel_depth = kwargs.get("bevel_depth", 0.5)
    bevel_radius = kwargs.get("bevel_radius", 0.5)
    bit_clearance = kwargs.get("bit_clearance", 0.2)
    nut_side = kwargs.get("nut_side", "right")
    nut_offset = kwargs.get("nut_offset", (collar_diameter + drill_bit_size) / 4)
    x, y, z = kwargs.get("pos", [0, 0, 0])
    overlap = kwargs.get("overlap", 0.1)

    bore = drill_bit_size + bit_clearance
    if not (0 < drill_bit_size <= bore < guide_size_diameter < collar_diameter and guide_depth > 0):
        raise ValueError("Check bit clearance, guide diameter, collar diameter and guide depth")
    guide_radius = guide_size_diameter / 2
    if not (0 < bevel_depth <= guide_depth and 0 < bevel_radius < guide_radius - bore / 2):
        raise ValueError("The bevel must fit the guide and leave material around the print bore")
    if nut_side not in ("left", "right"):
        raise ValueError("nut_side must be left or right")
    nut_half_depth = oobb.gv("nut_depth_m3", "3dpr") / 2
    if not bore / 2 + nut_half_depth < nut_offset < collar_diameter / 2 - nut_half_depth:
        raise ValueError("The M3 pocket needs walls between the bore and collar rim")
    if collar_depth <= 3 ** 0.5 * oobb.gv("nut_radius_m3", "3dpr"):
        raise ValueError("The collar must enclose both flats of the M3 nut")

    # Print on the broad collar face. The overlap leaves the exposed guide length unchanged.
    screw_z = z + collar_depth / 2
    oobb.append_full(thing, type="positive", shape="oobb_cylinder",
                     pos=[x, y, z], zz="bottom", radius=collar_diameter / 2, depth=collar_depth)
    # The guide's bottom in use is the upward-facing tip in print orientation.
    straight_depth = guide_depth - bevel_depth
    oobb.append_full(thing, type="positive", shape="oobb_cylinder",
                     pos=[x, y, z + collar_depth - overlap], zz="bottom",
                     radius=guide_radius, depth=straight_depth + overlap)
    oobb.append_full(thing, type="positive", shape="oobb_cylinder",
                     pos=[x, y, z + collar_depth + straight_depth], zz="bottom",
                     radius_1=guide_radius, radius_2=guide_radius - bevel_radius, depth=bevel_depth)

    # Stop the radial passage on the centreline, leaving the opposite wall intact.
    oobb.append_full(thing, type="negative", shape="oobb_hole", radius_name="m3",
                     pos=[x, y, screw_z], rot=[0, 90, 0], depth=collar_diameter / 2 + overlap)

    # Local X is the loading direction, local Z is the screw axis. The OOBB
    # "side" channel fits across flats. "left"/"right" cut across corners.
    angle = -90 if nut_side == "right" else 90
    for mode in ("3dpr", "true"):
        diameter = bore if mode == "3dpr" else drill_bit_size
        oobb.append_full(thing, type="negative", shape="oobb_hole", mode=mode,
                         pos=[x, y, z - overlap], radius=diameter / 2,
                         depth=collar_depth + guide_depth + 2 * overlap)
        oobb.append_full(thing, type="negative", shape="oobb_nut", mode=mode,
                         pos=[x + nut_offset, y, screw_z], rot=[90, 0, angle],
                         radius_name="m3", zz="middle", depth=oobb.gv("nut_depth_m3", mode),
                         clearance="side", clearance_side_length=collar_diameter / 2 + overlap)


def get_base(thing, **kwargs):

    prepare_print = kwargs.get("prepare_print", False)
    width = kwargs.get("width", 1)
    height = kwargs.get("height", 1)
    depth = kwargs.get("depth", 3)                    
    rot = kwargs.get("rot", [0, 0, 0])
    pos = kwargs.get("pos", [0, 0, 0])
    extra = kwargs.get("extra", "")
    


    #add plate
    if True:
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "positive"
        p3["shape"] = f"oobb_plate"    
        p3["depth"] = depth
        #p3["holes"] = True         uncomment to include default holes
        #p3["m"] = "#"
        pos1 = copy.deepcopy(pos)         
        p3["pos"] = pos1
        oobb.append_full(thing,**p3)
    
    #add holes seperate
    if True:
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "p"
        p3["shape"] = f"oobb_holes"
        p3["both_holes"] = True  
        p3["depth"] = depth
        p3["holes"] = "perimeter"
        #p3["m"] = "#"
        pos1 = copy.deepcopy(pos)         
        p3["pos"] = pos1
        oobb.append_full(thing,**p3)

    #add a test screw_countersunk
    if True:
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "p"
        p3["shape"] = f"screw_countersunk"
        p3["depth"] = depth
        p3["radius_name"] = "m3"
        pos1 = copy.deepcopy(pos)         
        pos1[2] += depth
        p3["pos"] = pos1
        p3["m"] = "#"
        oobb.append_full(thing,**p3)

    if prepare_print:
        scad_help.prepare_base_for_print(thing, pos, **kwargs)

def get_hole_cover(thing, **kwargs):

    prepare_print = kwargs.get("prepare_print", False)
    width = kwargs.get("width", 1)
    height = kwargs.get("height", 1)
    depth = kwargs.get("depth", 3)                    
    rot = kwargs.get("rot", [0, 0, 0])
    pos = kwargs.get("pos", [0, 0, 0])
    extra = kwargs.get("extra", "")
    
    diameter = kwargs.get("diameter", 10)
    clearance = kwargs.get("clearance", 0.5)
    thickness_wall = 2
    depth_taper = 3
    depth_top = 2
    diameter_top_extra = 10
    radius_gap=6
    diameter_top_taper = 5

    #add cylinder
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "positive"
    p3["shape"] = f"oobb_cylinder"    
    dep = depth - depth_taper 
    p3["depth"] = dep
    p3["radius"] = (diameter-clearance)/2
    #p3["m"] = "#"
    pos1 = copy.deepcopy(pos)         
    pos1[2] += depth_taper + dep/2
    p3["pos"] = pos1
    oobb.append_full(thing,**p3)
    
    #add cylinder taper using radius_1 and radius_2
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "positive"
    p3["shape"] = f"oobb_cylinder"
    p3["depth"] = depth_taper
    p3["radius_2"] = (diameter-clearance)/2
    p3["radius_1"] = (diameter+clearance-thickness_wall)/2    
    #p3["m"] = "#"
    pos1 = copy.deepcopy(pos)
    pos1[2] += depth_taper/2
    p3["pos"] = pos1
    oobb.append_full(thing,**p3)

    #add top cylinder
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "positive"
    p3["shape"] = f"oobb_cylinder"
    p3["depth"] = depth_top
    dia = diameter+diameter_top_extra
    p3["radius_2"] = (dia-diameter_top_taper)/2
    p3["radius_1"] = (dia)/2
    #p3["m"] = "#"
    pos1 = copy.deepcopy(pos)
    pos1[2] += depth-depth_top/2
    p3["pos"] = pos1
    oobb.append_full(thing,**p3)

    

    #add hole
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "negative"
    p3["shape"] = f"oobb_cylinder"
    p3["depth"] = depth - depth_top/2
    p3["radius"] = (diameter+clearance-thickness_wall)/2    

    pos1 = copy.deepcopy(pos)
    pos1[2] += depth/2 - depth_top/2
    p3["pos"] = pos1
    #p3["m"] = "#"
    oobb.append_full(thing,**p3)

    
    #diameter_top 30
    #add hole_top
    diameter_top_hole = 30
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "negative"
    p3["shape"] = f"oobb_cylinder"
    p3["depth"] = depth_top
    p3["radius"] = (diameter_top_hole)/2
    pos1 = copy.deepcopy(pos)
    pos1[2] += depth - depth_top/2

    p3["pos"] = pos1
    p3["m"] = "#"
    oobb.append_full(thing,**p3)

    pos1 = copy.deepcopy(pos)
    pos1[1] += 100



    if prepare_print:
        scad_help.prepare_base_for_print(thing, pos, **kwargs)

    
def get_plate(thing, **kwargs):

    prepare_print = kwargs.get("prepare_print", False)
    width = kwargs.get("width", 1)
    height = kwargs.get("height", 1)
    depth = kwargs.get("depth", 3)
    rot = kwargs.get("rot", [0, 0, 0])
    pos = kwargs.get("pos", [0, 0, 0])
    extra = kwargs.get("extra", "")



    #add plate
    if True:
        if width == 1 and height == 1:
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = f"oobb_plate"
            p3["depth"] = depth
            #p3["holes"] = True         uncomment to include default holes
            #p3["m"] = "#"
            pos1 = copy.deepcopy(pos)
            p3["pos"] = pos1
            oobb.append_full(thing,**p3)
        else:
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = f"oobb_rounded_rectangle_rounded"
            wid = (width *15)-1
            hei = (height *15)-1
            dep = depth
            size = [wid, hei, dep]
            p3["radius_rounded"] = 1.5
            p3["size"] = size
            #p3["holes"] = True         uncomment to include default holes
            #p3["m"] = "#"
            pos1 = copy.deepcopy(pos)
            p3["pos"] = pos1
            oobb.append_full(thing,**p3)

    #add holes seperate
    if True:
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "p"
        p3["shape"] = f"oobb_holes"
        p3["both_holes"] = True
        p3["depth"] = depth
        p3["holes"] = "all"
        #p3["m"] = "#"
        pos1 = copy.deepcopy(pos)
        p3["pos"] = pos1
        oobb.append_full(thing,**p3)

    if prepare_print:
        scad_help.prepare_base_for_print(thing, pos, **kwargs)


if __name__ == '__main__':
    main()
