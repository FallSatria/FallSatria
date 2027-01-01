"""Generate Baked Animated 3D J.A.R.V.I.S. Wireframe Sphere SVG for assets/stark/hero.svg.

Uses Python standard library only (math, os). Produces a pure GitHub-compatible SVG
with SMIL <animate> and inline CSS @keyframes (zero <script>, zero <foreignObject>,
zero external fonts, zero heavy blur filters).
"""

import math
import os


# ==================== CONFIGURATION ====================
WIDTH = 900
HEIGHT = 240

# Large dramatic 3D J.A.R.V.I.S. sphere positioned right-center
CX = 675.0
CY = 122.0
SPHERE_RADIUS = 110.0  # Projected silhouette radius ~112.4px (within 105-118px)
CAMERA_DIST = 540.0
TILT_X_DEG = 20.0  # 18-22 deg tilt around X-axis

# Smooth 360-degree loop configuration (36-48 keyframes, 18s cycle)
NUM_FRAMES = 40  # 41 keyframe samples (9 deg/step, frame 0 repeated at end for seamless wrap)
DURATION_SEC = "18s"

OUTPUT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
    "stark",
    "hero.svg",
)


# ==================== 3D MATH HELPERS ====================
def normalize(v):
    x, y, z = v
    length = math.sqrt(x * x + y * y + z * z)
    return (x / length, y / length, z / length)


