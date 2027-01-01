"""Build seamless Stark / J.A.R.V.I.S. animated hero banner GIF from raw MP4 footage.

Processes assets/raw/jarvis.mp4 into assets/stark/hero.gif (900x240) using:
- Fractional-frame resampling + seamless crossfade/boomerang looping
- Screen-blended ambient video compositing onto #111827 with radial/edge feathering
- Left-to-right dark readability scrim for crisp greeting typography
- 2x supersampled (1800x480 -> 900x240 LANCZOS) chamfered Stark frame & monospace copy
- 2-pass FFmpeg palettegen + paletteuse (dither=bayer:bayer_scale=3) export
"""

import math
import os
import subprocess
import tempfile

import imageio.v2 as imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


# ==================== CONFIGURATION CONSTANTS ====================
INPUT_VIDEO = "assets/raw/jarvis.mp4"
OUTPUT_GIF = "assets/stark/hero.gif"
LOOP_MODE = "crossfade"  # Supported modes: "crossfade" or "boomerang"
TARGET_FPS = 18
SPEED_MULTIPLIER = 1.35
JARVIS_SCALE = 1.45
JARVIS_OPACITY = 0.28
JARVIS_CENTER_X_RATIO = 0.72


# ==================== THEME & CANVAS SETTINGS ====================
FINAL_W = 900
FINAL_H = 240
SUPERSAMPLE = 2
SS_W = FINAL_W * SUPERSAMPLE  # 1800
SS_H = FINAL_H * SUPERSAMPLE  # 480

CANVAS_BG_HEX = "#0D1117"
CARD_BG_RGB = (17, 24, 39)  # #111827
SUBCARD_BG_RGBA = (22, 32, 50, 235)  # #162032
BORDER_COLOR = (30, 58, 95, 255)  # #1E3A5F
CYAN_ACCENT = (56, 189, 248, 255)  # #38BDF8
AMBER_ACCENT = (245, 158, 11, 255)  # #F59E0B
TEXT_HEADLINE = (248, 250, 252, 255)  # #F8FAFC
TEXT_BODY = (203, 213, 225, 255)  # #CBD5E1
TEXT_MUTED = (148, 163, 184, 255)  # #94A3B8

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve_path(rel_path):
    if os.path.isabs(rel_path):
        return rel_path
    return os.path.join(REPO_ROOT, rel_path)


