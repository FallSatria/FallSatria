"""Generate Live Animated J.A.R.V.I.S. Concentric HUD Banner for assets/stark/hero.svg.

Uses Python standard library only (math, os). Produces a lightweight (< 60 KB),
60 FPS CSS-animated pure SVG compatible with GitHub README <img> tags (zero <script>,
zero <foreignObject>, zero external fonts). Every rotating layer uses the cross-browser
anti-bug pattern: <g transform="translate(cx, cy)"><g class="spin-...">...</g></g>.
"""

import math
import os


# ==================== CONFIGURATION ====================
WIDTH = 900
HEIGHT = 240
CX = 685.0
CY = 120.0

OUTPUT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
    "stark",
    "hero.svg",
)


# ==================== POLAR GEOMETRY HELPERS ====================
def polar(r, deg):
    """Convert polar (radius, degrees clockwise from +X) to local Cartesian (x, y)."""
    rad = math.radians(deg)
    return r * math.cos(rad), r * math.sin(rad)


def f1(val):
    s = f"{val:.1f}"
    if s == "-0.0":
        return "0"
    if s.endswith(".0"):
        return s[:-2]
    return s


def arc_d(r, a1, a2):
    """SVG open arc path from angle a1 to a2 (clockwise) centered at (0, 0)."""
    span = (a2 - a1) % 360.0
    large = 1 if span > 180.0 else 0
    x1, y1 = polar(r, a1)
    x2, y2 = polar(r, a2)
    return f"M{f1(x1)},{f1(y1)} A{f1(r)},{f1(r)} 0 {large},1 {f1(x2)},{f1(y2)}"


def annular_arc_d(r_in, r_out, a1, a2):
    """Closed mechanical bracket ring segment between r_in and r_out from a1 to a2."""
    span = (a2 - a1) % 360.0
    large = 1 if span > 180.0 else 0
    ox1, oy1 = polar(r_out, a1)
    ox2, oy2 = polar(r_out, a2)
    ix2, iy2 = polar(r_in, a2)
    ix1, iy1 = polar(r_in, a1)
    return (
        f"M{f1(ox1)},{f1(oy1)} "
        f"A{f1(r_out)},{f1(r_out)} 0 {large},1 {f1(ox2)},{f1(oy2)} "
        f"L{f1(ix2)},{f1(iy2)} "
        f"A{f1(r_in)},{f1(r_in)} 0 {large},0 {f1(ix1)},{f1(iy1)} Z"
    )


def stepped_amber_scanner_d(r_main, r_indent, a_start, a_in1, a_in2, a_end):
    """Thin amber scanner arc with an inward mechanical stepped notch along the left-inner rim."""
    p0 = polar(r_main, a_start)
    p1 = polar(r_main, a_in1)
    p2 = polar(r_indent, a_in1 + 3.0)
    p3 = polar(r_indent, a_in2 - 3.0)
    p4 = polar(r_main, a_in2)
    p5 = polar(r_main, a_end)
    return (
        f"M{f1(p0[0])},{f1(p0[1])} "
        f"A{f1(r_main)},{f1(r_main)} 0 0,1 {f1(p1[0])},{f1(p1[1])} "
        f"L{f1(p2[0])},{f1(p2[1])} "
        f"A{f1(r_indent)},{f1(r_indent)} 0 0,1 {f1(p3[0])},{f1(p3[1])} "
        f"L{f1(p4[0])},{f1(p4[1])} "
        f"A{f1(r_main)},{f1(r_main)} 0 0,1 {f1(p5[0])},{f1(p5[1])}"
    )


