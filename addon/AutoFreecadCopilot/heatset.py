"""Parametric heat-set-insert / fastener features for FreeCAD PartDesign bodies.

Every feature here is ONE revolved sketch (PartDesign::Groove) whose cross-section
encodes the whole stepped bore.  A single axis point + direction defines the
placement; concentric alignment between a plate insert and a mating through-hole
is guaranteed by giving both the same axis, so no shared/foreign sketch geometry
is needed.

Two runtimes: this module lives in the addon dir (FreeCAD's AppImage Python) so it
is importable from executed code as ``import heatset``.  It uses only the FreeCAD
API and has no dependency on the venv side.

Conventions
-----------
* ``point``  : (x, y, z) global coords of the axis on the ENTRY face (the flush
               face for an insert, the head face for a counterbore).
* ``axis``   : (x, y, z) global direction pointing INTO the material from that
               face.  For a flush face whose outward normal is +Z, pass (0, 0, -1)
               is WRONG — pass the into-material direction, e.g. (0, 0, 1).
* Axial distance ``v`` is measured from the entry face, increasing into material.
* ``through=True`` extends the screw-clearance step past the far side of the part
  (overshoot = body bbox diagonal), so it always exits cleanly.

Insert melt-fit geometry
------------------------
A heat-set insert grips because the bore is a STRAIGHT hole slightly smaller than
the insert body (the ``hole_d`` recommended-hole diameter from the datasheet), so
the hot brass reflows into the plastic.  A short lead-in chamfer at the mouth
guides the insert and gives a print-friendly sloped top instead of a flat top
with a hole.  Below the insert, the machine-screw clearance continues through.
"""

import FreeCAD as App
import Part

# --- Fastener spec table --------------------------------------------------
#
# hole_d MUST come from the insert manufacturer's datasheet ("recommended hole
# diameter").  It is intentionally left None until filled — the code raises
# rather than guessing a melt-fit that would not grip.  Do not substitute a
# placeholder value.
INSERT_SPECS = {
    "M3": {
        "hole_d": 4.2,         # datasheet recommended melt-fit hole Ø, mm
        "insert_len": 5.7,     # engagement depth (total insert length), mm
        "screw_clear_d": 3.1,  # M3 machine-screw clearance Ø, mm
        "chamfer_depth": 0.8,  # lead-in / print-friendly sloped mouth depth, mm
        "chamfer_d": 4.6,      # outer Ø of the lead-in mouth (= insert OD), mm
    },
}

COUNTERBORE_SPECS = {
    "M3_panhead": {
        "clear_d": 3.1,     # screw-shank clearance Ø, mm
        "head_d": 5.8,      # pan-head pocket Ø, mm
        "head_depth": 2.3,  # pocket depth from the head face, mm
    },
}


# Flat (countersunk) head screws.  Cone geometry is given as measured on the
# actual screw rather than a nominal angle: imperial wood screws vary a lot.
COUNTERSINK_SPECS = {
    "#12_flat_wood": {      # #12 x 1-1/2" flat-head wood screw, caliper-measured
        "head_d": 10.5,     # flat head Ø, mm
        "cone_len": 4.5,    # head flat -> end of cone (reaches shank_d), mm
        "shank_d": 4.4,     # unthreaded shank Ø at the cone's end, mm
        "clear_d": 6.0,     # clearance: passes the 5.49 (#12 nominal) threads
        "fit": 0.15,        # radial clearance on the cone seat, mm
    },
}


def list_specs():
    """Return the available insert, counterbore and countersink spec names."""
    return {"inserts": sorted(INSERT_SPECS), "counterbores": sorted(COUNTERBORE_SPECS),
            "countersinks": sorted(COUNTERSINK_SPECS)}


# --- Geometry helpers -----------------------------------------------------

