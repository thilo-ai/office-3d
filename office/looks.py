"""All materials, made from formulas. Only the pictures on the walls come from files, in pictures.py."""
import bpy

from office.sizes import PLANK, TILE

HORIZON, ZENITH = (0.72, 0.82, 0.90), (0.16, 0.36, 0.72)


class Nodes:
    """Writes node trees like formulas."""

    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()

    def add(self, kind, inputs=(), out=0, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs.items() if isinstance(inputs, dict) else enumerate(inputs)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n.outputs[out] if n.outputs else None

    def m(self, op, *a):
        return self.add("ShaderNodeMath", a, operation=op)

    def xyz(self, v):
        n = self.t.nodes.new("ShaderNodeSeparateXYZ")
        self.t.links.new(v, n.inputs[0])
        return n.outputs

    def vec(self, x=0.0, y=0.0, z=0.0):
        return self.add("ShaderNodeCombineXYZ", (x, y, z))

    def mix(self, f, a, b):
        c = lambda v: v if isinstance(v, bpy.types.NodeSocket) else (*v, 1)
        return self.add("ShaderNodeMix", {0: f, 6: c(a), 7: c(b)}, 2, data_type="RGBA")

    def noise(self, v, scale=5.0, detail=2.0, rough=0.5):
        return self.add("ShaderNodeTexNoise", {"Vector": v, "Scale": scale, "Detail": detail,
                                               "Roughness": rough})

    def random(self, x, y=0.0, z=0.0):
        return self.add("ShaderNodeTexWhiteNoise", (self.vec(x, y, z),))

    def step(self, v, a, b):
        return self.add("ShaderNodeMapRange", (v, a, b, 0.0, 1.0), interpolation_type="SMOOTHSTEP")

    def where(self):
        return self.add("ShaderNodeNewGeometry", out="Position")

    def joint(self, v, size, width):
        """1 on the joints of a raster, 0 between them."""
        f = self.m("FRACT", self.m("DIVIDE", v, size))
        edge = self.m("MINIMUM", f, self.m("SUBTRACT", 1.0, f))
        return self.m("LESS_THAN", edge, width / size / 2)


def material(name, colour=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, glow=0.0, spec=0.5, build=None,
             far=False):
    """build(nodes) may give back a dict with inputs of the surface. far adds haze by distance."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = False
    t = mat.node_tree
    n = Nodes(t)
    values = {"Base Color": (*colour, 1), "Roughness": rough, "Metallic": metal,
              "Specular IOR Level": spec}
    if build:
        values.update(build(n))
    if glow:
        values["Emission Color"] = values["Base Color"]
        values["Emission Strength"] = glow
    s = n.add("ShaderNodeBsdfPrincipled", values)
    if far:
        d = n.add("ShaderNodeCameraData", out="View Distance")
        haze = n.m("SUBTRACT", 1.0, n.m("EXPONENT", n.m("DIVIDE", d, -950.0)))
        s = n.add("ShaderNodeMixShader", (haze, s, n.add("ShaderNodeEmission", ((*HORIZON, 1), 1.0))))
    n.add("ShaderNodeOutputMaterial", (s,))
    mat.diffuse_color = (*colour, 1)
    return mat


def oak(n):
    wide, long = PLANK[0] / 100, PLANK[1] / 100
    x, y, _ = n.xyz(n.where())
    row = n.m("FLOOR", n.m("DIVIDE", y, wide))
    along = n.m("ADD", n.m("DIVIDE", x, long), n.m("MULTIPLY", n.random(row, 3.0), 7.0))
    plank = n.m("FLOOR", along)
    r = n.random(row, plank, 1.0)
    shift = n.m("MULTIPLY", r, 60.0)
    warp = n.noise(n.vec(n.m("ADD", n.m("MULTIPLY", x, 0.45), shift), n.m("MULTIPLY", y, 5.0), shift), 1.0, 2)
    fine = n.noise(n.vec(n.m("MULTIPLY", x, 3.0), n.m("MULTIPLY", y, 120.0), shift), 1.0, 5, 0.65)
    rings = n.m("ADD", 0.5, n.m("MULTIPLY", 0.5, n.m("SINE", n.m("ADD", n.m("MULTIPLY", warp, 45.0),
                                                             n.m("MULTIPLY", y, 90.0)))))
    grain = n.m("ADD", n.m("MULTIPLY", fine, 0.80), n.m("MULTIPLY", rings, 0.10))
    c = n.mix(n.step(grain, 0.2, 0.75), (0.36, 0.205, 0.098), (0.56, 0.355, 0.19))
    tone = n.mix(r, (0.74, 0.71, 0.67), (1.10, 1.08, 1.05))
    c = n.add("ShaderNodeMix", {0: 1.0, 6: c, 7: tone}, 2, data_type="RGBA", blend_type="MULTIPLY")
    gap = n.m("MAXIMUM", n.joint(y, wide, 0.0022), n.joint(n.m("MULTIPLY", along, long), long, 0.0022))
    return {"Base Color": n.mix(n.m("MULTIPLY", gap, 0.6), c, (0.10, 0.05, 0.02)),
            "Roughness": n.m("ADD", 0.34, n.m("MULTIPLY", fine, 0.18))}


def tiles(colour, other, wall=False, joint=(0.42, 0.40, 0.37), size=(TILE, TILE), patches=0.0):
    """Tiles by the raster of the world. other: the colour of the clouds in the tile."""
    a, b = size[0] / 100, size[1] / 100

    def build(n):
        w = n.where()
        x, y, z = n.xyz(w)
        u, v = (n.m("ADD", x, y), z) if wall else (x, y)
        r = n.random(n.m("FLOOR", n.m("DIVIDE", u, a)), n.m("FLOOR", n.m("DIVIDE", v, b)))
        cloud = n.step(n.noise(w, 3.0, 6, 0.6), 0.3, 0.7)
        c = n.mix(cloud, colour, other)
        if patches:                                       # dark stones in the tile
            cells = n.add("ShaderNodeTexVoronoi", {"Vector": w, "Scale": 13.0})
            spots = n.step(n.m("ADD", cells, n.m("MULTIPLY", n.noise(w, 9.0, 3), 0.5)), 0.52, 0.42)
            c = n.mix(n.m("MULTIPLY", spots, patches), c, tuple(0.35 * q for q in colour))
        c = n.mix(n.m("MULTIPLY", r, 0.12), c, (0.05, 0.05, 0.05))
        gap = n.m("MAXIMUM", n.joint(u, a, 0.005), n.joint(v, b, 0.005))
        return {"Base Color": n.mix(gap, c, joint), "Roughness": n.m("ADD", 0.38, n.m("MULTIPLY", gap, 0.4))}
    return build


def speckle(colour, other, scale, detail=4):
    def build(n):
        return {"Base Color": n.mix(n.step(n.noise(n.where(), scale, detail, 0.6), 0.3, 0.7), colour, other)}
    return build


def brushed(n):
    """Stainless steel with fine lines that run sideways."""
    x, y, z = n.xyz(n.where())
    lines = n.noise(n.vec(n.m("MULTIPLY", n.m("ADD", x, y), 2.0), 0.0, n.m("MULTIPLY", z, 420.0)), 1.0, 3, 0.6)
    return {"Base Color": n.mix(lines, (0.50, 0.505, 0.51), (0.66, 0.665, 0.67)),
            "Roughness": n.m("ADD", 0.20, n.m("MULTIPLY", lines, 0.14))}


def here(n):
    """The place on the object itself: the pattern stays with a piece when it is moved or turned."""
    return n.add("ShaderNodeTexCoord", out="Object")


def bump(n, height, much=0.3, deep=0.001):
    return n.add("ShaderNodeBump", {"Strength": much, "Distance": deep, "Height": height})


def light_oak(axis):
    """Oak decor with straight grain. axis: the way of the grain on the piece, 0 is x, 1 is y, 2 is z."""
    def build(n):
        q = list(n.xyz(here(n)))
        along = n.m("ADD", q.pop(axis), n.m("MULTIPLY", n.add("ShaderNodeObjectInfo", out="Random"), 30.0))
        a, b = q
        bend = n.m("MULTIPLY", n.noise(n.vec(n.m("MULTIPLY", along, 1.1), n.m("MULTIPLY", a, 3.0), b), 1.0, 2), 0.05)
        a, b = n.m("ADD", a, bend), n.m("ADD", b, bend)
        wide = n.noise(n.vec(n.m("MULTIPLY", along, 0.8), n.m("MULTIPLY", a, 52.0), n.m("MULTIPLY", b, 52.0)), 1.0, 3, 0.6)
        fine = n.noise(n.vec(n.m("MULTIPLY", along, 5.0), n.m("MULTIPLY", a, 260.0), n.m("MULTIPLY", b, 260.0)), 1.0, 4, 0.7)
        c = n.mix(n.step(wide, 0.25, 0.72), (0.49, 0.365, 0.235), (0.66, 0.525, 0.365))
        c = n.mix(n.m("MULTIPLY", n.step(fine, 0.62, 0.38), 0.38), c, (0.36, 0.24, 0.135))
        return {"Base Color": c, "Roughness": n.m("ADD", 0.42, n.m("MULTIPLY", fine, 0.15)),
                "Normal": bump(n, fine, 0.12, 0.0006)}
    return build


def mesh_cloth(n):
    """Woven mesh with real holes. From far away the holes melt into an even, half open cloth."""
    u, v, _ = n.xyz(n.add("ShaderNodeTexCoord", out="UV"))
    fu, fv = (n.m("ABSOLUTE", n.m("SUBTRACT", n.m("FRACT", n.m("DIVIDE", q, 0.42)), 0.5)) for q in (u, v))
    near = n.m("MAXIMUM", n.step(fu, 0.25, 0.33), n.step(fv, 0.27, 0.35))
    away = n.step(n.add("ShaderNodeCameraData", out="View Distance"), 1.1, 2.6)
    cover = n.add("ShaderNodeMix", (away, None, near, 0.62), 0)
    round_ = n.m("MAXIMUM", fu, fv)
    return {"Alpha": cover, "Normal": bump(n, round_, 0.5, 0.001)}


def cloth(a, b, size=900.0, spots=70.0, much=0.35, sheen=0.25):
    """Woven upholstery in two tones."""
    def build(n):
        w = here(n)
        x, y, z = n.xyz(w)
        fine = n.noise(w, size, 2, 0.6)
        thread = n.m("MULTIPLY", n.m("SINE", n.m("MULTIPLY", n.m("ADD", x, z), 2600.0)),
                     n.m("SINE", n.m("MULTIPLY", n.m("ADD", y, n.m("MULTIPLY", z, 0.7)), 2600.0)))
        near = n.step(n.add("ShaderNodeCameraData", out="View Distance"), 2.2, 0.9)       # too fine from far away
        weave = n.m("ADD", fine, n.m("MULTIPLY", n.m("MULTIPLY", thread, 0.35), near))
        c = n.mix(n.step(n.m("ADD", n.m("MULTIPLY", weave, 0.9), n.m("MULTIPLY", n.noise(w, spots, 3), 0.1)), 0.30, 0.70), a, b)
        return {"Base Color": c, "Normal": bump(n, weave, much, 0.0008),
                "Sheen Weight": sheen, "Sheen Roughness": 0.5}
    return build


def melange(n):
    """Short, dense carpet: loops of light, middle and darker grey yarn, mixed without a pattern."""
    w = n.where()
    loop = n.add("ShaderNodeTexVoronoi", {"Vector": w, "Scale": 230.0}, "Color")       # one loop is about 4 mm
    yarn = n.xyz(loop)[0]
    flecks = n.step(n.noise(w, 85.0, 4, 0.7), 0.32, 0.68)           # these are still seen from across the room
    c = n.mix(flecks, (0.430, 0.432, 0.436), (0.690, 0.690, 0.684))
    c = n.mix(n.m("MULTIPLY", n.step(yarn, 0.80, 0.86), 0.45), c, (0.250, 0.252, 0.258))
    c = n.mix(n.m("MULTIPLY", n.step(yarn, 0.20, 0.14), 0.45), c, (0.820, 0.818, 0.808))
    c = n.mix(n.m("MULTIPLY", n.step(n.noise(w, 1.6, 3), 0.35, 0.65), 0.06), c, (0.25, 0.25, 0.255))
    loops = n.m("ADD", n.noise(w, 260.0, 2, 0.6), n.m("MULTIPLY", yarn, 0.3))
    return {"Base Color": c, "Normal": bump(n, loops, 0.45, 0.0015), "Sheen Weight": 0.15, "Sheen Roughness": 0.6}


def worn(n):
    """Vintage fabric: soft, with lighter worn places."""
    w = here(n)
    old = n.step(n.noise(w, 7.0, 6, 0.65), 0.35, 0.7)
    fine = n.noise(w, 700.0, 2, 0.6)
    c = n.mix(old, (0.115, 0.090, 0.070), (0.235, 0.190, 0.150))
    return {"Base Color": n.mix(n.m("MULTIPLY", fine, 0.35), c, (0.06, 0.045, 0.035)),
            "Roughness": n.m("ADD", 0.62, n.m("MULTIPLY", old, 0.2)), "Normal": bump(n, fine, 0.3, 0.0008),
            "Sheen Weight": 0.3}


def fig_leaf(n):
    """u runs from -1 to 1 across the leaf, v from 0 at the stalk to 1 at the tip."""
    u, v, _ = n.xyz(n.add("ShaderNodeTexCoord", out="UV"))
    side = n.m("ABSOLUTE", u)
    wave = n.m("ABSOLUTE", n.m("SUBTRACT", n.m("FRACT", n.m("MULTIPLY", n.m("SUBTRACT", v, n.m("MULTIPLY", side, 0.13)), 8.5)), 0.5))
    ribs = n.m("MULTIPLY", n.step(wave, 0.055, 0.0), n.step(side, 1.0, 0.55))
    middle = n.step(side, 0.055, 0.02)
    veins = n.m("MAXIMUM", middle, n.m("MULTIPLY", ribs, 0.55))
    one = n.add("ShaderNodeNewGeometry", out="Random Per Island")
    back = n.add("ShaderNodeNewGeometry", out="Backfacing")
    net = n.noise(here(n), 55.0, 4, 0.6)
    c = n.mix(one, (0.034, 0.105, 0.020), (0.080, 0.195, 0.032))
    c = n.mix(n.m("MULTIPLY", net, 0.35), c, (0.09, 0.20, 0.035))
    c = n.mix(n.m("MULTIPLY", veins, 0.75), c, (0.26, 0.38, 0.12))
    height = n.m("SUBTRACT", n.m("MULTIPLY", wave, 1.6), n.m("MULTIPLY", veins, 0.8))
    return {"Base Color": n.mix(n.m("MULTIPLY", back, 0.7), c, (0.24, 0.36, 0.13)),
            "Roughness": n.m("ADD", 0.43, n.m("MULTIPLY", back, 0.25)), "Normal": bump(n, height, 0.30, 0.0025)}


def sword_leaf(n):
    """u runs from -1 to 1 across the leaf, v along it in centimetres: dark bands and a yellow edge."""
    u, v, _ = n.xyz(n.add("ShaderNodeTexCoord", out="UV"))
    one = n.add("ShaderNodeNewGeometry", out="Random Per Island")
    shift = n.m("MULTIPLY", one, 90.0)
    waves = n.noise(n.vec(n.m("MULTIPLY", u, 1.1), n.m("MULTIPLY", v, 0.75), shift), 1.0, 5, 0.62)
    fine = n.noise(n.vec(n.m("MULTIPLY", u, 16.0), n.m("MULTIPLY", v, 0.25), shift), 1.0, 3)
    c = n.mix(n.step(waves, 0.42, 0.56), (0.022, 0.066, 0.026), (0.150, 0.225, 0.105))
    c = n.mix(n.m("MULTIPLY", fine, 0.3), c, (0.04, 0.11, 0.035))
    rim = n.m("ADD", n.m("ABSOLUTE", u), n.m("MULTIPLY", n.m("SUBTRACT", n.noise(n.vec(v, shift), 0.6, 3), 0.5), 0.16))
    return {"Base Color": n.mix(n.step(rim, 0.76, 0.82), c, (0.56, 0.52, 0.17)),
            "Roughness": 0.36, "Normal": bump(n, fine, 0.25, 0.0015)}


def earth(n):
    w = here(n)
    big = n.noise(w, 60.0, 6, 0.7)
    return {"Base Color": n.mix(n.step(big, 0.35, 0.65), (0.018, 0.012, 0.008), (0.085, 0.060, 0.042)),
            "Normal": bump(n, big, 0.9, 0.006)}


def stem(n):
    x, y, z = n.xyz(here(n))
    rings = n.noise(n.vec(n.m("MULTIPLY", x, 40.0), n.m("MULTIPLY", y, 40.0), n.m("MULTIPLY", z, 130.0)), 1.0, 4, 0.6)
    return {"Base Color": n.mix(rings, (0.11, 0.075, 0.048), (0.27, 0.205, 0.145)), "Normal": bump(n, rings, 0.7, 0.003)}


def lawn(n):
    w = n.where()
    c = n.mix(n.step(n.noise(w, 0.06, 3), 0.35, 0.65), (0.085, 0.19, 0.035), (0.15, 0.27, 0.06))
    return {"Base Color": n.mix(n.m("MULTIPLY", n.step(n.noise(w, 1.7, 5, 0.7), 0.35, 0.7), 0.45), c,
                                (0.05, 0.115, 0.02))}


def paving(a, b):
    def build(n):
        x, y, _ = n.xyz(n.where())
        r = n.random(n.m("FLOOR", n.m("DIVIDE", x, a)), n.m("FLOOR", n.m("DIVIDE", y, b)))
        c = n.mix(r, (0.44, 0.41, 0.37), (0.56, 0.53, 0.48))
        return {"Base Color": n.mix(n.m("MAXIMUM", n.joint(x, a, 0.03), n.joint(y, b, 0.03)), c, (0.3, 0.28, 0.26))}
    return build


def curtain_wall(dark, light, floor=3.6, bay=1.5):
    """The front of a glass office block: floors, bars, and panes that mirror the sky."""
    def build(n):
        x, y, z = n.xyz(n.where())
        nx = n.m("ABSOLUTE", n.xyz(n.add("ShaderNodeNewGeometry", out="Normal"))[0])
        u = n.add("ShaderNodeMix", (n.m("GREATER_THAN", nx, 0.5), None, x, y), 0)
        level = n.m("DIVIDE", n.m("ADD", z, 6.0), floor)
        r = n.random(n.m("FLOOR", n.m("DIVIDE", u, bay)), n.m("FLOOR", level), 2.0)
        sky = n.m("ADD", n.m("MULTIPLY", n.step(z, -6.0, 60.0), 0.55), n.m("MULTIPLY", r, 0.30))
        clouds = n.step(n.noise(n.vec(n.m("MULTIPLY", u, 0.03), n.m("MULTIPLY", z, 0.05), 1.0), 1.0, 3), 0.4, 0.65)
        glass = n.mix(n.m("ADD", sky, n.m("MULTIPLY", clouds, 0.25)), dark, light)
        band = n.m("LESS_THAN", n.m("FRACT", level), 0.17)
        bars = n.m("MAXIMUM", n.joint(u, bay, 0.10), n.joint(u, bay * 6, 0.5))
        c = n.mix(band, glass, tuple(0.55 * q + 0.03 for q in dark))
        return {"Base Color": n.mix(bars, c, (0.50, 0.55, 0.56))}
    return build


def cladding(n):
    """Flat panels in three browns, as on the other wing."""
    x, y, z = n.xyz(n.where())
    u = n.m("ADD", x, y)
    r = n.random(n.m("FLOOR", n.m("DIVIDE", u, 1.6)), n.m("FLOOR", n.m("DIVIDE", z, 1.5)))
    c = n.mix(r, (0.27, 0.215, 0.18), (0.32, 0.26, 0.22))
    return {"Base Color": n.mix(n.m("MAXIMUM", n.joint(u, 1.6, 0.02), n.joint(z, 1.5, 0.02)), c, (0.16, 0.12, 0.10))}


def leaves(a, b):
    def build(n):
        r = n.add("ShaderNodeObjectInfo", out="Random")
        g = n.add("ShaderNodeNewGeometry", out="Random Per Island")
        c = n.mix(g, a, b)
        return {"Base Color": n.mix(n.m("MULTIPLY", r, 0.35), c, (0.20, 0.24, 0.05))}
    return build


def glass(name):
    mat = bpy.data.materials.new(name)
    n = Nodes(mat.node_tree)
    clear = n.add("ShaderNodeBsdfTransparent", ((0.95, 0.975, 0.965, 1),))
    shine = n.add("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": 0.02})
    n.add("ShaderNodeOutputMaterial", (n.add("ShaderNodeMixShader", (0.045, clear, shine)),))
    mat.surface_render_method = "BLENDED"
    mat.diffuse_color = (0.7, 0.8, 0.8, 0.3)
    return mat


def make():
    """All materials by name."""
    beige, taupe = (0.36, 0.315, 0.26), (0.30, 0.25, 0.20)
    grey = (0.20, 0.19, 0.17)
    looks = dict(
        wall=dict(colour=(0.90, 0.90, 0.89), rough=0.9, spec=0.2, glow=0.10),
        cut=dict(colour=(0.16, 0.17, 0.19), rough=0.9),
        ceiling=dict(colour=(0.90, 0.90, 0.89), rough=0.95, spec=0.1, glow=0.24),
        paint=dict(colour=(0.90, 0.90, 0.89), rough=0.35, glow=0.08),
        render=dict(rough=0.95, spec=0.1, build=speckle((0.27, 0.235, 0.20), (0.33, 0.29, 0.25), 40)),
        soffit=dict(rough=0.95, spec=0.1, build=speckle((0.27, 0.235, 0.20), (0.33, 0.29, 0.25), 40)),
        pillar=dict(colour=(0.66, 0.63, 0.56), rough=0.6),
        black=dict(colour=(0.016, 0.016, 0.018), rough=0.4),
        bronze=dict(colour=(0.05, 0.043, 0.04), rough=0.45, metal=0.3),
        steel=dict(colour=(0.62, 0.62, 0.63), rough=0.22, metal=1.0),
        ceramic=dict(colour=(0.88, 0.88, 0.87), rough=0.12),
        plastic=dict(colour=(0.82, 0.82, 0.81), rough=0.4),
        dark=dict(colour=(0.05, 0.05, 0.055), rough=0.5),
        mirror=dict(colour=(0.75, 0.78, 0.79), rough=0.05, metal=1.0),
        slab=dict(colour=(0.42, 0.42, 0.41), rough=0.95),
        oak=dict(build=oak, spec=0.4),
        kitchen_tiles=dict(build=tiles((0.33, 0.285, 0.235), (0.39, 0.34, 0.285))),
        kitchen_skirting=dict(colour=(0.33, 0.285, 0.235), rough=0.45),
        wet_floor=dict(build=tiles(beige, (0.42, 0.37, 0.31))),
        wet_wall=dict(build=tiles(beige, (0.42, 0.37, 0.31), wall=True, size=(60, 120))),
        taupe_wall=dict(build=tiles(taupe, (0.34, 0.29, 0.24), wall=True, size=(60, 120))),
        stone_wall=dict(build=tiles(grey, (0.29, 0.275, 0.25), wall=True, size=(60, 120), patches=0.55)),
        terrace_tiles=dict(build=tiles((0.42, 0.41, 0.385), (0.52, 0.51, 0.48), joint=(0.18, 0.17, 0.16))),
        # kitchen
        tortora=dict(colour=(0.50, 0.435, 0.36), rough=0.6, spec=0.3),
        fango=dict(colour=(0.20, 0.165, 0.135), rough=0.65, spec=0.3),
        worktop=dict(rough=0.45, build=speckle((0.026, 0.026, 0.028), (0.05, 0.05, 0.052), 60)),
        brushed=dict(metal=0.95, build=brushed),
        oven=dict(colour=(0.012, 0.012, 0.013), rough=0.08),
        oven_window=dict(colour=(0.055, 0.055, 0.058), rough=0.06),
        marks=dict(colour=(0.35, 0.35, 0.36), rough=0.4),
        # furniture
        white=dict(colour=(0.84, 0.84, 0.83), rough=0.42),
        white_steel=dict(colour=(0.80, 0.80, 0.80), rough=0.34),
        printer=dict(colour=(0.80, 0.80, 0.785), rough=0.48),
        light_oak_x=dict(build=light_oak(0)),
        light_oak_y=dict(build=light_oak(1)),
        light_oak_z=dict(build=light_oak(2)),
        cashmere=dict(colour=(0.575, 0.535, 0.475), rough=0.55, spec=0.35),
        alu=dict(colour=(0.62, 0.625, 0.63), rough=0.32, metal=0.9),
        chrome=dict(colour=(0.55, 0.555, 0.565), rough=0.07, metal=1.0),
        chair_plastic=dict(colour=(0.024, 0.024, 0.026), rough=0.42),
        chair_mesh=dict(colour=(0.040, 0.040, 0.043), rough=0.55, build=mesh_cloth),
        chair_cloth=dict(rough=0.95, spec=0.15, build=cloth((0.009, 0.009, 0.010), (0.036, 0.036, 0.039), sheen=0.08)),
        rubber=dict(colour=(0.035, 0.035, 0.037), rough=0.75),
        brown_cloth=dict(rough=0.95, spec=0.2, build=cloth((0.250, 0.155, 0.095), (0.455, 0.305, 0.200))),
        thread=dict(colour=(0.74, 0.65, 0.54), rough=0.8),
        vintage=dict(spec=0.25, build=worn),
        dark_thread=dict(colour=(0.045, 0.035, 0.028), rough=0.8),
        black_steel=dict(colour=(0.018, 0.018, 0.020), rough=0.42, metal=0.35),
        graphite=dict(rough=0.55, build=speckle((0.042, 0.043, 0.047), (0.075, 0.076, 0.082), 25)),
        board=dict(colour=(0.88, 0.89, 0.89), rough=0.12),
        board_frame=dict(colour=(0.30, 0.305, 0.315), rough=0.36, metal=0.85),
        canvas=dict(colour=(0.80, 0.79, 0.76), rough=0.9, spec=0.2),
        felt=dict(colour=(0.014, 0.014, 0.015), rough=1.0, spec=0.05),
        pen_black=dict(colour=(0.012, 0.012, 0.014), rough=0.4),
        pen_blue=dict(colour=(0.012, 0.07, 0.42), rough=0.4),
        pen_red=dict(colour=(0.55, 0.018, 0.015), rough=0.4),
        pen_green=dict(colour=(0.012, 0.24, 0.06), rough=0.4),
        gloss_black=dict(colour=(0.008, 0.008, 0.010), rough=0.10),
        keys=dict(colour=(0.028, 0.028, 0.031), rough=0.55),
        laptop=dict(colour=(0.36, 0.37, 0.385), rough=0.36, metal=0.85),
        fig_leaf=dict(spec=0.32, build=fig_leaf),
        sword_leaf=dict(spec=0.45, build=sword_leaf),
        stem=dict(rough=0.85, build=stem),
        stalk=dict(colour=(0.13, 0.21, 0.05), rough=0.5),
        earth=dict(rough=1.0, spec=0.1, build=earth),
        pot_light=dict(rough=0.7, build=speckle((0.60, 0.575, 0.535), (0.68, 0.655, 0.615), 45)),
        pot_dark=dict(rough=0.6, build=speckle((0.060, 0.062, 0.066), (0.085, 0.087, 0.092), 60)),
        led=dict(colour=(1.0, 0.98, 0.94), glow=9.0),
        carpet=dict(rough=1.0, spec=0.1, build=melange),
        # server room
        antistatic=dict(rough=0.5, build=tiles((0.235, 0.265, 0.29), (0.285, 0.315, 0.34), joint=(0.15, 0.17, 0.19))),
        hose=dict(colour=(0.72, 0.72, 0.71), rough=0.5),
        led_green=dict(colour=(0.05, 0.85, 0.22), glow=3.0),
        note=dict(colour=(0.95, 0.60, 0.06), rough=0.6, glow=0.15),
        # the screens
        screen=dict(colour=(0.0125, 0.0155, 0.022), rough=0.25, glow=1.0),
        screen_side=dict(colour=(0.0075, 0.0095, 0.014), rough=0.25, glow=1.0),
        screen_row=dict(colour=(0.026, 0.032, 0.045), rough=0.25, glow=1.0),
        screen_bar=dict(colour=(0.030, 0.115, 0.30), rough=0.25, glow=1.0),
        code_plain=dict(colour=(0.60, 0.66, 0.74), glow=1.0),
        code_key=dict(colour=(0.52, 0.24, 0.72), glow=1.0),
        code_text=dict(colour=(0.62, 0.30, 0.14), glow=1.0),
        code_number=dict(colour=(0.42, 0.62, 0.28), glow=1.0),
        code_name=dict(colour=(0.12, 0.45, 0.80), glow=1.0),
        code_note=dict(colour=(0.16, 0.25, 0.17), glow=1.0),
        code_line=dict(colour=(0.095, 0.115, 0.145), glow=1.0),
        # terrace
        cover=dict(colour=(0.030, 0.029, 0.029), rough=0.42),
        hole=dict(colour=(0.0, 0.0, 0.0), rough=1.0, spec=0.0),
        # outside
        asphalt=dict(rough=0.95, build=speckle((0.095, 0.097, 0.10), (0.13, 0.13, 0.135), 3), far=True),
        marking=dict(colour=(0.78, 0.78, 0.76), rough=0.8),
        kerb=dict(colour=(0.50, 0.49, 0.47), rough=0.9),
        lawn=dict(rough=1.0, spec=0.05, build=lawn, far=True),
        paving=dict(rough=0.9, build=paving(1.2, 0.8), far=True),
        path=dict(rough=0.95, build=speckle((0.50, 0.45, 0.37), (0.58, 0.53, 0.45), 2), far=True),
        city=dict(rough=0.95, build=speckle((0.30, 0.33, 0.28), (0.38, 0.39, 0.36), 0.02), far=True),
        bark=dict(colour=(0.13, 0.095, 0.07), rough=0.95),
        leaves=dict(rough=0.8, spec=0.15, build=leaves((0.055, 0.135, 0.02), (0.13, 0.25, 0.05)), far=True),
        block_a=dict(rough=0.25, build=curtain_wall((0.035, 0.12, 0.13), (0.40, 0.62, 0.66)), far=True),
        block_b=dict(rough=0.25, build=curtain_wall((0.04, 0.085, 0.14), (0.42, 0.58, 0.72), 3.8, 1.8), far=True),
        block_c=dict(rough=0.25, build=curtain_wall((0.05, 0.10, 0.10), (0.50, 0.62, 0.60), 3.6, 1.35), far=True),
        skyline=dict(rough=0.8, build=curtain_wall((0.22, 0.25, 0.28), (0.50, 0.55, 0.60), 3.2, 3.0), far=True),
        roof=dict(colour=(0.40, 0.40, 0.39), rough=0.95, far=True),
        cladding=dict(rough=0.75, build=cladding, far=True),
        white_frame=dict(colour=(0.80, 0.80, 0.78), rough=0.7, far=True),
        loggia=dict(colour=(0.115, 0.095, 0.085), rough=0.9, far=True),
        shop=dict(colour=(0.05, 0.022, 0.022), rough=0.4, far=True),
        pane_a=dict(colour=(0.06, 0.085, 0.10), rough=0.08, far=True),
        pane_b=dict(colour=(0.17, 0.22, 0.25), rough=0.08, far=True),
        pane_c=dict(colour=(0.38, 0.44, 0.47), rough=0.08, far=True),
    )
    made = {name: material(name, **kw) for name, kw in looks.items()}
    for name in ("ceiling", "soffit"):              # seen from below only, so we can look in from above
        made[name].use_backface_culling = True
    made["lamp"] = material("lamp", (1, 0.97, 0.92), 0.5, glow=1.0)
    made["glass"] = glass("glass")
    return made


def sky(world, light=0.80):
    """What the camera sees is a sky with a few clouds; what lights the rooms is plain white."""
    n = Nodes(world.node_tree)
    x, y, z = n.xyz(n.add("ShaderNodeTexCoord", out="Generated"))
    up = n.m("MAXIMUM", z, 0.0)
    blue = n.mix(n.m("POWER", up, 0.55), HORIZON, ZENITH)
    flat = n.m("ADD", up, 0.12)
    c = n.noise(n.vec(n.m("DIVIDE", x, flat), n.m("DIVIDE", y, flat), 4.0), 0.9, 6, 0.58)
    clouds = n.m("MULTIPLY", n.step(c, 0.50, 0.72), n.step(up, 0.02, 0.2))
    seen = n.add("ShaderNodeBackground", (n.mix(n.m("MULTIPLY", clouds, 0.8), blue, (0.95, 0.96, 0.97)), 1.0))
    lit = n.add("ShaderNodeBackground", ((1.0, 0.995, 0.985, 1), light))
    eye = n.add("ShaderNodeLightPath", out="Is Camera Ray")
    n.add("ShaderNodeOutputWorld", (n.add("ShaderNodeMixShader", (eye, lit, seen)),))