# ==================== HUD LAYER BUILDERS ====================
def build_layer1_outer_brackets():
    """Layer 1: Outer Mechanical Brackets & Micro Notches (spin-cw-slow, 42s)."""
    parts = []
    # Connecting fine outer track rail
    parts.append(
        '        <circle cx="0" cy="0" r="95.5" fill="none" stroke="#38BDF8" stroke-width="0.9" stroke-opacity="0.38" stroke-dasharray="28 14 10 14"/>'
    )

    # Asymmetric mechanical outer bracket segments (beveled solid strips)
    brackets = [
        (96.0, 100.0, -50, 46, "#38BDF8", "0.78"),
        (96.5, 100.0, 102, 168, "#67E8F9", "0.72"),
        (96.5, 99.5, 206, 276, "#38BDF8", "0.66"),
    ]
    for ri, ro, a1, a2, col, op in brackets:
        parts.append(
            f'        <path d="{annular_arc_d(ri, ro, a1, a2)}" fill="{col}" fill-opacity="{op}"/>'
        )

    # Crisp outer highlight rim along primary brackets
    for a1, a2 in [(-50, 46), (102, 168), (206, 276)]:
        parts.append(
            f'        <path d="{arc_d(100.6, a1, a2)}" fill="none" stroke="#67E8F9" stroke-width="1" stroke-opacity="0.88"/>'
        )

    # Row of micro mechanical notches (gerigi mikro) along the outer right rim (-44 deg to +44 deg)
    notches = []
    for deg in range(-44, 45, 4):
        x1, y1 = polar(100.0, deg)
        x2, y2 = polar(104.2 if deg % 12 == 0 else 103.2, deg)
        notches.append(
            f'          <line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>'
        )
    # Secondary short caliper notch cluster on opposing lower-left bracket
    for deg in range(126, 163, 4):
        x1, y1 = polar(100.0, deg)
        x2, y2 = polar(103.2, deg)
        notches.append(
            f'          <line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>'
        )
    parts.append('        <g stroke="#67E8F9" stroke-width="1.35" stroke-opacity="0.85">')
    parts.extend(notches)
    parts.append("        </g>")

    # 3 subtle inward caliper ticks
    for deg in (0, 135, 242):
        x1, y1 = polar(96.0, deg)
        x2, y2 = polar(92.2, deg)
        parts.append(
            f'        <line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}" stroke="#67E8F9" stroke-width="1.4" stroke-opacity="0.85"/>'
        )

    return "\n".join(parts)


def build_layer2_radial_dial():
    """Layer 2: 72-Tick Precision Radial Degree Dial (spin-ccw-med, 28s)."""
    major_lines = []
    minor_lines = []
    for i in range(72):
        deg = i * 5
        if deg % 15 == 0:
            x1, y1 = polar(81.5, deg)
            x2, y2 = polar(91.0, deg)
            major_lines.append(
                f'          <line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>'
            )
        else:
            x1, y1 = polar(84.5, deg)
            x2, y2 = polar(89.8, deg)
            minor_lines.append(
                f'          <line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>'
            )

    parts = [
        '        <circle cx="0" cy="0" r="80.8" fill="none" stroke="#38BDF8" stroke-width="0.65" stroke-opacity="0.34"/>',
        '        <g stroke="#67E8F9" stroke-width="1.3" stroke-opacity="0.75">',
        *major_lines,
        "        </g>",
        '        <g stroke="#38BDF8" stroke-width="0.85" stroke-opacity="0.48">',
        *minor_lines,
        "        </g>",
    ]
    return "\n".join(parts)


def build_layer3_luminous_core_ring():
    """Layer 3: Luminous Cyan Core Ring with subtle feGaussianBlur (pulse-glow, 4.5s)."""
    # Dark mechanical joint dividers cutting cleanly across the cyan energy band
    joint_cuts = []
    for deg in (25, 85, 145, 205, 265, 325):
        x1, y1 = polar(68.0, deg)
        x2, y2 = polar(78.0, deg)
        joint_cuts.append(
            f'          <line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>'
        )

    parts = [
        '        <!-- Controlled Luminous Glow Layer (stdDeviation="2.5") -->',
        '        <g filter="url(#cyan-core-glow)">',
        '          <circle cx="0" cy="0" r="73" fill="none" stroke="#0EA5E9" stroke-width="7.2" stroke-opacity="0.56"/>',
        f'          <path d="{arc_d(73.0, -62, 48)}" fill="none" stroke="#38BDF8" stroke-width="5.6" stroke-opacity="0.90"/>',
        f'          <path d="{arc_d(73.0, 118, 212)}" fill="none" stroke="#38BDF8" stroke-width="5.2" stroke-opacity="0.84"/>',
        "        </g>",
        "        <!-- Crisp Unblurred Energy Band Definition & Specular Rims -->",
        '        <circle cx="0" cy="0" r="73" fill="none" stroke="#0EA5E9" stroke-width="6.2" stroke-opacity="0.45"/>',
        f'        <path d="{arc_d(73.0, -54, 34)}" fill="none" stroke="#67E8F9" stroke-width="2.6" stroke-opacity="0.82"/>',
        f'        <path d="{arc_d(73.0, 132, 196)}" fill="none" stroke="#BAE6FD" stroke-width="2.2" stroke-opacity="0.72"/>',
        f'        <path d="{arc_d(73.0, 250, 292)}" fill="none" stroke="#38BDF8" stroke-width="2.0" stroke-opacity="0.65"/>',
        '        <circle cx="0" cy="0" r="77.2" fill="none" stroke="#67E8F9" stroke-width="0.9" stroke-opacity="0.72"/>',
        '        <circle cx="0" cy="0" r="68.8" fill="none" stroke="#38BDF8" stroke-width="0.9" stroke-opacity="0.65"/>',
        '        <g stroke="#111827" stroke-width="1.6" stroke-opacity="0.88">',
        *joint_cuts,
        "        </g>",
    ]
    return "\n".join(parts)