def face_axis(body_name, face_index, doc=None):
    """Return (center, into_material_dir) for a planar face of a body.

    center is the face centre of mass; the direction points opposite the
    outward normal (i.e. into the solid) so it can be passed straight to the
    feature functions as ``axis``.  Both are global coordinates.
    """
    doc = doc or App.ActiveDocument
    f = doc.getObject(body_name).Shape.Faces[face_index - 1]
    c = f.CenterOfMass
    n = f.normalAt(0, 0)
    return (c.x, c.y, c.z), (-n.x, -n.y, -n.z)


def _placement_local(body, point, axis):
    """Build a sketch Placement, in *body-local* frame, whose local V axis is the
    into-material direction and whose plane contains that axis.  Sketch coords
    map as (u, v) -> point + u*radial + v*axis, so u is radius and v is axial
    distance into the material."""
    inv = body.Placement.inverse()
    p = inv.multVec(App.Vector(*point))
    v = inv.Rotation.multVec(App.Vector(*axis))
    v.normalize()
    ref = App.Vector(1, 0, 0) if abs(v.x) < 0.9 else App.Vector(0, 1, 0)
    u = ref.cross(v); u.normalize()      # radial
    n = u.cross(v); n.normalize()        # sketch normal
    m = App.Matrix(u.x, v.x, n.x, p.x,
                   u.y, v.y, n.y, p.y,
                   u.z, v.z, n.z, p.z,
                   0, 0, 0, 1)
    return App.Placement(m)


def _stepped_revolve_cut(body_name, point, axis, pts, name, doc=None):
    """Cut a solid-of-revolution from *body_name*.  pts = [(radius, axial_v), ...]
    is a closed profile (the axis side u=0 is added by the caller)."""
    doc = doc or App.ActiveDocument
    body = doc.getObject(body_name)
    sk = doc.addObject("Sketcher::SketchObject", name + "_profile")
    sk.Placement = _placement_local(body, point, axis)
    body.addObject(sk)
    V = App.Vector
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)), False)
    doc.recompute()
    g = doc.addObject("PartDesign::Groove", name)
    g.Profile = sk
    g.ReferenceAxis = (sk, ["V_Axis"])
    g.Angle = 360.0
    body.addObject(g)
    doc.recompute()
    if not g.isValid():
        raise RuntimeError(f"{name} produced an invalid shape: {g.State}")
    return g


def _overshoot(body_name, doc=None):
    doc = doc or App.ActiveDocument
    return doc.getObject(body_name).Shape.BoundBox.DiagonalLength


# --- Public feature builders ---------------------------------------------

def heatset_insert(body_name, point, axis, size, name=None, through=True,
                   doc=None, **overrides):
    """Cut a heat-set-insert bore (melt-fit straight hole + lead-in chamfer +
    machine-screw clearance) into a PartDesign body.

    size: key into INSERT_SPECS (e.g. "M3"), or pass a full spec via overrides.
    overrides: any spec field (hole_d, insert_len, screw_clear_d, chamfer_depth,
               chamfer_d) to override the table.
    """
    spec = dict(INSERT_SPECS[size]); spec.update(overrides)
    if spec.get("hole_d") is None:
        raise ValueError(
            f"INSERT_SPECS['{size}']['hole_d'] is unset — supply the datasheet "
            f"recommended hole diameter (as a spec entry or hole_d=<mm> override) "
            f"so the melt-fit actually grips.")
    name = name or f"HeatSet_{size}"
    O = _overshoot(body_name, doc)
    hr = spec["hole_d"] / 2.0
    cr = spec["screw_clear_d"] / 2.0
    il = spec["insert_len"]
    cd = spec.get("chamfer_depth", 0.0)
    L = 0.6  # lead outside the entry face, for a clean cut with no coincident face

    if cd and cd > 0:
        mr = spec["chamfer_d"] / 2.0
        slope = (hr - mr) / cd            # negative: cone narrows inward
        top_r = mr - slope * L            # extend cone above the surface
        pts = [(top_r, -L), (hr, cd), (hr, il)]
    else:
        pts = [(hr, -L), (hr, il)]
    if through:                           # step down to screw clearance, overshoot
        pts += [(cr, il), (cr, il + O), (0.0, il + O)]
    else:                                 # blind: flat bottom at insert depth
        pts += [(0.0, il)]
    pts += [(0.0, -L)]
    g = _stepped_revolve_cut(body_name, point, axis, pts, name, doc)
    print(f"{name}: mouth Ø{spec.get('chamfer_d', spec['hole_d'])} -> hole "
          f"Ø{spec['hole_d']} x {il}mm -> clearance Ø{spec['screw_clear_d']} "
          f"{'through' if through else 'blind'}  @ {tuple(round(c,2) for c in point)}")
    return g


