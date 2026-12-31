"""All materials, made from formulas. No pictures are used."""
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
            "Roughness": n.m("ADD", 0.30, n.m("MULTIPLY", lines, 0.16))}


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
        brushed=dict(metal=0.85, build=brushed),
        oven=dict(colour=(0.012, 0.012, 0.013), rough=0.08),
        oven_window=dict(colour=(0.055, 0.055, 0.058), rough=0.06),
        marks=dict(colour=(0.35, 0.35, 0.36), rough=0.4),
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