def build_layer4_amber_scanner():
    """Layer 4: Amber Scanner Arc with Left-Inner Indent & 5 Curved Dots (spin-cw-med, 18s)."""
    # Left-inner stepped scanner arc (centered around 180 deg)
    main_scanner = stepped_amber_scanner_d(
        r_main=63.5,
        r_indent=58.5,
        a_start=128,
        a_in1=166,
        a_in2=196,
        a_end=230,
    )
    inner_trace = stepped_amber_scanner_d(
        r_main=62.2,
        r_indent=57.2,
        a_start=140,
        a_in1=166,
        a_in2=196,
        a_end=220,
    )
    # Subtle opposing amber accent arc
    counter_arc = arc_d(63.8, -32, 26)

    # 5 curved yellow-amber indicator dots along the upper-inner arc (244..296 deg)
    dot_angles = [244, 257, 270, 283, 296]
    dots = []
    for deg in dot_angles:
        dx, dy = polar(60.2, deg)
        dots.append(
            f'          <circle cx="{f1(dx)}" cy="{f1(dy)}" r="2.2" fill="#FACC15" stroke="#F59E0B" stroke-width="0.7"/>'
        )
    dot_rail = arc_d(60.2, 240, 300)

    parts = [
        f'        <path d="{main_scanner}" fill="none" stroke="#F59E0B" stroke-width="2.0" stroke-opacity="0.92" stroke-linecap="square"/>',
        f'        <path d="{inner_trace}" fill="none" stroke="#FACC15" stroke-width="0.85" stroke-opacity="0.72"/>',
        f'        <path d="{counter_arc}" fill="none" stroke="#F59E0B" stroke-width="1.1" stroke-opacity="0.62" stroke-dasharray="14 5"/>',
        f'        <path d="{dot_rail}" fill="none" stroke="#F59E0B" stroke-width="0.7" stroke-opacity="0.34"/>',
        "        <g>",
        *dots,
        "        </g>",
    ]
    return "\n".join(parts)


def build_layer5_inner_reticle():
    """Layer 5: Inner Wireframe Reticle & Micro Dial (spin-ccw-slow, 22s)."""
    micro_ticks = []
    for i in range(24):
        deg = i * 15
        r_in = 49.0 if deg % 45 == 0 else 50.0
        r_out = 53.5 if deg % 45 == 0 else 52.8
        x1, y1 = polar(r_in, deg)
        x2, y2 = polar(r_out, deg)
        micro_ticks.append(
            f'          <line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>'
        )

    parts = [
        '        <circle cx="0" cy="0" r="54.8" fill="none" stroke="#38BDF8" stroke-width="0.8" stroke-opacity="0.46" stroke-dasharray="9 5 2 5"/>',
        '        <g stroke="#67E8F9" stroke-width="0.85" stroke-opacity="0.52">',
        *micro_ticks,
        "        </g>",
        '        <circle cx="0" cy="0" r="47.5" fill="none" stroke="#0284C7" stroke-width="0.95" stroke-opacity="0.72" stroke-dasharray="18 7 4 7"/>',
    ]
    return "\n".join(parts)


