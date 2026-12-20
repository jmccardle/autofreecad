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
* ``point``  : (x, y, z) global coords of the axis on the ENTRY face: the flush
               face for an insert; for a screw hole, where the top of the seated
               head lies (the entry face, unless an access bore recesses it).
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

# Screws, keyed by the screw.  The head type decides the seat shape:
#   "pan"  (pan/socket/round heads) -> flat-bottomed counterbore:
#          head_d (pocket Ø), head_depth (pocket depth)
#   "flat" (countersunk heads)      -> cone seat, from MEASURED head geometry
#          rather than a nominal angle (imperial wood screws vary a lot):
#          head_d, cone_len (head flat -> where the cone reaches shank_d),
#          shank_d, fit (radial clearance on the cone)
# clear_d is the shank clearance; it must pass the threads, or they bite the
# clamped part and stop the screw pulling it tight.
SCREW_SPECS = {
    "M3_panhead": {
        "head": "pan",
        "head_d": 5.8,      # pocket Ø, mm
        "head_depth": 2.3,  # pocket depth, mm
        "clear_d": 3.1,
    },
    "#12_flat_wood": {      # #12 x 1-1/2" flat-head wood screw, caliper-measured
        "head": "flat",
        "head_d": 10.5,
        "cone_len": 4.5,
        "shank_d": 4.4,
        "clear_d": 6.0,     # passes the 5.49 (#12 nominal) threads
        "fit": 0.15,
    },
}


def list_specs():
    """Return the available insert and screw spec names."""
    return {"inserts": sorted(INSERT_SPECS), "screws": sorted(SCREW_SPECS)}


def _spec(table, kind, size, overrides):
    if size not in table:
        raise ValueError(f"unknown {kind} size {size!r}; available: {sorted(table)} "
                         f"(add an entry to heatset.{kind.upper()}_SPECS)")
    spec = dict(table[size]); spec.update(overrides)
    return spec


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
    spec = _spec(INSERT_SPECS, "insert", size, overrides)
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


def screw_hole(body_name, point, axis, size, name=None, through=True,
               access_d=None, access_len=0.0, doc=None, **overrides):
    """Cut the head side of a screw joint: a head seat plus shank clearance.

    The seat shape follows the screw's head type in SCREW_SPECS: a flat-bottomed
    counterbore for "pan" heads, a cone matched to the measured head for "flat"
    (countersunk) heads.  Give the mating heat-set insert the same axis for a
    coaxial joint.

    point: axis location where the TOP of the seated head lies (flush with the
           entry face for a surface seat).  axis: into material, i.e. the
           driving direction.
    access_d / access_len: optional bore of Ø access_d running BACK from point
           (against axis) for access_len mm, so the seat can sit deep inside the
           part and the head and driver pass through it.  Omit for a seat at the
           surface.
    overrides: any spec field (head_d, clear_d, ...) for this one hole.
    """
    spec = _spec(SCREW_SPECS, "screw", size, overrides)
    head = spec["head"]
    name = name or f"Screw_{size}"
    O = _overshoot(body_name, doc)
    cr = spec["clear_d"] / 2.0
    L = 0.6                                   # lead past the entry face
    start_v = -access_len - L if access_len > 0 else -L

    if head == "pan":
        seat_r = spec["head_d"] / 2.0
        end_v = spec["head_depth"]
        seat = [(seat_r, 0.0 if access_len > 0 else start_v), (seat_r, end_v)]
        if through:
            seat.append((cr, end_v))
        desc = f"counterbore Ø{spec['head_d']} x {end_v}mm"
    elif head == "flat":
        seat_r = spec["head_d"] / 2.0 + spec["fit"]
        k = (spec["head_d"] - spec["shank_d"]) / 2.0 / spec["cone_len"]  # dr/dv
        end_v = (seat_r - cr) / k             # where the cone meets the clearance
        if access_len > 0:
            seat = [(seat_r, 0.0)]
        else:
            seat = [(seat_r + k * L, -L)]     # cone continues above the surface
        seat.append((cr, end_v))
        desc = f"cone seat Ø{2 * seat_r:.2f} -> Ø{spec['clear_d']} over {end_v:.2f}mm"
    else:
        raise ValueError(f"SCREW_SPECS[{size!r}]: unknown head type {head!r} "
                         f"(expected 'pan' or 'flat')")
    if cr >= seat_r:
        raise ValueError(f"clear_d {spec['clear_d']} swallows the head seat "
                         f"(Ø{2 * seat_r:.2f})")

    pts = []
    if access_len > 0:
        if access_d is None or access_d / 2.0 <= seat_r:
            raise ValueError(f"access_d must exceed the head seat Ø{2 * seat_r:.2f}")
        pts += [(access_d / 2.0, start_v), (access_d / 2.0, 0.0)]
        desc += f", access Ø{access_d} x {access_len:.2f}mm"
    pts += seat
    if through:
        pts += [(cr, end_v + O), (0.0, end_v + O)]
    else:
        pts += [(0.0, end_v)]
    pts += [(0.0, start_v)]

    g = _stepped_revolve_cut(body_name, point, axis, pts, name, doc)
    print(f"{name}: {desc} -> clearance Ø{spec['clear_d']} "
          f"{'through' if through else 'blind'}  @ {tuple(round(c, 2) for c in point)}")
    return g
