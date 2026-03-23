"""FreeCAD reference manual for LLM tool callers.

Static content tree — no FreeCAD dependency.  Called via the ``manual()``
MCP tool to look up property names, code patterns, and API details on demand.
"""

MANUAL: dict[str, dict] = {
    "primitives": {
        "summary": "Part primitive types and their properties",
        "content": (
            "FreeCAD Part primitives are created with create_object(type, name, properties).\n"
            "All dimensions are in millimeters.  Property names are case-sensitive.\n"
            "\n"
            "Supported types:\n"
            "  Part::Box       — rectangular solid\n"
            "  Part::Cylinder  — cylinder (optionally hollow)\n"
            "  Part::Sphere    — sphere (optionally sectioned)\n"
            "  Part::Cone      — cone or truncated cone\n"
            "  Part::Torus     — torus (donut)\n"
            "\n"
            "Use manual('<TypeId>') for detailed property reference, e.g. manual('Part::Box')."
        ),
        "subtopics": {
            "Part::Box": "Box properties",
            "Part::Cylinder": "Cylinder properties",
            "Part::Sphere": "Sphere properties",
            "Part::Cone": "Cone properties",
            "Part::Torus": "Torus properties",
        },
    },
    "Part::Box": {
        "summary": "Box properties",
        "content": (
            "Part::Box — rectangular solid\n"
            "\n"
            "Properties:\n"
            "  Length  (float, default 10.0)  — size along X axis\n"
            "  Width   (float, default 10.0)  — size along Y axis\n"
            "  Height  (float, default 10.0)  — size along Z axis\n"
            "\n"
            "Example:\n"
            "  create_object('Part::Box', 'Base', {'Length': 80, 'Width': 60, 'Height': 5})"
        ),
    },
    "Part::Cylinder": {
        "summary": "Cylinder properties",
        "content": (
            "Part::Cylinder — cylinder\n"
            "\n"
            "Properties:\n"
            "  Radius   (float, default 2.0)   — outer radius\n"
            "  Height   (float, default 10.0)   — height along Z axis\n"
            "  Angle    (float, default 360.0)  — sweep angle in degrees (for partial cylinders)\n"
            "\n"
            "Example:\n"
            "  create_object('Part::Cylinder', 'Shaft', {'Radius': 5, 'Height': 40})"
        ),
    },
    "Part::Sphere": {
        "summary": "Sphere properties",
        "content": (
            "Part::Sphere — sphere\n"
            "\n"
            "Properties:\n"
            "  Radius  (float, default 5.0)     — sphere radius\n"
            "  Angle1  (float, default -90.0)    — start latitude in degrees\n"
            "  Angle2  (float, default 90.0)     — end latitude in degrees\n"
            "  Angle3  (float, default 360.0)    — sweep angle in degrees\n"
            "\n"
            "Example:\n"
            "  create_object('Part::Sphere', 'Ball', {'Radius': 15})"
        ),
    },
    "Part::Cone": {
        "summary": "Cone properties",
        "content": (
            "Part::Cone — cone or truncated cone\n"
            "\n"
            "Properties:\n"
            "  Radius1  (float, default 2.0)    — bottom radius\n"
            "  Radius2  (float, default 4.0)    — top radius (0 for a point)\n"
            "  Height   (float, default 10.0)   — height along Z axis\n"
            "  Angle    (float, default 360.0)  — sweep angle in degrees\n"
            "\n"
            "Example:\n"
            "  create_object('Part::Cone', 'Funnel', {'Radius1': 20, 'Radius2': 5, 'Height': 30})"
        ),
    },
    "Part::Torus": {
        "summary": "Torus properties and handle recipes",
        "content": (
            "Part::Torus — torus (donut shape)\n"
            "\n"
            "Properties:\n"
            "  Radius1  (float, default 10.0)   — distance from center to tube center\n"
            "  Radius2  (float, default 2.0)    — tube radius\n"
            "  Angle1   (float, default -180.0) — start tube angle\n"
            "  Angle2   (float, default 180.0)  — end tube angle\n"
            "  Angle3   (float, default 360.0)  — sweep angle\n"
            "\n"
            "Default orientation: lies flat in XY plane, centered at origin.\n"
            "Angle3 sweeps counterclockwise from +X when viewed from above.\n"
            "\n"
            "For a half-torus (C-shape / handle), set Angle3=180.\n"
            "\n"
            "Common recipes:\n"
            "\n"
            "  Flat ring:\n"
            "    create_object('Part::Torus', 'Ring', {'Radius1': 20, 'Radius2': 3})\n"
            "\n"
            "  Vertical handle on +X side of a cup (radius R, center height H):\n"
            "    create_object('Part::Torus', 'Handle',\n"
            "        {'Radius1': 12, 'Radius2': 2, 'Angle3': 180})\n"
            "    set_placement('Handle', [R, 0, H], [1, 0, 0, 90])\n"
            "    — Rotation [1,0,0,90] tips the half-torus from flat to vertical.\n"
            "      The opening faces -X (toward cup center).\n"
            "\n"
            "  Vertical handle on +Y side:\n"
            "    set_placement('Handle', [0, R, H], [[1,0,0,90], [0,0,1,90]])\n"
            "    — Sequential: tip vertical, then rotate 90 deg around Z.\n"
            "\n"
            "  Vertical handle on -X side:\n"
            "    set_placement('Handle', [-R, 0, H], [[1,0,0,90], [0,0,1,180]])\n"
            "\n"
            "Tip: The half-torus opens toward the direction it was facing before\n"
            "the [1,0,0,90] tip.  Rotating around Z afterward spins it to face\n"
            "any wall."
        ),
    },
    "booleans": {
        "summary": "Boolean operations: cut, fuse, common",
        "content": (
            "Boolean operations combine two shapes.  Use the boolean_operation tool:\n"
            "  boolean_operation(op, base, tool, name?)\n"
            "\n"
            "Operations:\n"
            "  cut    — subtract tool from base (Part::Cut)\n"
            "  fuse   — merge base and tool (Part::Fuse)\n"
            "  common — keep only the intersection (Part::Common)\n"
            "\n"
            "The base and tool objects are automatically hidden after the operation.\n"
            "The result is a parametric feature — editing base/tool updates the result.\n"
            "\n"
            "Example workflow:\n"
            "  1. create_object('Part::Box', 'Block', {'Length': 40, 'Width': 40, 'Height': 20})\n"
            "  2. create_object('Part::Cylinder', 'Hole', {'Radius': 8, 'Height': 30})\n"
            "  3. set_placement('Hole', [20, 20, -5])\n"
            "  4. boolean_operation('cut', 'Block', 'Hole', 'BlockWithHole')\n"
            "\n"
            "For complex booleans (e.g. multi-fuse), use execute_code:\n"
            "  shapes = [obj.Shape for obj in [obj1, obj2, obj3]]\n"
            "  result = shapes[0].multiFuse(shapes[1:])\n"
            "  Part.show(result, 'Fused')"
        ),
    },
    "placement": {
        "summary": "Coordinate system, position, and rotation",
        "content": (
            "FreeCAD uses a right-handed coordinate system:\n"
            "  X = red axis (right), Y = green axis (back), Z = blue axis (up)\n"
            "\n"
            "Use set_placement(name, position, rotation?) to position objects.\n"
            "\n"
            "  position: [x, y, z] in millimeters\n"
            "  rotation: single or sequential (optional)\n"
            "\n"
            "Single rotation — [axis_x, axis_y, axis_z, angle_degrees]:\n"
            "  [0, 0, 1, 45]   — rotate 45 deg around Z axis\n"
            "  [1, 0, 0, 90]   — rotate 90 deg around X axis\n"
            "  [0, 1, 0, -30]  — rotate -30 deg around Y axis\n"
            "\n"
            "Sequential rotations — [[ax,ay,az,angle], ...]:\n"
            "  Applied in order.  Use this for compound rotations.\n"
            "  [[0,1,0,90], [0,0,1,-90]]  — 90 deg around Y, then -90 deg around Z\n"
            "\n"
            "The rotation axis does not need to be normalized.\n"
            "\n"
            "For advanced placement via execute_code:\n"
            "  import FreeCAD\n"
            "  obj.Placement = FreeCAD.Placement(\n"
            "      FreeCAD.Vector(10, 20, 30),\n"
            "      FreeCAD.Rotation(FreeCAD.Vector(0, 0, 1), 45)\n"
            "  )"
        ),
    },
    "properties": {
        "summary": "Property types and modify_object patterns",
        "content": (
            "Use modify_object(name, properties) to change object properties.\n"
            "Property names are case-sensitive and type-specific.\n"
            "\n"
            "Common property types:\n"
            "  float     — Length, Radius, Height, Angle, etc.\n"
            "  bool      — Visibility (use set_visibility tool instead)\n"
            "  string    — Label\n"
            "  Placement — use set_placement tool instead\n"
            "\n"
            "The tool returns actual values after setting, and warns about\n"
            "any property names that weren't found on the object.\n"
            "\n"
            "To discover properties on an object:\n"
            "  get_scene(detail='full') — includes all properties per object\n"
            "\n"
            "Or via execute_code:\n"
            "  obj = FreeCAD.ActiveDocument.getObject('Box')\n"
            "  print(obj.PropertiesList)"
        ),
    },
    "partdesign": {
        "summary": "PartDesign Body/Sketch/Pad workflow",
        "content": (
            "PartDesign is FreeCAD's parametric modeling workbench.  It requires\n"
            "execute_code since the workflow is multi-step:\n"
            "\n"
            "1. Create a Body:\n"
            "   body = doc.addObject('PartDesign::Body', 'Body')\n"
            "\n"
            "2. Create a Sketch on a plane:\n"
            "   sketch = doc.addObject('Sketcher::SketchObject', 'Sketch')\n"
            "   body.addObject(sketch)\n"
            "   sketch.AttachmentSupport = [(doc.getObject('XY_Plane'), '')]\n"
            "   sketch.MapMode = 'FlatFace'\n"
            "\n"
            "3. Add geometry to the sketch (see manual('sketches')):\n"
            "   import Part\n"
            "   sketch.addGeometry(Part.LineSegment(...))\n"
            "\n"
            "4. Pad the sketch:\n"
            "   pad = doc.addObject('PartDesign::Pad', 'Pad')\n"
            "   body.addObject(pad)\n"
            "   pad.Profile = sketch\n"
            "   pad.Length = 20\n"
            "\n"
            "5. Recompute:\n"
            "   doc.recompute()\n"
            "\n"
            "See also: manual('sketches'), manual('fillets_chamfers')"
        ),
    },
    "sketches": {
        "summary": "Sketch geometry and constraints",
        "content": (
            "Sketcher geometry is added via execute_code.  Common patterns:\n"
            "\n"
            "Add a rectangle (4 lines + constraints):\n"
            "  import Part\n"
            "  from FreeCAD import Vector\n"
            "  sketch.addGeometry(Part.LineSegment(Vector(0,0,0), Vector(40,0,0)))\n"
            "  sketch.addGeometry(Part.LineSegment(Vector(40,0,0), Vector(40,30,0)))\n"
            "  sketch.addGeometry(Part.LineSegment(Vector(40,30,0), Vector(0,30,0)))\n"
            "  sketch.addGeometry(Part.LineSegment(Vector(0,30,0), Vector(0,0,0)))\n"
            "\n"
            "Add a circle:\n"
            "  sketch.addGeometry(Part.Circle(Vector(20,15,0), Vector(0,0,1), 10))\n"
            "\n"
            "Add constraints:\n"
            "  sketch.addConstraint(Sketcher.Constraint('Coincident', 0, 2, 1, 1))\n"
            "  sketch.addConstraint(Sketcher.Constraint('Horizontal', 0))\n"
            "  sketch.addConstraint(Sketcher.Constraint('Vertical', 1))\n"
            "  sketch.addConstraint(Sketcher.Constraint('DistanceX', 0, 40.0))\n"
            "\n"
            "Common constraint types:\n"
            "  Coincident, Horizontal, Vertical, Parallel, Perpendicular,\n"
            "  Tangent, Equal, Symmetric, DistanceX, DistanceY, Radius, Angle"
        ),
    },
    "fillets_chamfers": {
        "summary": "Fillet and chamfer patterns",
        "content": (
            "Fillets and chamfers require execute_code.\n"
            "\n"
            "Part-level fillet (on a Part shape, not parametric):\n"
            "  shape = doc.getObject('Cut').Shape\n"
            "  edges = shape.Edges  # select which edges to fillet\n"
            "  fillet = shape.makeFillet(2.0, [edges[0], edges[1]])\n"
            "  Part.show(fillet, 'Filleted')\n"
            "\n"
            "PartDesign fillet (parametric, inside a Body):\n"
            "  fillet = doc.addObject('PartDesign::Fillet', 'Fillet')\n"
            "  body.addObject(fillet)\n"
            "  fillet.Base = (pad, ['Edge1', 'Edge2'])\n"
            "  fillet.Radius = 3.0\n"
            "  doc.recompute()\n"
            "\n"
            "PartDesign chamfer:\n"
            "  chamfer = doc.addObject('PartDesign::Chamfer', 'Chamfer')\n"
            "  body.addObject(chamfer)\n"
            "  chamfer.Base = (pad, ['Edge3'])\n"
            "  chamfer.Size = 2.0\n"
            "  doc.recompute()\n"
            "\n"
            "To find edge names, use:\n"
            "  print([e.Tag for e in shape.Edges])  # or inspect via GUI"
        ),
    },
    "export": {
        "summary": "STL and STEP export patterns",
        "content": (
            "Export requires execute_code.\n"
            "\n"
            "Export to STL:\n"
            "  import Mesh\n"
            "  obj = FreeCAD.ActiveDocument.getObject('MyPart')\n"
            "  Mesh.export([obj], '/path/to/output.stl')\n"
            "\n"
            "Export to STEP:\n"
            "  import Part\n"
            "  shape = FreeCAD.ActiveDocument.getObject('MyPart').Shape\n"
            "  shape.exportStep('/path/to/output.step')\n"
            "\n"
            "Export all visible objects to STL:\n"
            "  import Mesh\n"
            "  doc = FreeCAD.ActiveDocument\n"
            "  objs = [o for o in doc.Objects if o.Visibility and hasattr(o, 'Shape')]\n"
            "  Mesh.export(objs, '/path/to/output.stl')\n"
            "\n"
            "Import STEP:\n"
            "  import Part\n"
            "  Part.insert('/path/to/input.step', doc.Name)"
        ),
    },
    "advanced": {
        "summary": "Advanced modeling operations (shell, loft, sweep, etc.)",
        "content": (
            "Advanced Part operations for complex modeling.  All require execute_code.\n"
            "Use manual('<topic>') for detailed patterns and examples.\n"
            "\n"
            "Shape operations:\n"
            "  shell       — hollow out a solid (Part::Thickness)\n"
            "  loft        — smooth transition between profile sections\n"
            "  sweep       — extrude a profile along a path\n"
            "  revolution  — rotate a profile around an axis\n"
            "  mirror      — reflect across a plane\n"
            "  helix       — spiral wire (+ thread recipe)\n"
            "  compound    — group shapes without merging\n"
            "\n"
            "Patterns and arrays:\n"
            "  arrays      — linear, polar, path, and circular (Draft)\n"
            "\n"
            "Low-level construction:\n"
            "  wires_faces — build wires, faces, shells, solids from edges\n"
            "\n"
            "Appearance:\n"
            "  color       — object color, transparency, per-face coloring"
        ),
        "subtopics": {
            "shell": "Hollow out a solid",
            "loft": "Loft between profiles",
            "sweep": "Sweep along a path",
            "revolution": "Revolve around an axis",
            "mirror": "Mirror across a plane",
            "helix": "Helix and thread creation",
            "arrays": "Draft arrays (linear, polar, path, circular)",
            "wires_faces": "Wire, face, shell, solid construction",
            "compound": "Group shapes into compound",
            "color": "Color, transparency, per-face coloring",
        },
    },
    "shell": {
        "summary": "Hollow out a solid (Part::Thickness)",
        "content": (
            "Shell / hollow operations remove one or more faces and add wall thickness.\n"
            "All require execute_code.\n"
            "\n"
            "Parametric: Part::Thickness (survives recompute):\n"
            "  box = doc.addObject('Part::Box', 'Box')\n"
            "  box.Length = 20; box.Width = 20; box.Height = 20\n"
            "  doc.recompute()\n"
            "\n"
            "  thick = doc.addObject('Part::Thickness', 'Hollow')\n"
            "  thick.Faces = (box, ['Face6'])   # (source_obj, [face_names_to_remove])\n"
            "  thick.Value = -2                  # negative=inward, positive=outward\n"
            "  thick.Join = 0                    # 0=Arc, 1=Tangent, 2=Intersection\n"
            "  doc.recompute()\n"
            "\n"
            "Properties:\n"
            "  Faces  — (source_object, ['Face1', ...]) — faces to remove (openings)\n"
            "  Value  — wall thickness (negative=inward, positive=outward)\n"
            "  Join   — 0=Arc, 1=Tangent, 2=Intersection\n"
            "\n"
            "One-shot (not parametric):\n"
            "  shape = Part.makeBox(20, 20, 20)\n"
            "  hollow = shape.makeThickness([shape.Faces[5]], -2, 0.01)\n"
            "  # Args: [faces_to_remove], offset, tolerance\n"
            "\n"
            "Tip: Face6 is typically the top face (+Z) on a Part::Box.\n"
            "Use get_scene(detail='full') or execute_code to inspect face names."
        ),
    },
    "loft": {
        "summary": "Loft between profile sections",
        "content": (
            "Loft creates a smooth shape transitioning between two or more profiles.\n"
            "All require execute_code.\n"
            "\n"
            "Parametric: Part::Loft (survives recompute):\n"
            "  import Part\n"
            "  from FreeCAD import Vector\n"
            "\n"
            "  # Create profile wires as document objects\n"
            "  c1 = Part.makeCircle(10, Vector(0,0,0), Vector(0,0,1))\n"
            "  w1 = doc.addObject('Part::Feature', 'Profile1')\n"
            "  w1.Shape = Part.Wire([c1])\n"
            "\n"
            "  c2 = Part.makeCircle(5, Vector(0,0,20), Vector(0,0,1))\n"
            "  w2 = doc.addObject('Part::Feature', 'Profile2')\n"
            "  w2.Shape = Part.Wire([c2])\n"
            "  doc.recompute()\n"
            "\n"
            "  loft = doc.addObject('Part::Loft', 'MyLoft')\n"
            "  loft.Sections = [w1, w2]   # list of document objects\n"
            "  loft.Solid = True\n"
            "  loft.Ruled = False          # True for straight interpolation\n"
            "  loft.Closed = False         # True to connect last back to first\n"
            "  doc.recompute()\n"
            "\n"
            "Properties:\n"
            "  Sections — list of profile document objects (wires/edges)\n"
            "  Solid    — True to create solid (vs shell)\n"
            "  Ruled    — True for ruled surface (straight between profiles)\n"
            "  Closed   — True to connect last profile back to first\n"
            "\n"
            "One-shot:\n"
            "  shape = Part.makeLoft([wire1, wire2], True, False, False)"
        ),
    },
    "sweep": {
        "summary": "Sweep a profile along a path",
        "content": (
            "Sweep extrudes a cross-section profile along a spine (path).\n"
            "All require execute_code.\n"
            "\n"
            "Parametric: Part::Sweep (survives recompute):\n"
            "  import Part\n"
            "  from FreeCAD import Vector\n"
            "\n"
            "  # Create spine (path)\n"
            "  spine_edge = Part.makeCircle(30, Vector(50,0,0), Vector(0,0,1), 0, 180)\n"
            "  spine_obj = doc.addObject('Part::Feature', 'Spine')\n"
            "  spine_obj.Shape = Part.Wire([spine_edge])\n"
            "  doc.recompute()\n"
            "\n"
            "  # Create profile\n"
            "  profile_circle = Part.makeCircle(3, Vector(80,0,0), Vector(0,1,0))\n"
            "  prof_obj = doc.addObject('Part::Feature', 'Profile')\n"
            "  prof_obj.Shape = Part.Wire([profile_circle])\n"
            "  doc.recompute()\n"
            "\n"
            "  # Create sweep\n"
            "  sweep = doc.addObject('Part::Sweep', 'MySweep')\n"
            "  sweep.Sections = [prof_obj]                  # list of profile objects\n"
            "  sweep.Spine = (spine_obj, ['Edge1'])          # TUPLE: (path_obj, [edge_names])\n"
            "  sweep.Solid = True\n"
            "  sweep.Frenet = True                           # Frenet frame orientation\n"
            "  doc.recompute()\n"
            "\n"
            "Properties:\n"
            "  Sections   — list of profile document objects\n"
            "  Spine      — TUPLE: (path_object, ['Edge1', ...]) — not just an object!\n"
            "  Solid      — True to create solid\n"
            "  Frenet     — True for Frenet frame profile orientation\n"
            "  Transition — 'Transformed' / 'Right corner' / 'Round corner'\n"
            "\n"
            "IMPORTANT: Spine is a tuple (obj, [edges]), not just a link."
        ),
    },
    "revolution": {
        "summary": "Revolve a profile around an axis",
        "content": (
            "Revolution rotates a 2D profile around an axis to create a solid of revolution.\n"
            "All require execute_code.\n"
            "\n"
            "Parametric: Part::Revolution (survives recompute):\n"
            "  import Part\n"
            "  from FreeCAD import Vector\n"
            "\n"
            "  # Create a closed profile wire\n"
            "  profile = Part.makePolygon([\n"
            "      Vector(5,0,0), Vector(10,0,0),\n"
            "      Vector(10,0,3), Vector(7,0,3),\n"
            "      Vector(7,0,15), Vector(5,0,15),\n"
            "      Vector(5,0,0)\n"
            "  ])\n"
            "  prof_obj = doc.addObject('Part::Feature', 'Profile')\n"
            "  prof_obj.Shape = profile\n"
            "  doc.recompute()\n"
            "\n"
            "  rev = doc.addObject('Part::Revolution', 'MyRevolution')\n"
            "  rev.Source = prof_obj\n"
            "  rev.Axis = (0, 0, 1)      # rotation axis direction\n"
            "  rev.Base = (0, 0, 0)      # point on rotation axis\n"
            "  rev.Angle = 360\n"
            "  rev.Solid = True\n"
            "  doc.recompute()\n"
            "\n"
            "Properties:\n"
            "  Source  — profile object to revolve\n"
            "  Axis   — direction of rotation axis (vector)\n"
            "  Base   — point on the rotation axis (vector)\n"
            "  Angle  — sweep angle in degrees\n"
            "  Solid  — True to create solid from closed profile\n"
            "\n"
            "One-shot:\n"
            "  line = Part.makeLine(Vector(5,0,0), Vector(5,0,10))\n"
            "  surface = line.revolve(Vector(0,0,0), Vector(0,0,1), 360)\n"
            "\n"
            "Common use: vases, cups, turned parts, axially symmetric objects."
        ),
    },
    "mirror": {
        "summary": "Mirror an object across a plane",
        "content": (
            "Mirror creates a reflected copy of an object across a plane.\n"
            "All require execute_code.\n"
            "\n"
            "Parametric: Part::Mirroring (survives recompute):\n"
            "  mirror = doc.addObject('Part::Mirroring', 'Mirrored')\n"
            "  mirror.Source = doc.getObject('Original')\n"
            "  mirror.Normal = (1, 0, 0)    # mirror plane normal\n"
            "  mirror.Base = (0, 0, 0)      # point on mirror plane\n"
            "  doc.recompute()\n"
            "\n"
            "Properties:\n"
            "  Source — object to mirror\n"
            "  Normal — normal vector of mirror plane\n"
            "  Base   — point on mirror plane\n"
            "\n"
            "Common mirror planes:\n"
            "  YZ plane: Normal=(1,0,0), Base=(0,0,0)\n"
            "  XZ plane: Normal=(0,1,0), Base=(0,0,0)\n"
            "  XY plane: Normal=(0,0,1), Base=(0,0,0)\n"
            "\n"
            "One-shot:\n"
            "  mirrored = shape.mirror(FreeCAD.Vector(0,0,0), FreeCAD.Vector(1,0,0))"
        ),
    },
    "helix": {
        "summary": "Helix creation and thread recipes",
        "content": (
            "Helix creates a spiral wire, useful as a sweep path for threads.\n"
            "All require execute_code.\n"
            "\n"
            "Parametric: Part::Helix (survives recompute):\n"
            "  helix = doc.addObject('Part::Helix', 'MyHelix')\n"
            "  helix.Pitch = 5          # mm between turns\n"
            "  helix.Height = 20         # total height\n"
            "  helix.Radius = 10         # helix radius\n"
            "  helix.Angle = 0           # 0=cylindrical, nonzero=conical\n"
            "  helix.LocalCoord = 'Right-handed'  # or 'Left-handed'\n"
            "  doc.recompute()\n"
            "\n"
            "Properties:\n"
            "  Pitch       — distance between consecutive turns\n"
            "  Height      — total height\n"
            "  Radius      — start radius\n"
            "  Angle       — cone angle (0=cylindrical, -90 to 90)\n"
            "  LocalCoord  — 'Right-handed' or 'Left-handed'\n"
            "\n"
            "Thread recipe (sweep triangular profile along helix):\n"
            "  import math\n"
            "  from FreeCAD import Vector\n"
            "\n"
            "  helix = doc.addObject('Part::Helix', 'Helix')\n"
            "  helix.Pitch = 2; helix.Height = 20; helix.Radius = 8\n"
            "  doc.recompute()\n"
            "\n"
            "  p = 2  # pitch\n"
            "  h = p * math.sqrt(3) / 2\n"
            "  profile = Part.makePolygon([\n"
            "      Vector(8,0,0), Vector(8+h,0,p/4),\n"
            "      Vector(8,0,p/2), Vector(8,0,0)\n"
            "  ])\n"
            "  prof_obj = doc.addObject('Part::Feature', 'ThreadProfile')\n"
            "  prof_obj.Shape = profile\n"
            "  doc.recompute()\n"
            "\n"
            "  sweep = doc.addObject('Part::Sweep', 'Thread')\n"
            "  sweep.Sections = [prof_obj]\n"
            "  sweep.Spine = (helix, ['Edge1'])\n"
            "  sweep.Solid = True\n"
            "  sweep.Frenet = True\n"
            "  doc.recompute()\n"
            "\n"
            "One-shot:\n"
            "  wire = Part.makeHelix(pitch, height, radius)  # cylindrical\n"
            "  wire = Part.makeHelix(pitch, height, radius, angle)  # conical"
        ),
    },
    "arrays": {
        "summary": "Linear, polar, path, and circular arrays (Draft)",
        "content": (
            "Draft arrays create parametric copies of objects.\n"
            "All require execute_code and 'import Draft'.\n"
            "\n"
            "Linear (orthogonal) array:\n"
            "  import Draft\n"
            "  from FreeCAD import Vector\n"
            "  array = Draft.make_ortho_array(\n"
            "      source_obj,\n"
            "      v_x=Vector(15, 0, 0),   # spacing per X copy\n"
            "      v_y=Vector(0, 15, 0),   # spacing per Y copy\n"
            "      v_z=Vector(0, 0, 0),    # spacing per Z copy\n"
            "      n_x=3, n_y=2, n_z=1,    # counts (include original)\n"
            "      use_link=True            # memory-efficient App::Link copies\n"
            "  )\n"
            "  doc.recompute()\n"
            "\n"
            "Polar array:\n"
            "  array = Draft.make_polar_array(\n"
            "      source_obj,\n"
            "      number=6,                       # total copies (includes original)\n"
            "      angle=360,                      # sweep angle\n"
            "      center=Vector(0, 0, 0),\n"
            "      use_link=True\n"
            "  )\n"
            "  doc.recompute()\n"
            "\n"
            "Path array:\n"
            "  array = Draft.make_path_array(\n"
            "      base_object, path_object,\n"
            "      count=4, align=False,\n"
            "      align_mode='Original',  # or 'Frenet' / 'Tangent'\n"
            "      use_link=True\n"
            "  )\n"
            "\n"
            "Circular array:\n"
            "  array = Draft.make_circular_array(\n"
            "      base_object,\n"
            "      r_distance=100,    # radial distance between rings\n"
            "      tan_distance=50,   # tangential spacing\n"
            "      number=3,          # number of rings (includes center)\n"
            "      symmetry=1,\n"
            "      use_link=True\n"
            "  )\n"
            "\n"
            "All Draft arrays are parametric and survive recompute."
        ),
    },
    "wires_faces": {
        "summary": "Building wires, faces, shells, and solids from edges",
        "content": (
            "Low-level shape construction for custom geometry.\n"
            "All require execute_code.  Results are one-shot (not parametric).\n"
            "Assign to doc.addObject('Part::Feature', name).Shape to make visible.\n"
            "\n"
            "Wire from edges:\n"
            "  e1 = Part.makeLine(Vector(0,0,0), Vector(10,0,0))\n"
            "  e2 = Part.makeLine(Vector(10,0,0), Vector(10,10,0))\n"
            "  e3 = Part.makeLine(Vector(10,10,0), Vector(0,0,0))\n"
            "  wire = Part.Wire([e1, e2, e3])\n"
            "\n"
            "Polygon shorthand (closed: first == last point):\n"
            "  wire = Part.makePolygon([Vector(0,0,0), Vector(10,0,0),\n"
            "      Vector(10,10,0), Vector(0,10,0), Vector(0,0,0)])\n"
            "\n"
            "Face from closed wire:\n"
            "  face = Part.Face(wire)\n"
            "\n"
            "Face with hole (first wire = outer, rest = holes):\n"
            "  outer = Part.Wire(Part.makeCircle(10))\n"
            "  inner = Part.Wire(Part.makeCircle(5))\n"
            "  face = Part.Face([outer, inner])\n"
            "\n"
            "Extrude face to solid:\n"
            "  solid = face.extrude(Vector(0, 0, 20))\n"
            "\n"
            "Arc edge:\n"
            "  arc = Part.Arc(Vector(0,0,0), Vector(5,3,0), Vector(10,0,0))\n"
            "  edge = arc.toShape()\n"
            "\n"
            "BSpline curve:\n"
            "  bspline = Part.BSplineCurve()\n"
            "  bspline.interpolate([Vector(0,0,0), Vector(5,5,0), Vector(10,0,0)])\n"
            "  edge = bspline.toShape()\n"
            "\n"
            "Shell and solid from faces:\n"
            "  shell = Part.makeShell(list_of_faces)   # faces must form closed surface\n"
            "  solid = Part.makeSolid(shell)"
        ),
    },
    "compound": {
        "summary": "Group multiple shapes into a compound",
        "content": (
            "Compounds group multiple shapes into one object without merging geometry.\n"
            "Unlike fuse (boolean union), shapes stay separate inside.\n"
            "\n"
            "Parametric: Part::Compound (survives recompute):\n"
            "  compound = doc.addObject('Part::Compound', 'MyCompound')\n"
            "  compound.Links = [obj1, obj2, obj3]   # list of document objects\n"
            "  doc.recompute()\n"
            "\n"
            "Properties:\n"
            "  Links — list of document objects to group\n"
            "\n"
            "One-shot (execute_code):\n"
            "  s1 = Part.makeBox(5, 5, 5)\n"
            "  s2 = Part.makeSphere(3, FreeCAD.Vector(10, 0, 0))\n"
            "  compound = Part.makeCompound([s1, s2])\n"
            "  obj = doc.addObject('Part::Feature', 'MyCompound')\n"
            "  obj.Shape = compound\n"
            "\n"
            "Access sub-shapes:\n"
            "  compound.Shape.Solids   # list of solid sub-shapes\n"
            "  compound.Shape.Faces    # all faces across all sub-shapes\n"
            "\n"
            "Use compounds when you want to treat multiple objects as one\n"
            "for export or further operations without merging them."
        ),
    },
    "color": {
        "summary": "Object color, transparency, and per-face coloring",
        "content": (
            "Color and appearance are set via ViewObject properties.\n"
            "All require execute_code.\n"
            "\n"
            "Whole-object color (RGB, 0.0-1.0):\n"
            "  obj.ViewObject.ShapeColor = (1.0, 0.0, 0.0)   # red\n"
            "\n"
            "Transparency (0=opaque, 100=fully transparent):\n"
            "  obj.ViewObject.Transparency = 50\n"
            "\n"
            "Per-face colors (one RGBA tuple per face):\n"
            "  colors = [\n"
            "      (1.0, 0.0, 0.0, 0.0),   # Face1: red\n"
            "      (0.0, 1.0, 0.0, 0.0),   # Face2: green\n"
            "      (0.0, 0.0, 1.0, 0.0),   # Face3: blue\n"
            "      (1.0, 1.0, 0.0, 0.0),   # Face4: yellow\n"
            "      (1.0, 0.0, 1.0, 0.0),   # Face5: magenta\n"
            "      (0.0, 1.0, 1.0, 0.0),   # Face6: cyan\n"
            "  ]\n"
            "  obj.ViewObject.DiffuseColor = colors\n"
            "\n"
            "Edge and point colors:\n"
            "  obj.ViewObject.LineColor = (0.0, 0.0, 0.0)\n"
            "  obj.ViewObject.PointColor = (0.0, 0.0, 0.0)\n"
            "\n"
            "Common colors: red (1,0,0), green (0,1,0), blue (0,0,1),\n"
            "  yellow (1,1,0), white (1,1,1), gray (0.5,0.5,0.5),\n"
            "  orange (1,0.65,0), brown (0.6,0.3,0)"
        ),
    },
}


def lookup(topic: str | None = None) -> dict:
    """Look up a manual topic.

    - ``topic=None`` → top-level listing with summaries.
    - Exact topic match → content + subtopics if any.
    - No match → error with hint.
    """
    if topic is None:
        return {
            "content": "FreeCAD Copilot Manual — available topics:",
            "topics": {key: entry["summary"] for key, entry in MANUAL.items()},
        }

    entry = MANUAL.get(topic)
    if entry is not None:
        result: dict = {"content": entry["content"]}
        if "subtopics" in entry:
            result["subtopics"] = entry["subtopics"]
        return result

    return {
        "error": f"Unknown topic: '{topic}'",
        "hint": "Call manual() with no arguments to see available topics.",
    }