def screw_counterbore(body_name, point, axis, size, name=None, through=True,
                      doc=None, **overrides):
    """Cut a counterbored screw hole (head pocket + shank clearance) — e.g. a
    pan-head pocket on a mating part, coaxial with an insert if given the same
    axis point/direction."""
    spec = dict(COUNTERBORE_SPECS[size]); spec.update(overrides)
    name = name or f"Screw_{size}"
    O = _overshoot(body_name, doc)
    hr = spec["head_d"] / 2.0
    cr = spec["clear_d"] / 2.0
    hd = spec["head_depth"]
    L = 0.6
    pts = [(hr, -L), (hr, hd)]
    if through:
        pts += [(cr, hd), (cr, hd + O), (0.0, hd + O)]
    else:                                 # blind head pocket only
        pts += [(0.0, hd)]
    pts += [(0.0, -L)]
    g = _stepped_revolve_cut(body_name, point, axis, pts, name, doc)
    print(f"{name}: head Ø{spec['head_d']} x {hd}mm pocket -> clearance "
          f"Ø{spec['clear_d']} {'through' if through else 'blind'}  "
          f"@ {tuple(round(c,2) for c in point)}")
    return g


def countersunk_screw(body_name, point, axis, size, name=None, through=True,
                      access_d=None, access_len=0.0, doc=None, **overrides):
    """Cut a cone seat for a flat-head screw, plus shank clearance.

    point: axis location where the head's FLAT face sits when seated (the
           seat mouth).  axis: into material, i.e. the driving direction.
    access_d / access_len: optional cylindrical bore of Ø access_d running
           BACK from the seat mouth (against axis) for access_len mm, for a
           seat recessed deep inside the part (driver + head pass through it).
           Omit for a seat flush with a surface.
    """
    spec = dict(COUNTERSINK_SPECS[size]); spec.update(overrides)
    name = name or f"Countersink_{size}"
    O = _overshoot(body_name, doc)
    seat_r = spec["head_d"] / 2.0 + spec["fit"]
    k = (spec["head_d"] - spec["shank_d"]) / 2.0 / spec["cone_len"]  # dr/dv
    cr = spec["clear_d"] / 2.0
    if cr >= seat_r:
        raise ValueError(f"clear_d {spec['clear_d']} swallows the head seat")
    v_end = (seat_r - cr) / k              # where the cone meets the clearance
    L = 0.6
    if access_len > 0:
        if access_d is None or access_d / 2.0 <= seat_r:
            raise ValueError(f"access_d must exceed the seat Ø {2 * seat_r:.2f}")
        ar = access_d / 2.0
        pts = [(ar, -access_len - L), (ar, 0.0), (seat_r, 0.0)]
        start_v = -access_len - L
    else:
        pts = [(seat_r + k * L, -L)]       # cone continues above the surface
        start_v = -L
    pts += [(cr, v_end)]
    if through:
        pts += [(cr, v_end + O), (0.0, v_end + O)]
    else:
        pts += [(0.0, v_end)]
    pts += [(0.0, start_v)]
    g = _stepped_revolve_cut(body_name, point, axis, pts, name, doc)
    print(f"{name}: cone seat Ø{2 * seat_r:.2f} -> Ø{spec['clear_d']} over "
          f"{v_end:.2f}mm, access Ø{access_d} x {access_len:.2f}mm, clearance "
          f"Ø{spec['clear_d']} {'through' if through else 'blind'}  "
          f"@ {tuple(round(c,2) for c in point)}")
    return g