def build_blueprint_schematics():
    """Subtle Stark technical schematic/blueprint background lines (5-7% opacity)."""
    parts = [
        '    <g fill="none" stroke="#38BDF8" stroke-width="0.75" stroke-opacity="0.065">',
        f'      <line x1="510" y1="{f1(CY)}" x2="890" y2="{f1(CY)}" stroke-dasharray="6 4"/>',
        f'      <line x1="{f1(CX)}" y1="8" x2="{f1(CX)}" y2="232" stroke-dasharray="6 4"/>',
        f'      <line x1="{f1(CX - 145)}" y1="{f1(CY - 145)}" x2="{f1(CX + 145)}" y2="{f1(CY + 145)}" stroke-opacity="0.05"/>',
        f'      <line x1="{f1(CX - 145)}" y1="{f1(CY + 145)}" x2="{f1(CX + 145)}" y2="{f1(CY - 145)}" stroke-opacity="0.05"/>',
        f'      <circle cx="{f1(CX)}" cy="{f1(CY)}" r="122" stroke-dasharray="18 8 4 8"/>',
        f'      <circle cx="{f1(CX)}" cy="{f1(CY)}" r="144" stroke-opacity="0.05"/>',
        '      <!-- Right-side CAD dimension traces -->',
        '      <path d="M 804 42 L 842 42 L 856 56 L 882 56"/>',
        '      <path d="M 808 198 L 844 198 L 858 184 L 882 184"/>',
        '      <path d="M 556 32 L 584 32 L 598 46"/>',
        '      <path d="M 556 208 L 584 208 L 598 194"/>',
        '      <!-- Technical micro crosshairs -->',
        '      <path d="M 544 64 L 552 64 M 548 60 L 548 68"/>',
        '      <path d="M 848 92 L 856 92 M 852 88 L 852 96"/>',
        '      <path d="M 838 152 L 846 152 M 842 148 L 842 156"/>',
        '      <rect x="858" y="64" width="18" height="6" stroke-opacity="0.06"/>',
        '      <rect x="858" y="170" width="18" height="6" stroke-opacity="0.06"/>',
        "    </g>",
    ]
    return "\n".join(parts)


