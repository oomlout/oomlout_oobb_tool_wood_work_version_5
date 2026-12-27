"""Arrange this project in millimetres. The studio supplies the Blender primitives."""
PART = ROOT / "parts" / "oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm"


def arrange(**kwargs):
    bench(82)
    box("Oak sample","oak",(0,0,4),(70,29,8),.45)
    mesh(PART/"3dpr.stl",pos=(0,0,8))
    disc("2 mm bit","steel",(0,0,22),1,33)
    disc("Chuck","dark",(0,0,41),4,10,bevel=.6)
    for x in (-25,-18,-11):
        disc("Pilot hole","ink",(x,0,8.02),1,.05)
    for y in (-1,1):
        box("Pencil line","dark",(0,y*12,8.01),(.13,4,.02))
    hardware("nut3",(4.3,0,13),(0,90,0))
    camera(84,(0,0,18),(.87,-1.55,.72))