def dist3(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def rot_x(v, rad):
    x, y, z = v
    c, s = math.cos(rad), math.sin(rad)
    return (x, y * c - z * s, y * s + z * c)


def rot_y(v, rad):
    x, y, z = v
    c, s = math.cos(rad), math.sin(rad)
    return (x * c + z * s, y, -x * s + z * c)


def rot_z(v, rad):
    x, y, z = v
    c, s = math.cos(rad), math.sin(rad)
    return (x * c - y * s, x * s + y * c, z)


def project(v, radius=SPHERE_RADIUS):
    """True 3D perspective projection onto SVG 2D viewport."""
    x, y, z = v[0] * radius, v[1] * radius, v[2] * radius
    persp = CAMERA_DIST / (CAMERA_DIST - z)
    u = CX + x * persp
    w = CY - y * persp
    return u, w, v[2], persp


def fmt1(val):
    """Format number rounded to 1 decimal place cleanly for compact SVG output."""
    s = f"{val:.1f}"
    if s == "-0.0":
        return "0"
    if s.endswith(".0"):
        return s[:-2]
    return s


def fmt2_op(val):
    """Compact opacity string (2 decimals, stripping redundant leading/trailing zeros)."""
    v = max(0.0, min(1.0, val))
    s = f"{v:.2f}"
    if s.startswith("0."):
        s = s[1:]
    if "." in s and s.endswith("0"):
        s = s[:-1]
    return s


def lerp_hex(c_back, c_front, t):
    """Linear RGB color blend between two 6-digit hex colors."""
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = int(c_back[1:3], 16), int(c_back[3:5], 16), int(c_back[5:7], 16)
    r2, g2, b2 = int(c_front[1:3], 16), int(c_front[3:5], 16), int(c_front[5:7], 16)
    r = round(r1 + (r2 - r1) * t)
    g = round(g1 + (g2 - g1) * t)
    b = round(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


# ==================== GEODESIC ICOSPHERE BUILDER ====================
def build_geodesic_icosphere():
    """Build a subdivision-1 geodesic icosphere (42 vertices, 120 edges)."""
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    raw_verts = [
        (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
        (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
        (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
    ]
    verts = [normalize(v) for v in raw_verts]
    hub_count = len(verts)  # First 12 vertices are icosahedral hubs

    # Derive exact 20 triangular faces mathematically from unit edge length
    edge_len = 2.0 / math.sqrt(1.0 + phi * phi)
    tol = 0.05
    faces = []
    n0 = len(verts)
    for i in range(n0):
        for j in range(i + 1, n0):
            if abs(dist3(verts[i], verts[j]) - edge_len) < tol:
                for k in range(j + 1, n0):
                    if (
                        abs(dist3(verts[i], verts[k]) - edge_len) < tol
                        and abs(dist3(verts[j], verts[k]) - edge_len) < tol
                    ):
                        faces.append((i, j, k))
    assert len(faces) == 20, f"Expected 20 icosahedron faces, got {len(faces)}"

    # Subdivide each triangle once onto the unit sphere
    midpoint_cache = {}

    def get_midpoint(a, b):
        key = (a, b) if a < b else (b, a)
        if key in midpoint_cache:
            return midpoint_cache[key]
        va, vb = verts[a], verts[b]
        mid = normalize(((va[0] + vb[0]) * 0.5, (va[1] + vb[1]) * 0.5, (va[2] + vb[2]) * 0.5))
        idx = len(verts)
        verts.append(mid)
        midpoint_cache[key] = idx
        return idx

    sub_faces = []
    for a, b, c in faces:
        ab = get_midpoint(a, b)
        bc = get_midpoint(b, c)
        ca = get_midpoint(c, a)
        sub_faces.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])

    edge_set = set()
    for a, b, c in sub_faces:
        for u, v in ((a, b), (b, c), (c, a)):
            edge_set.add((u, v) if u < v else (v, u))

    edges = sorted(edge_set)
    assert len(verts) == 42 and len(edges) == 120
    return verts, edges, hub_count


# ==================== 3D ORBITAL RING BUILDER ====================
def ring_point(phi_rad, tilt_x_rad, tilt_z_rad):
    """Point on a 3D unit circle tilted in X and Z."""
    v = (math.cos(phi_rad), 0.0, math.sin(phi_rad))
    v = rot_x(v, tilt_x_rad)
    v = rot_z(v, tilt_z_rad)
    return v


def build_static_ring_halves(radius, tilt_x_deg, tilt_z_deg, samples=72):
    """Split a tilted 3D orbit ring into continuous back (z<=0) and front (z>=0) polylines."""
    tx = math.radians(tilt_x_deg)
    tz = math.radians(tilt_z_deg)
    pts = []
    for i in range(samples + 1):
        phi = (2.0 * math.pi * i) / samples
        v = ring_point(phi, tx, tz)
        u, w, z, _ = project(v, radius=radius)
        pts.append((u, w, z))

    def collect_runs(want_front):
        paths = []
        run = []
        for u, w, z in pts:
            is_front = z >= 0.0
            if is_front == want_front:
                run.append((u, w))
            else:
                if len(run) >= 2:
                    paths.append(run)
                run = []
        if len(run) >= 2:
            paths.append(run)
        d_parts = []
        for r in paths:
            coords = [f"{fmt1(r[0][0])},{fmt1(r[0][1])}"] + [
                f"L{fmt1(x)},{fmt1(y)}" for x, y in r[1:]
            ]
            d_parts.append("M" + "".join(coords))
        return " ".join(d_parts)

    return collect_runs(False), collect_runs(True)


def build_animated_ring_dashes(
    radius,
    tilt_x_deg,
    tilt_z_deg,
    num_dashes,
    dash_deg,
    spin_dir,
    op_back,
    op_front,
    dur,
):
    """Generate SMIL-animated 3D orbiting dash arcs with depth-driven opacity."""
    tx = math.radians(tilt_x_deg)
    tz = math.radians(tilt_z_deg)
    dash_rad = math.radians(dash_deg)
    elements = []

    for j in range(num_dashes):
        base_phi = (2.0 * math.pi * j) / num_dashes
        d_frames = []
        op_frames = []
        for k in range(NUM_FRAMES + 1):
            theta = (2.0 * math.pi * k) / NUM_FRAMES
            phi0 = base_phi + spin_dir * theta
            phi_mid = phi0 + dash_rad * 0.5
            phi1 = phi0 + dash_rad

            p0 = project(ring_point(phi0, tx, tz), radius=radius)
            pm = project(ring_point(phi_mid, tx, tz), radius=radius)
            p1 = project(ring_point(phi1, tx, tz), radius=radius)

            d_frames.append(
                f"M{fmt1(p0[0])},{fmt1(p0[1])}L{fmt1(pm[0])},{fmt1(pm[1])}L{fmt1(p1[0])},{fmt1(p1[1])}"
            )
            depth = max(0.0, min(1.0, (pm[2] + 1.0) * 0.5))
            s = depth ** 1.4
            op_frames.append(fmt2_op(op_back + (op_front - op_back) * s))

        d_vals = ";".join(d_frames)
        op_vals = ";".join(op_frames)
        elements.append(
            f'<path d="{d_frames[0]}">'
            f'<animate attributeName="d" values="{d_vals}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="stroke-opacity" values="{op_vals}" dur="{dur}" repeatCount="indefinite"/>'
            f"</path>"
        )
    return "\n".join(elements)


# ==================== MAIN SVG GENERATOR ====================
def generate_hero_svg():
    verts, edges, hub_count = build_geodesic_icosphere()
    tilt_rad = math.radians(TILT_X_DEG)

    # Precompute projected 3D vertices for every keyframe (0..NUM_FRAMES inclusive)
    proj_frames = []
    for k in range(NUM_FRAMES + 1):
        theta = (2.0 * math.pi * k) / NUM_FRAMES
        frame_pts = []
        for v in verts:
            vr = rot_y(v, theta)
            vt = rot_x(vr, tilt_rad)
            frame_pts.append(project(vt, radius=SPHERE_RADIUS))
        proj_frames.append(frame_pts)

    # Build 120 geodesic wireframe edges with true depth shading (opacity + color)
    edge_elements = []
    for a, b in edges:
        d_frames = []
        op_frames = []
        col_frames = []
        for k in range(NUM_FRAMES + 1):
            pa = proj_frames[k][a]
            pb = proj_frames[k][b]
            d_frames.append(f"M{fmt1(pa[0])},{fmt1(pa[1])}L{fmt1(pb[0])},{fmt1(pb[1])}")
            z_mid = (pa[2] + pb[2]) * 0.5
            depth = max(0.0, min(1.0, (z_mid + 1.0) * 0.5))
            s = depth ** 1.35
            # Front: sharp & bright (0.55-0.83, #38BDF8); Back: muted (0.11-0.22, #0284C7)
            op = 0.11 + 0.72 * s
            op_frames.append(fmt2_op(op))
            col_frames.append(lerp_hex("#0284C7", "#38BDF8", s))

        edge_elements.append(
            f'<path d="{d_frames[0]}" stroke="{col_frames[0]}" stroke-opacity="{op_frames[0]}">'
            f'<animate attributeName="d" values="{";".join(d_frames)}" dur="{DURATION_SEC}" repeatCount="indefinite"/>'
            f'<animate attributeName="stroke-opacity" values="{";".join(op_frames)}" dur="{DURATION_SEC}" repeatCount="indefinite"/>'
            f'<animate attributeName="stroke" values="{";".join(col_frames)}" dur="{DURATION_SEC}" repeatCount="indefinite"/>'
            f"</path>"
        )

    # Build glowing surface vertex nodes (select icosahedral hubs in J.A.R.V.I.S. Amber, rest Cyan)
    amber_hubs = {0, 3, 5, 8, 10}  # 5 balanced icosahedral focal nodes across the globe
    node_elements = []
    for idx in range(len(verts)):
        is_hub = idx < hub_count
        is_amber = idx in amber_hubs
        base_r = 2.4 if is_amber else (1.95 if is_hub else 1.25)
        color = "#F59E0B" if is_amber else "#38BDF8"

        cx_frames = []
        cy_frames = []
        r_frames = []
        op_frames = []
        for k in range(NUM_FRAMES + 1):
            u, w, z, persp = proj_frames[k][idx]
            depth = max(0.0, min(1.0, (z + 1.0) * 0.5))
            s = depth ** 1.35
            r_val = base_r * persp * (0.68 + 0.44 * s)
            op_val = (0.14 + 0.80 * s) if is_hub else (0.10 + 0.66 * s)
            cx_frames.append(fmt1(u))
            cy_frames.append(fmt1(w))
            r_frames.append(fmt1(r_val))
            op_frames.append(fmt2_op(op_val))

        r_anim = (
            f'<animate attributeName="r" values="{";".join(r_frames)}" dur="{DURATION_SEC}" repeatCount="indefinite"/>'
            if is_hub
            else ""
        )
        r_init = r_frames[0] if is_hub else "1.3"
        node_elements.append(
            f'<circle cx="{cx_frames[0]}" cy="{cy_frames[0]}" r="{r_init}" fill="{color}" fill-opacity="{op_frames[0]}">'
            f'<animate attributeName="cx" values="{";".join(cx_frames)}" dur="{DURATION_SEC}" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{";".join(cy_frames)}" dur="{DURATION_SEC}" repeatCount="indefinite"/>'
            f"{r_anim}"
            f'<animate attributeName="fill-opacity" values="{";".join(op_frames)}" dur="{DURATION_SEC}" repeatCount="indefinite"/>'
            f"</circle>"
        )

    # Build 2 counter-rotating tilted 3D orbital rings
    # Ring 1: Cyan dashed ring (counter-rotating opposite to sphere)
    ring1_back, ring1_front = build_static_ring_halves(130.0, 68.0, -18.0)
    ring1_dashes = build_animated_ring_dashes(
        radius=130.0,
        tilt_x_deg=68.0,
        tilt_z_deg=-18.0,
        num_dashes=16,
        dash_deg=11.5,
        spin_dir=-1.0,
        op_back=0.14,
        op_front=0.76,
        dur="22s",
    )

    # Ring 2: Very thin Amber/Cyan tilted orbital ring rotating in opposite direction to Ring 1
    ring2_back, ring2_front = build_static_ring_halves(142.0, 74.0, 23.0)
    ring2_dashes = build_animated_ring_dashes(
        radius=142.0,
        tilt_x_deg=74.0,
        tilt_z_deg=23.0,
        num_dashes=12,
        dash_deg=9.0,
        spin_dir=1.0,
        op_back=0.12,
        op_front=0.68,
        dur="26s",
    )

    # Subtle ambient background micro star / data particles (deterministic, serene)
    particles = [
        (468, 34, 1.1, "#38BDF8", "twinkle-a"),
        (518, 62, 0.9, "#94A3B8", "twinkle-b"),
        (542, 198, 1.2, "#38BDF8", "twinkle-c"),
        (492, 166, 0.85, "#F59E0B", "twinkle-b"),
        (586, 26, 1.0, "#BAE6FD", "twinkle-a"),
        (612, 214, 0.95, "#38BDF8", "twinkle-c"),
        (748, 22, 1.1, "#F59E0B", "twinkle-b"),
        (794, 48, 1.0, "#38BDF8", "twinkle-a"),
        (838, 86, 1.25, "#BAE6FD", "twinkle-c"),
        (864, 148, 0.95, "#38BDF8", "twinkle-b"),
        (824, 196, 1.15, "#F59E0B", "twinkle-a"),
        (772, 218, 0.9, "#94A3B8", "twinkle-c"),
        (874, 42, 0.85, "#38BDF8", "twinkle-c"),
        (444, 216, 0.9, "#38BDF8", "twinkle-a"),
    ]
    particle_svg = "\n".join(
        f'    <circle class="{cls}" cx="{px}" cy="{py}" r="{pr}" fill="{col}"/>'
        for px, py, pr, col, cls in particles
    )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="stark-hero-title stark-hero-desc">
  <title id="stark-hero-title">J.A.R.V.I.S. Greetings: Naufal Satria Pradana (@FallSatria)</title>
  <desc id="stark-hero-desc">Stark and J.A.R.V.I.S. animated 3D wireframe geodesic sphere banner introducing Naufal Satria Pradana, Informatics undergraduate in Surabaya, Indonesia and aspiring AI/ML Engineer.</desc>

  <style>
    @keyframes status-ring {{
      0% {{ transform: scale(1); opacity: 0.72; }}
      72% {{ transform: scale(2.4); opacity: 0; }}
      100% {{ transform: scale(2.4); opacity: 0; }}
    }}
    @keyframes amber-breathe {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    @keyframes core-pulse {{
      0%, 100% {{ transform: scale(1); opacity: 0.92; }}
      50% {{ transform: scale(1.12); opacity: 0.58; }}
    }}
    @keyframes core-ring-spin {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes star-twinkle-a {{
      0%, 100% {{ opacity: 0.16; }}
      50% {{ opacity: 0.62; }}
    }}
    @keyframes star-twinkle-b {{
      0%, 100% {{ opacity: 0.52; }}
      50% {{ opacity: 0.14; }}
    }}
    @keyframes star-twinkle-c {{
      0%, 100% {{ opacity: 0.24; }}
      40% {{ opacity: 0.68; }}
      80% {{ opacity: 0.12; }}
    }}
    .status-pulse {{
      animation: status-ring 2.8s cubic-bezier(0.2, 0.6, 0.3, 1) infinite;
    }}
    .amber-pulse {{
      animation: amber-breathe 2.8s ease-in-out infinite;
    }}
    .jarvis-core-pulse {{
      animation: core-pulse 3.6s ease-in-out infinite;
    }}
    .jarvis-core-ring {{
      animation: core-ring-spin 28s linear infinite;
    }}
    .twinkle-a {{ animation: star-twinkle-a 5.2s ease-in-out infinite; }}
    .twinkle-b {{ animation: star-twinkle-b 6.4s ease-in-out infinite; }}
    .twinkle-c {{ animation: star-twinkle-c 7.2s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .status-pulse,
      .amber-pulse,
      .jarvis-core-pulse,
      .jarvis-core-ring,
      .twinkle-a,
      .twinkle-b,
      .twinkle-c {{
        animation: none;
      }}
      .status-pulse {{ opacity: 0; }}
    }}
  </style>

  <defs>
    <linearGradient id="stark-hero-surface" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#131B2E"/>
      <stop offset="52%" stop-color="#111827"/>
      <stop offset="100%" stop-color="#0D1422"/>
    </linearGradient>
    <linearGradient id="stark-top-accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.9"/>
      <stop offset="46%" stop-color="#0284C7" stop-opacity="0.68"/>
      <stop offset="84%" stop-color="#1E3A5F" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#1E3A5F" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="stark-divider" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.68"/>
      <stop offset="32%" stop-color="#1E3A5F" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#1E3A5F" stop-opacity="0"/>
    </linearGradient>
    <!-- Smooth Left-to-Right Dark Scrim for High-Contrast Typography -->
    <linearGradient id="left-text-scrim" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#111827" stop-opacity="0.96"/>
      <stop offset="68%" stop-color="#111827" stop-opacity="0.90"/>
      <stop offset="84%" stop-color="#111827" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#111827" stop-opacity="0"/>
    </linearGradient>
    <!-- Controlled J.A.R.V.I.S. Amber + Cyan Core Radial Aura (zero heavy blur filter) -->
    <radialGradient id="jarvis-sphere-halo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#F59E0B" stop-opacity="0.20"/>
      <stop offset="28%" stop-color="#F59E0B" stop-opacity="0.09"/>
      <stop offset="62%" stop-color="#0284C7" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#111827" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="jarvis-amber-core" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FDE68A" stop-opacity="0.88"/>
      <stop offset="34%" stop-color="#F59E0B" stop-opacity="0.52"/>
      <stop offset="72%" stop-color="#F59E0B" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0"/>
    </radialGradient>
    <pattern id="blueprint-grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#38BDF8" stroke-width="0.6" stroke-opacity="0.04"/>
      <circle cx="0" cy="0" r="0.8" fill="#38BDF8" fill-opacity="0.05"/>
    </pattern>
    <clipPath id="hero-chamfer-clip">
      <polygon points="12,1 888,1 899,12 899,228 888,239 12,239 1,228 1,12"/>
    </clipPath>
  </defs>

  <!-- Main Chamfered Card Surface -->
  <polygon points="12,0.5 888,0.5 899.5,12 899.5,228 888,239.5 12,239.5 0.5,228 0.5,12" fill="url(#stark-hero-surface)" stroke="#1E3A5F" stroke-width="1"/>

  <!-- Clipped Interior Scene -->
  <g clip-path="url(#hero-chamfer-clip)">
    <!-- Subtle 4% Blueprint Micro-Grid -->
    <rect x="1" y="1" width="898" height="238" fill="url(#blueprint-grid)"/>

    <!-- Subtle Floating Background Star / Data Particles -->
    <g>
{particle_svg}
    </g>

    <!-- Soft Holographic Depth Halo Behind 3D Sphere -->
    <circle cx="{fmt1(CX)}" cy="{fmt1(CY)}" r="126" fill="url(#jarvis-sphere-halo)"/>

    <!-- Back Halves of Tilted Orbital Track Rings -->
    <path d="{ring2_back}" fill="none" stroke="#F59E0B" stroke-width="0.7" stroke-opacity="0.14"/>
    <path d="{ring1_back}" fill="none" stroke="#38BDF8" stroke-width="0.8" stroke-opacity="0.16" stroke-dasharray="4 4"/>

    <!-- J.A.R.V.I.S. Pulsing Amber + Cyan Inner Neural Core -->
    <g transform="translate({fmt1(CX)} {fmt1(CY)})">
      <g class="jarvis-core-pulse">
        <circle cx="0" cy="0" r="32" fill="url(#jarvis-amber-core)"/>
        <circle cx="0" cy="0" r="14.5" fill="none" stroke="#F59E0B" stroke-width="1" stroke-opacity="0.58"/>
      </g>
      <g class="jarvis-core-ring">
        <circle cx="0" cy="0" r="21" fill="none" stroke="#F59E0B" stroke-width="0.85" stroke-opacity="0.4" stroke-dasharray="6 4 2 4"/>
      </g>
      <circle cx="0" cy="0" r="6.2" fill="#0C4A6E" fill-opacity="0.7" stroke="#38BDF8" stroke-width="1"/>
      <circle cx="0" cy="0" r="2.8" fill="#BAE6FD"/>
    </g>

    <!-- Animated 3D Geodesic Wireframe Sphere (120 Edges, True Perspective & Depth Shading) -->
    <g fill="none" stroke-width="0.95" stroke-linecap="round">
{chr(10).join(edge_elements)}
    </g>

    <!-- Animated 3D Glowing Surface Vertex Nodes (42 Nodes: Cyan + Amber Hubs) -->
    <g>
{chr(10).join(node_elements)}
    </g>

    <!-- Front Halves of Tilted Orbital Track Rings -->
    <path d="{ring1_front}" fill="none" stroke="#38BDF8" stroke-width="0.8" stroke-opacity="0.32" stroke-dasharray="4 4"/>
    <path d="{ring2_front}" fill="none" stroke="#F59E0B" stroke-width="0.7" stroke-opacity="0.28"/>

    <!-- Counter-Rotating Animated 3D Orbital Ring Dashes -->
    <g fill="none" stroke="#38BDF8" stroke-width="1.15" stroke-linecap="round">
{ring1_dashes}
    </g>
    <g fill="none" stroke="#F59E0B" stroke-width="0.9" stroke-linecap="round">
{ring2_dashes}
    </g>

    <!-- Smooth Left-to-Right Dark Scrim Guaranteeing High Text Contrast -->
    <rect x="0" y="0" width="640" height="{HEIGHT}" fill="url(#left-text-scrim)"/>

    <!-- ==================== LEFT COLUMN: Clean Greeting Typography ==================== -->
    <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace">
      <!-- Top Row: Pulsing Cyan Dot + Tag + Amber ONLINE Pill -->
      <g>
        <g transform="translate(30 40)">
          <circle class="status-pulse" cx="0" cy="0" r="3.4" fill="none" stroke="#38BDF8" stroke-width="1"/>
          <circle cx="0" cy="0" r="3" fill="#38BDF8"/>
        </g>
        <text x="44" y="43.5" font-size="11" font-weight="700" fill="#38BDF8" letter-spacing="1.2">J.A.R.V.I.S. // GREETINGS</text>

        <rect x="260" y="30" width="66" height="20" rx="3" fill="#162032" stroke="#F59E0B" stroke-width="1" stroke-opacity="0.5"/>
        <circle class="amber-pulse" cx="271.5" cy="40" r="2.1" fill="#F59E0B"/>
        <text x="298" y="43.2" text-anchor="middle" font-size="9.2" font-weight="700" fill="#F59E0B" letter-spacing="0.8">ONLINE</text>
      </g>

      <!-- Main Greeting Headline + Soft Cyan Handle -->
      <text x="24" y="92" font-size="21.5" font-weight="700" fill="#E2E8F0" letter-spacing="0.2">Hi, I'm Naufal Satria Pradana<tspan font-size="12.5" font-weight="500" fill="#38BDF8" letter-spacing="0.25" dx="10">// @FallSatria</tspan></text>

      <!-- Two-Line Clean Personal Introduction -->
      <text x="24" y="127" font-size="11.2" font-weight="400" fill="#94A3B8" letter-spacing="0.08">Informatics undergraduate based in Surabaya, Indonesia.</text>
      <text x="24" y="148" font-size="11.2" font-weight="400" fill="#94A3B8" letter-spacing="0.08">Aspiring AI/ML Engineer building intelligent systems &amp; clean backend software.</text>

      <!-- Thin Precision Divider -->
      <line x1="24" y1="173" x2="540" y2="173" stroke="url(#stark-divider)" stroke-width="1"/>
      <rect x="24" y="172" width="28" height="2" fill="#38BDF8"/>

      <!-- Closing Welcome Line -->
      <text x="24" y="201" font-size="10.8" font-weight="500" fill="#E2E8F0" fill-opacity="0.9" letter-spacing="0.08"><tspan fill="#38BDF8" font-weight="700">&gt;</tspan> Welcome to my workspace — feel free to explore my repositories below.</text>
    </g>
  </g>

  <!-- Crisp Outer Chamfer Frame Overlay + Top Cyan Accent + 1px Corner Brackets -->
  <polygon points="12,0.5 888,0.5 899.5,12 899.5,228 888,239.5 12,239.5 0.5,228 0.5,12" fill="none" stroke="#1E3A5F" stroke-width="1"/>
  <line x1="12" y1="1.25" x2="888" y2="1.25" stroke="url(#stark-top-accent)" stroke-width="1.5"/>
  <g fill="none" stroke="#38BDF8" stroke-width="1" stroke-opacity="0.65">
    <path d="M 1 24 L 1 12 L 12 1 L 28 1"/>
    <path d="M 872 1 L 888 1 L 899 12 L 899 24"/>
    <path d="M 1 216 L 1 228 L 12 239 L 28 239"/>
    <path d="M 872 239 L 888 239 L 899 228 L 899 216"/>
  </g>
</svg>
'''

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)

    size_bytes = os.path.getsize(OUTPUT_PATH)
    print(
        f"Generated {OUTPUT_PATH} ({size_bytes:,} bytes / {size_bytes / 1024:.1f} KB) "
        f"with {NUM_FRAMES} keyframes, {len(edges)} edges, {len(verts)} nodes."
    )


if __name__ == "__main__":
    generate_hero_svg()