# ==================== MAIN SVG ASSEMBLY ====================
def generate_hero_svg():
    schematics = build_blueprint_schematics()
    layer1 = build_layer1_outer_brackets()
    layer2 = build_layer2_radial_dial()
    layer3 = build_layer3_luminous_core_ring()
    layer4 = build_layer4_amber_scanner()
    layer5 = build_layer5_inner_reticle()

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="stark-hero-title stark-hero-desc">
  <title id="stark-hero-title">J.A.R.V.I.S. Concentric HUD: Naufal Satria Pradana (@FallSatria)</title>
  <desc id="stark-hero-desc">Live animated Stark and J.A.R.V.I.S. concentric mechanical HUD banner introducing Naufal Satria Pradana, Informatics undergraduate based in Surabaya, Indonesia and aspiring AI/ML Engineer.</desc>

  <style>
    @keyframes spin-cw {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes spin-ccw {{
      from {{ transform: rotate(360deg); }}
      to {{ transform: rotate(0deg); }}
    }}
    @keyframes pulse-glow {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.72; }}
    }}
    @keyframes status-ring {{
      0% {{ transform: scale(1); opacity: 0.72; }}
      72% {{ transform: scale(2.4); opacity: 0; }}
      100% {{ transform: scale(2.4); opacity: 0; }}
    }}
    @keyframes amber-breathe {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    .spin-cw-slow {{
      animation: spin-cw 42s linear infinite;
    }}
    .spin-ccw-med {{
      animation: spin-ccw 28s linear infinite;
    }}
    .pulse-glow {{
      animation: pulse-glow 4.5s ease-in-out infinite;
    }}
    .spin-cw-med {{
      animation: spin-cw 18s linear infinite;
    }}
    .spin-ccw-slow {{
      animation: spin-ccw 22s linear infinite;
    }}
    .status-pulse {{
      animation: status-ring 2.8s cubic-bezier(0.2, 0.6, 0.3, 1) infinite;
    }}
    .amber-pulse {{
      animation: amber-breathe 2.8s ease-in-out infinite;
    }}
    @media (prefers-reduced-motion: reduce) {{
      .spin-cw-slow,
      .spin-ccw-med,
      .pulse-glow,
      .spin-cw-med,
      .spin-ccw-slow,
      .status-pulse,
      .amber-pulse {{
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
    <!-- Smooth Left-to-Right Dark Scrim for High Typography Contrast -->
    <linearGradient id="left-text-scrim" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#111827" stop-opacity="0.95"/>
      <stop offset="76%" stop-color="#111827" stop-opacity="0.90"/>
      <stop offset="92%" stop-color="#111827" stop-opacity="0.50"/>
      <stop offset="100%" stop-color="#111827" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="hud-core-backdrop" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#0C192C" stop-opacity="0.92"/>
      <stop offset="68%" stop-color="#0F172A" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#111827" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hud-ambient-halo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#0EA5E9" stop-opacity="0.12"/>
      <stop offset="56%" stop-color="#0284C7" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#111827" stop-opacity="0"/>
    </radialGradient>
    <pattern id="blueprint-grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#38BDF8" stroke-width="0.6" stroke-opacity="0.045"/>
      <circle cx="0" cy="0" r="0.8" fill="#38BDF8" fill-opacity="0.055"/>
    </pattern>

    <!-- Subtle Controlled Glow Filters (Luminous Cyan Core Ring & Core Text) -->
    <filter id="cyan-core-glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="core-text-glow" x="-25%" y="-40%" width="150%" height="180%">
      <feGaussianBlur stdDeviation="1.2" result="tblur"/>
      <feMerge>
        <feMergeNode in="tblur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>

    <clipPath id="hero-chamfer-clip">
      <polygon points="12,1 888,1 899,12 899,228 888,239 12,239 1,228 1,12"/>
    </clipPath>
  </defs>

  <!-- Main Chamfered Card Surface -->
  <polygon points="12,0.5 888,0.5 899.5,12 899.5,228 888,239.5 12,239.5 0.5,228 0.5,12" fill="url(#stark-hero-surface)" stroke="#1E3A5F" stroke-width="1"/>

  <g clip-path="url(#hero-chamfer-clip)">
    <!-- Subtle Blueprint Micro-Grid + Technical Schematics (5-7% opacity) -->
    <rect x="1" y="1" width="898" height="238" fill="url(#blueprint-grid)"/>
{schematics}

    <!-- ==================== RIGHT SIDE: Live 6-Layer J.A.R.V.I.S. Concentric HUD ==================== -->
    <!-- Soft Optical Backing Halo Behind Concentric Rings -->
    <circle cx="{f1(CX)}" cy="{f1(CY)}" r="116" fill="url(#hud-ambient-halo)"/>
    <circle cx="{f1(CX)}" cy="{f1(CY)}" r="46.5" fill="url(#hud-core-backdrop)"/>

    <!-- Layer 1: Outer Mechanical Brackets & Micro Notches (spin-cw-slow, 42s) -->
    <g transform="translate({f1(CX)}, {f1(CY)})">
      <g class="spin-cw-slow">
{layer1}
      </g>
    </g>

    <!-- Layer 2: 72-Tick Precision Radial Degree Dial (spin-ccw-med, 28s) -->
    <g transform="translate({f1(CX)}, {f1(CY)})">
      <g class="spin-ccw-med">
{layer2}
      </g>
    </g>

    <!-- Layer 3: Luminous Cyan Core Ring (pulse-glow, 4.5s) -->
    <g transform="translate({f1(CX)}, {f1(CY)})">
      <g class="pulse-glow">
{layer3}
      </g>
    </g>

    <!-- Layer 4: Amber Scanner Arc & 5 Curved Indicator Dots (spin-cw-med, 18s) -->
    <g transform="translate({f1(CX)}, {f1(CY)})">
      <g class="spin-cw-med">
{layer4}
      </g>
    </g>

    <!-- Layer 5: Inner Wireframe Reticle & Micro Dial (spin-ccw-slow, 22s) -->
    <g transform="translate({f1(CX)}, {f1(CY)})">
      <g class="spin-ccw-slow">
{layer5}
      </g>
    </g>

    <!-- Layer 6: Static Crisp Core Label (J.A.R.V.I.S.) -->
    <text x="{f1(CX)}" y="124" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="9.5" font-weight="700" fill="#E0F2FE" letter-spacing="1.15" filter="url(#core-text-glow)">J.A.R.V.I.S.</text>

    <!-- Smooth Dark Scrim Behind Left Greeting Column -->
    <rect x="0" y="0" width="582" height="{HEIGHT}" fill="url(#left-text-scrim)"/>

    <!-- ==================== LEFT SIDE: Clean High-Contrast Greetings ==================== -->
    <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace">
      <!-- Top Row: Pulsing Cyan Dot + Tag + Amber ONLINE Pill -->
      <g>
        <g transform="translate(30, 40)">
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
    print(f"Generated {OUTPUT_PATH} ({size_bytes:,} bytes / {size_bytes / 1024:.1f} KB)")


if __name__ == "__main__":
    generate_hero_svg()
