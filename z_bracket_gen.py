"""
Z-offset bracket STEP generator.
Geometry estimated from photos (±1/16" tolerance).
Units: mm.  Holes: 3/8-16 UNC (modelled as plain cylinders, no threads).

Cross-section (XZ plane, extruded in Y = width):

  z=wh+2T:   ┌───────────────┐        ← top flange (extends +X)
  z=wh+T:    │               │
             └───────┐       │
  z=T:               │       │        ← web (T wide, wh tall)
             ┌───────┘       │
  z=0:       │               │
             └───────────────┘        ← bottom flange (extends −X, offset)
"""
import cadquery as cq

# ── Dimensions ─────────────────────────────────────────────────────────────
T  = 13.0    # uniform material thickness (≈ 0.5")
W  = 64.0    # part width, Y axis        (≈ 2.5")
fd = 51.0    # flange depth, X axis      (≈ 2")
wh = 37.0    # clear height between flanges, Z axis (≈ 1.46")
              # total height = 2T + wh = 63 mm ≈ 2.5"  (confirmed from tape photo)
hr = 9.525 / 2  # 3/8" hole radius

def box_at(x0, y0, z0, dx, dy, dz):
    """Box with lower-left-front corner at (x0,y0,z0)."""
    return (cq.Workplane("XY")
            .box(dx, dy, dz)
            .translate((x0 + dx/2, y0 + dy/2, z0 + dz/2)))

# ── Solid bodies ────────────────────────────────────────────────────────────
top_fl    = box_at(0,     0, wh + T,  fd, W, T)   # top flange (+X)
web_piece = box_at(0,     0, T,       T,  W, wh)  # vertical web
bot_fl    = box_at(T-fd,  0, 0,       fd, W, T)   # bottom flange (−X, offset)

bracket = top_fl.union(web_piece).union(bot_fl)

# ── Tapped holes (3/8-16, plain cylinder) ───────────────────────────────────
def cyl_at(cx, cy, cz, r, h):
    return (cq.Workplane("XY")
            .circle(r)
            .extrude(h)
            .translate((cx, cy, cz)))

# Top flange: centered on the flange pad, entering from top face (z = wh+2T going down)
top_hole = cyl_at(fd/2,        W/2, wh + T,       hr, T)

# Bottom flange: centered on the flange pad, entering from bottom face (z = 0 going up)
bot_hole = cyl_at((2*T-fd)/2,  W/2, 0,             hr, T)

bracket = bracket.cut(top_hole).cut(bot_hole)

# ── Slot in web face (visible in height photo) ──────────────────────────────
# Longitudinal slot through the web arm face.
# Estimated: ~30 mm long, ~6 mm wide, centred in the web height, through full W depth
slot_len = 30.0   # along Z
slot_w   =  6.0   # along X
slot_cyl = (cq.Workplane("XY")
            .box(slot_w, W + 1, slot_len)
            .translate((T/2, W/2, T + (wh - slot_len)/2 + slot_len/2)))
bracket = bracket.cut(slot_cyl)
out = "z_bracket.step"
cq.exporters.export(bracket, out)
print(f"Exported: {out}")
print(f"Approx overall envelope: {fd:.0f} x {W:.0f} x {2*T+wh:.0f} mm  ({fd/25.4:.2f}\" x {W/25.4:.2f}\" x {(2*T+wh)/25.4:.2f}\")")