def load_monospace_font(size, bold=False):
    """Load clean Windows monospace font (Consolas / Cascadia Mono), fallback DejaVuSansMono."""
    win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    if bold:
        candidates = [
            os.path.join(win_fonts, "consolab.ttf"),
            os.path.join(win_fonts, "CascadiaMonoBold.ttf"),
            os.path.join(win_fonts, "CascadiaMono.ttf"),
            os.path.join(win_fonts, "consola.ttf"),
            "DejaVuSansMono-Bold.ttf",
            "DejaVuSansMono.ttf",
            os.path.join(win_fonts, "courbd.ttf"),
        ]
    else:
        candidates = [
            os.path.join(win_fonts, "consola.ttf"),
            os.path.join(win_fonts, "CascadiaMono.ttf"),
            "DejaVuSansMono.ttf",
            os.path.join(win_fonts, "lucon.ttf"),
            os.path.join(win_fonts, "cour.ttf"),
        ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_tracked_text(draw, xy, text, font, fill, tracking=0.0):
    """Draw text with subtle positive letter-spacing and return final X coordinate."""
    x, y = float(xy[0]), float(xy[1])
    if tracking == 0.0:
        draw.text((x, y), text, font=font, fill=fill)
        return x + font.getlength(text)
    for idx, ch in enumerate(text):
        draw.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + (tracking if idx < len(text) - 1 else 0.0)
    return x


def measure_tracked_text(text, font, tracking=0.0):
    if not text:
        return 0.0
    if tracking == 0.0:
        return font.getlength(text)
    return sum(font.getlength(ch) for ch in text) + tracking * (len(text) - 1)


def read_and_resample_video(video_path):
    """Read MP4 frames via imageio and smoothly resample to TARGET_FPS * SPEED_MULTIPLIER."""
    reader = imageio.get_reader(video_path, format="ffmpeg")
    meta = reader.get_meta_data()
    src_fps = float(meta.get("fps", 24.0)) or 24.0
    src_frames = []
    for frame in reader:
        # Ensure 3-channel RGB uint8
        arr = np.asarray(frame)
        if arr.ndim == 2:
            arr = np.stack([arr, arr, arr], axis=-1)
        elif arr.shape[2] == 4:
            arr = arr[:, :, :3]
        src_frames.append(arr.astype(np.float32) / 255.0)
    reader.close()

    if len(src_frames) < 2:
        raise RuntimeError(f"Video {video_path} contains fewer than 2 frames.")

    src_duration = len(src_frames) / src_fps
    target_duration = src_duration * SPEED_MULTIPLIER
    num_resampled = max(8, int(round(target_duration * TARGET_FPS)))

    # Smooth linear fractional interpolation across source frames
    resampled = []
    max_idx = len(src_frames) - 1
    for i in range(num_resampled):
        pos = (i * max_idx) / max(1, num_resampled - 1)
        lo = int(math.floor(pos))
        hi = min(max_idx, lo + 1)
        frac = pos - lo
        if frac < 1e-6:
            resampled.append(src_frames[lo])
        else:
            resampled.append(src_frames[lo] * (1.0 - frac) + src_frames[hi] * frac)

    return resampled, src_fps, len(src_frames)


def apply_loop_mode(frames, mode):
    """Make frame sequence loop seamlessly via crossfade (28% overlap) or boomerang."""
    n = len(frames)
    if mode == "boomerang":
        # Forward + reverse interior (no duplicate turnaround frames)
        return frames + frames[-2:0:-1]

    if mode == "crossfade":
        # Trim ~28% trailing frames and smoothly dissolve them into the opening frames
        fade_len = max(3, int(round(n * 0.28)))
        main_len = n - fade_len
        if main_len <= fade_len:
            fade_len = max(2, n // 4)
            main_len = n - fade_len

        head = frames[:main_len]
        tail = frames[main_len:]
        looped = []
        for k in range(main_len):
            if k < fade_len:
                t = (k + 0.5) / fade_len
                # Smoothstep easing preserves luminance smoothly across transition
                w = t * t * (3.0 - 2.0 * t)
                blended = tail[k] * (1.0 - w) + head[k] * w
                looped.append(blended)
            else:
                looped.append(head[k])
        return looped

    raise ValueError(f"Unsupported LOOP_MODE: {mode!r}. Use 'crossfade' or 'boomerang'.")


def build_video_placement_and_feather(src_h, src_w):
    """Precompute scaled video dimensions, banner placement, and soft edge+radial feather mask."""
    scaled_h = int(round(FINAL_H * JARVIS_SCALE))
    scaled_w = int(round(scaled_h * (src_w / src_h)))

    center_x = int(round(FINAL_W * JARVIS_CENTER_X_RATIO))
    center_y = FINAL_H // 2

    x0 = center_x - scaled_w // 2
    y0 = center_y - scaled_h // 2

    # Build smooth feather mask in placed video coordinates so zero box edges ever show
    yy, xx = np.mgrid[0:FINAL_H, 0:FINAL_W].astype(np.float32)

    # Radial elliptical vignette centered on the J.A.R.V.I.S. projection
    rad_x = max(1.0, scaled_w * 0.48)
    rad_y = max(1.0, scaled_h * 0.48)
    dist = np.sqrt(((xx - center_x) / rad_x) ** 2 + ((yy - center_y) / rad_y) ** 2)
    # Full strength inside dist<=0.58, smoothstep fade to 0 by dist=1.0
    t_rad = np.clip((1.0 - dist) / 0.42, 0.0, 1.0)
    radial_mask = t_rad * t_rad * (3.0 - 2.0 * t_rad)

    # Edge feather ramp inside the placed video rectangle boundaries
    vx_left = (xx - x0) / max(1.0, scaled_w * 0.22)
    vx_right = ((x0 + scaled_w) - xx) / max(1.0, scaled_w * 0.22)
    vy_top = (yy - y0) / max(1.0, scaled_h * 0.16)
    vy_bot = ((y0 + scaled_h) - yy) / max(1.0, scaled_h * 0.16)

    edge_ramp = np.minimum(np.minimum(vx_left, vx_right), np.minimum(vy_top, vy_bot))
    edge_ramp = np.clip(edge_ramp, 0.0, 1.0)
    edge_mask = edge_ramp * edge_ramp * (3.0 - 2.0 * edge_ramp)

    feather = (radial_mask * edge_mask).astype(np.float32)
    return scaled_w, scaled_h, x0, y0, feather


def place_scaled_frame(frame_f32, scaled_w, scaled_h, x0, y0):
    """Resize float32 frame with LANCZOS and place into 900x240 float32 buffer."""
    u8 = np.clip(frame_f32 * 255.0, 0, 255).astype(np.uint8)
    pil_scaled = Image.fromarray(u8, mode="RGB").resize(
        (scaled_w, scaled_h), Image.Resampling.LANCZOS
    )
    scaled_arr = np.asarray(pil_scaled, dtype=np.float32) / 255.0

    canvas = np.zeros((FINAL_H, FINAL_W, 3), dtype=np.float32)

    dst_x1 = max(0, x0)
    dst_y1 = max(0, y0)
    dst_x2 = min(FINAL_W, x0 + scaled_w)
    dst_y2 = min(FINAL_H, y0 + scaled_h)

    src_x1 = dst_x1 - x0
    src_y1 = dst_y1 - y0
    src_x2 = src_x1 + (dst_x2 - dst_x1)
    src_y2 = src_y1 + (dst_y2 - dst_y1)

    if dst_x2 > dst_x1 and dst_y2 > dst_y1:
        canvas[dst_y1:dst_y2, dst_x1:dst_x2] = scaled_arr[src_y1:src_y2, src_x1:src_x2]

    return canvas


def build_left_to_right_scrim():
    """Build smooth left-to-right #111827 readability scrim (~88% left -> ~10% right)."""
    x = np.linspace(0.0, 1.0, FINAL_W, dtype=np.float32)
    # Keep strong 0.88 scrim behind left greeting text (0..0.44), smoothly easing to 0.10 by 0.80
    t = np.clip((x - 0.44) / 0.36, 0.0, 1.0)
    ease = t * t * (3.0 - 2.0 * t)
    alpha_1d = 0.88 * (1.0 - ease) + 0.10 * ease
    return alpha_1d[None, :, None]  # Shape (1, W, 1)


def build_static_foreground_overlay():
    """Render 2x supersampled (1800x480) Stark chamfered frame & crisp greeting typography,
    then LANCZOS-downsample to 900x240 RGBA.
    """
    overlay = Image.new("RGBA", (SS_W, SS_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    chamfer = 24  # 12px at final 900x240
    outer_poly = [
        (chamfer, 0),
        (SS_W - chamfer, 0),
        (SS_W, chamfer),
        (SS_W, SS_H - chamfer),
        (SS_W - chamfer, SS_H),
        (chamfer, SS_H),
        (0, SS_H - chamfer),
        (0, chamfer),
    ]

    # Mask outside chamfer corners cleanly to GitHub dark canvas #0D1117
    corner_bg = (13, 17, 23, 255)
    draw.polygon([(0, 0), (chamfer, 0), (0, chamfer)], fill=corner_bg)
    draw.polygon([(SS_W - chamfer, 0), (SS_W, 0), (SS_W, chamfer)], fill=corner_bg)
    draw.polygon([(0, SS_H - chamfer), (chamfer, SS_H), (0, SS_H)], fill=corner_bg)
    draw.polygon(
        [(SS_W - chamfer, SS_H), (SS_W, SS_H - chamfer), (SS_W, SS_H)], fill=corner_bg
    )

    # Very subtle 48x48 (24x24 at 1x) blueprint micro-grid inside card
    grid_line = (56, 189, 248, 10)
    grid_dot = (56, 189, 248, 18)
    for gx in range(48, SS_W, 48):
        draw.line([(gx, 2), (gx, SS_H - 2)], fill=grid_line, width=1)
    for gy in range(48, SS_H, 48):
        draw.line([(2, gy), (SS_W - 2, gy)], fill=grid_line, width=1)
    for gx in range(48, SS_W, 48):
        for gy in range(48, SS_H, 48):
            draw.ellipse([(gx - 1, gy - 1), (gx + 1, gy + 1)], fill=grid_dot)

    # Re-stamp outer chamfer masks cleanly over grid edges
    draw.polygon([(0, 0), (chamfer, 0), (0, chamfer)], fill=corner_bg)
    draw.polygon([(SS_W - chamfer, 0), (SS_W, 0), (SS_W, chamfer)], fill=corner_bg)
    draw.polygon([(0, SS_H - chamfer), (chamfer, SS_H), (0, SS_H)], fill=corner_bg)
    draw.polygon(
        [(SS_W - chamfer, SS_H), (SS_W, SS_H - chamfer), (SS_W, SS_H)], fill=corner_bg
    )

    # Crisp 1px (2px @ 2x) chamfered frame border (#1E3A5F)
    border_poly = [
        (chamfer, 1),
        (SS_W - chamfer, 1),
        (SS_W - 1, chamfer),
        (SS_W - 1, SS_H - chamfer),
        (SS_W - chamfer, SS_H - 1),
        (chamfer, SS_H - 1),
        (1, SS_H - chamfer),
        (1, chamfer),
    ]
    draw.polygon(border_poly, outline=BORDER_COLOR, width=2)

    # Top edge thin cyan gradient highlight (#38BDF8 -> transparent)
    top_x1, top_x2 = chamfer, SS_W - chamfer
    for px in range(top_x1, top_x2):
        frac = (px - top_x1) / max(1, top_x2 - top_x1)
        alpha = int(round(230 * max(0.0, (1.0 - frac * 1.05)) ** 1.35))
        if alpha > 0:
            draw.line([(px, 2), (px, 4)], fill=(56, 189, 248, alpha))

    # Crisp 1px (2px @ 2x) Stark corner brackets
    bracket_col = (56, 189, 248, 175)
    draw.line([(2, 48), (2, chamfer), (chamfer, 2), (56, 2)], fill=bracket_col, width=2)
    draw.line(
        [(SS_W - 56, 2), (SS_W - chamfer, 2), (SS_W - 2, chamfer), (SS_W - 2, 48)],
        fill=bracket_col,
        width=2,
    )
    draw.line(
        [(2, SS_H - 48), (2, SS_H - chamfer), (chamfer, SS_H - 2), (56, SS_H - 2)],
        fill=bracket_col,
        width=2,
    )
    draw.line(
        [
            (SS_W - 56, SS_H - 2),
            (SS_W - chamfer, SS_H - 2),
            (SS_W - 2, SS_H - chamfer),
            (SS_W - 2, SS_H - 48),
        ],
        fill=bracket_col,
        width=2,
    )

    # ==================== TYPOGRAPHY (2x SUPERSAMPLED) ====================
    f_eyebrow = load_monospace_font(22, bold=True)
    f_pill = load_monospace_font(18, bold=True)
    f_headline = load_monospace_font(44, bold=True)
    f_handle = load_monospace_font(26, bold=False)
    f_body = load_monospace_font(23, bold=False)
    f_closing_gt = load_monospace_font(22, bold=True)
    f_closing = load_monospace_font(22, bold=False)

    # Row 1: Eyebrow J.A.R.V.I.S. // GREETINGS + thin amber ONLINE pill
    # (Animated cyan dot is composited per frame at 2x center (64, 82) -> 1x (32, 41))
    eyebrow_x = 90
    eyebrow_y = 70
    end_eyebrow = draw_tracked_text(
        draw,
        (eyebrow_x, eyebrow_y),
        "J.A.R.V.I.S. // GREETINGS",
        f_eyebrow,
        CYAN_ACCENT,
        tracking=2.4,
    )

    pill_x = int(round(end_eyebrow + 28))
    pill_y = 61
    pill_w = 132
    pill_h = 40
    draw.rounded_rectangle(
        [(pill_x, pill_y), (pill_x + pill_w, pill_y + pill_h)],
        radius=6,
        fill=SUBCARD_BG_RGBA,
        outline=(245, 158, 11, 145),
        width=2,
    )
    # Amber micro status text inside pill (dot animated subtly per frame)
    pill_text = "ONLINE"
    pill_tw = measure_tracked_text(pill_text, f_pill, tracking=1.6)
    pill_tx = pill_x + 42 + (pill_w - 50 - pill_tw) / 2.0
    draw_tracked_text(
        draw, (pill_tx, pill_y + 11), pill_text, f_pill, AMBER_ACCENT, tracking=1.6
    )

    # Row 2: Main Greeting Headline + soft cyan // @FallSatria
    headline_x = 52
    headline_y = 148
    end_head = draw_tracked_text(
        draw,
        (headline_x, headline_y),
        "Hi, I'm Naufal Satria Pradana",
        f_headline,
        TEXT_HEADLINE,
        tracking=0.5,
    )
    draw_tracked_text(
        draw,
        (end_head + 22, headline_y + 14),
        "// @FallSatria",
        f_handle,
        CYAN_ACCENT,
        tracking=0.6,
    )

    # Row 3 & 4: Two-Line Clean Personal Introduction (#CBD5E1)
    draw_tracked_text(
        draw,
        (52, 232),
        "Informatics undergraduate based in Surabaya, Indonesia.",
        f_body,
        TEXT_BODY,
        tracking=0.2,
    )
    draw_tracked_text(
        draw,
        (52, 274),
        "Aspiring AI/ML Engineer building intelligent systems & clean backend software.",
        f_body,
        TEXT_BODY,
        tracking=0.2,
    )

    # Subtle Precision Divider Line (2px @ 2x -> crisp 1px @ 1x, fading left -> right)
    div_y = 338
    div_x1, div_x2 = 52, 1080
    for px in range(div_x1, div_x2):
        frac = (px - div_x1) / max(1, div_x2 - div_x1)
        if frac < 0.28:
            col = (56, 189, 248, int(round(190 * (1.0 - frac * 1.3))))
        else:
            col = (30, 58, 95, int(round(235 * max(0.0, 1.0 - (frac - 0.28) / 0.72))))
        draw.line([(px, div_y), (px, div_y + 2)], fill=col)
    draw.rectangle([(52, div_y - 1), (108, div_y + 3)], fill=CYAN_ACCENT)

    # Row 5: Closing Welcome Line (#94A3B8 with cyan '>')
    close_y = 376
    end_gt = draw_tracked_text(draw, (52, close_y), ">", f_closing_gt, CYAN_ACCENT)
    draw_tracked_text(
        draw,
        (end_gt + 12, close_y),
        "Welcome to my workspace — feel free to explore my repositories below.",
        f_closing,
        TEXT_MUTED,
        tracking=0.2,
    )

    # Downsample 1800x480 -> 900x240 with LANCZOS for crisp anti-aliased lettering
    downsampled = overlay.resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
    return downsampled, (pill_x + 23) // SUPERSAMPLE, (pill_y + pill_h // 2) // SUPERSAMPLE


def render_pulsing_dots_patch(phase_rad, amber_dot_xy):
    """Render supersampled 2x subtle pulsing cyan eyebrow dot & amber pill dot onto a 900x240 RGBA layer."""
    layer = Image.new("RGBA", (SS_W, SS_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")

    # Cyan eyebrow dot at 2x (64, 81) -> 1x (32, 40.5)
    cx, cy = 64, 81
    ring_t = (phase_rad / (2.0 * math.pi)) % 1.0
    ring_r = 6.5 + 10.5 * ring_t
    ring_alpha = int(round(195 * ((1.0 - ring_t) ** 1.5)))
    if ring_alpha > 4:
        draw.ellipse(
            [(cx - ring_r, cy - ring_r), (cx + ring_r, cy + ring_r)],
            outline=(56, 189, 248, ring_alpha),
            width=2,
        )
    # Crisp inner cyan dot with subtle brightness breathing
    core_alpha = int(round(215 + 40 * (0.5 + 0.5 * math.cos(phase_rad))))
    draw.ellipse([(cx - 6, cy - 6), (cx + 6, cy + 6)], fill=(56, 189, 248, core_alpha))

    # Subtle breathing amber dot inside ONLINE pill
    ax, ay = amber_dot_xy[0] * SUPERSAMPLE, amber_dot_xy[1] * SUPERSAMPLE
    amber_alpha = int(round(145 + 110 * (0.5 + 0.5 * math.cos(phase_rad))))
    draw.ellipse([(ax - 4, ay - 4), (ax + 4, ay + 4)], fill=(245, 158, 11, amber_alpha))

    return layer.resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)


def export_gif_ffmpeg(frame_imgs, output_path, fps):
    """Export ultra-smooth 2-pass GIF using imageio-ffmpeg (palettegen + bayer_scale=3)."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="stark_hero_gif_") as tmpdir:
        for idx, img in enumerate(frame_imgs):
            img.save(os.path.join(tmpdir, f"frame_{idx:04d}.png"), format="PNG")

        frame_pattern = os.path.join(tmpdir, "frame_%04d.png")
        palette_path = os.path.join(tmpdir, "palette.png")

        # Pass 1: Generate optimized global palette focused on motion/gradient fidelity
        cmd_pass1 = [
            ffmpeg_exe,
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(fps),
            "-i",
            frame_pattern,
            "-vf",
            "palettegen=max_colors=256:stats_mode=diff",
            palette_path,
        ]
        subprocess.run(cmd_pass1, check=True)

        # Pass 2: Apply palette with clean Bayer dithering (bayer_scale=3) & rectangular diff optimization
        cmd_pass2 = [
            ffmpeg_exe,
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(fps),
            "-i",
            frame_pattern,
            "-i",
            palette_path,
            "-lavfi",
            "paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
            "-loop",
            "0",
            output_path,
        ]
        subprocess.run(cmd_pass2, check=True)


def main():
    input_path = resolve_path(INPUT_VIDEO)
    output_path = resolve_path(OUTPUT_GIF)

    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input video not found: {input_path}")

    resampled, src_fps, src_count = read_and_resample_video(input_path)
    loop_frames = apply_loop_mode(resampled, LOOP_MODE)
    total_frames = len(loop_frames)
    loop_duration = total_frames / float(TARGET_FPS)

    src_h, src_w = loop_frames[0].shape[:2]
    scaled_w, scaled_h, x0, y0, feather = build_video_placement_and_feather(src_h, src_w)
    scrim_alpha = build_left_to_right_scrim()
    base_rgb = np.array(CARD_BG_RGB, dtype=np.float32).reshape(1, 1, 3) / 255.0

    static_overlay, amber_x, amber_y = build_static_foreground_overlay()
    static_rgb = np.asarray(static_overlay, dtype=np.float32)[:, :, :3] / 255.0
    static_a = np.asarray(static_overlay, dtype=np.float32)[:, :, 3:4] / 255.0

    # Integer pulse cycles across the loop so dot animation wraps cleanly with zero discontinuity
    pulse_cycles = max(1, int(round(loop_duration / 2.2)))

    composed_frames = []
    for i, raw_frame in enumerate(loop_frames):
        vid = place_scaled_frame(raw_frame, scaled_w, scaled_h, x0, y0)
        # Clean faint MP4 black-level floor so dark video pixels melt invisibly into #111827
        vid_clean = np.clip((vid - 0.035) / 0.965, 0.0, 1.0)
        # Apply radial + edge feather and ambient JARVIS_OPACITY
        src_layer = vid_clean * (JARVIS_OPACITY * feather[:, :, None])
        # Screen blend onto #111827
        screened = 1.0 - (1.0 - base_rgb) * (1.0 - src_layer)
        # Apply smooth left-to-right #111827 readability scrim
        bg = screened * (1.0 - scrim_alpha) + base_rgb * scrim_alpha

        # Composite supersampled static card frame & greeting typography
        comp = bg * (1.0 - static_a) + static_rgb * static_a

        # Composite subtle animated cyan & amber status indicators
        phase_rad = 2.0 * math.pi * pulse_cycles * (i / float(total_frames))
        dot_layer = render_pulsing_dots_patch(phase_rad, (amber_x, amber_y))
        dot_arr = np.asarray(dot_layer, dtype=np.float32) / 255.0
        dot_a = dot_arr[:, :, 3:4]
        comp = comp * (1.0 - dot_a) + dot_arr[:, :, :3] * dot_a

        frame_u8 = np.clip(np.round(comp * 255.0), 0, 255).astype(np.uint8)
        composed_frames.append(Image.fromarray(frame_u8, mode="RGB"))

    export_gif_ffmpeg(composed_frames, output_path, TARGET_FPS)

    size_bytes = os.path.getsize(output_path)
    print(f"Source video  : {src_w}x{src_h}, {src_count} frames @ {src_fps:.2f} fps")
    print(f"Loop mode     : {LOOP_MODE} (speed={SPEED_MULTIPLIER}x, target_fps={TARGET_FPS})")
    print(f"Final frames  : {total_frames} frames")
    print(f"Loop duration : {loop_duration:.2f} seconds")
    print(f"Output GIF    : {output_path} ({size_bytes:,} bytes / {size_bytes / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()
