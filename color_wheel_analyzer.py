"""
ColorWheelAnalyzer - Scientific color space and chromaticity wheel analysis.
Visualizes how LSB steganography subtly alters pixel color distribution
(Hue and Saturation) in ways invisible to the human visual cortex,
yet definitively exposed on a 360° Polar Color Wheel and residual map.
"""

import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.colors import rgb_to_hsv, hsv_to_rgb
from PIL import Image


# Analysis (not encoding!) is capped at this many pixels. Hiding/extracting
# data always runs at full resolution — this only affects how big an array
# the *forensic charts* build, so very large photos (phone camera photos
# easily hit 20-50 MP) don't need several gigabytes of RAM just to draw a
# dashboard.
ANALYSIS_MAX_PIXELS = 12_000_000  # ~12 MP


def _scaled_for_analysis(img: Image.Image, max_pixels: int = ANALYSIS_MAX_PIXELS):
    """Returns (possibly downscaled) image and whether it was downscaled."""
    w, h = img.size
    if w * h <= max_pixels:
        return img, False
    scale = (max_pixels / float(w * h)) ** 0.5
    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))
    return img.resize((new_w, new_h), Image.Resampling.LANCZOS), True


def compute_metrics(cover_img: Image.Image, stego_img: Image.Image) -> dict:
    """
    Computes rigorous forensic and perceptual image metrics between cover and stego images.

    Memory-conscious by design: never builds a full-resolution float32 copy
    of the image. The cover/stego arrays stay uint8, the difference is taken
    in int16, and HSV conversion (needed only for hue/saturation shift) runs
    on just the subset of pixels that actually changed — usually a small
    fraction of the image — instead of every pixel.
    """
    cover_img, cover_scaled = _scaled_for_analysis(cover_img)
    stego_img, stego_scaled = _scaled_for_analysis(stego_img)
    downsampled = cover_scaled or stego_scaled

    c_arr = np.asarray(cover_img.convert("RGB"), dtype=np.uint8)
    s_arr = np.asarray(stego_img.convert("RGB"), dtype=np.uint8)

    h, w, _ = c_arr.shape
    total_pixels = h * w

    # Pixel absolute difference, kept in int16 (2 bytes/px) instead of
    # float32 (4 bytes/px) — half the memory for the same comparison.
    diff = np.abs(c_arr.astype(np.int16) - s_arr.astype(np.int16))
    channel_diff = diff > 0
    pixel_changed_mask = np.any(channel_diff, axis=2)
    changed_pixels_count = int(np.sum(pixel_changed_mask))
    changed_pixel_pct = (changed_pixels_count / total_pixels) * 100.0 if total_pixels > 0 else 0.0

    # Mean Squared Error (MSE) / PSNR — computed from the int16 diff, no
    # extra full-size float array needed.
    mse = float(np.mean(diff.astype(np.float64) ** 2))
    psnr = float("inf") if mse == 0 else 10.0 * np.log10((255.0 ** 2) / mse)

    # Convert ONLY the changed pixels to HSV (not the whole image) to get
    # hue/saturation shift. For a typical payload this subset is a small
    # fraction of total_pixels, so this stays cheap even on huge photos.
    if changed_pixels_count > 0:
        c_changed = c_arr[pixel_changed_mask].astype(np.float32) / 255.0
        s_changed = s_arr[pixel_changed_mask].astype(np.float32) / 255.0
        hsv_c = rgb_to_hsv(c_changed)
        hsv_s = rgb_to_hsv(s_changed)

        hc = hsv_c[:, 0] * 360.0
        hs = hsv_s[:, 0] * 360.0
        dh = np.abs(hs - hc)
        dh = np.minimum(dh, 360.0 - dh)
        mean_dh = float(np.mean(dh))
        max_dh = float(np.max(dh))

        sc = hsv_c[:, 1]
        ss = hsv_s[:, 1]
        ds = np.abs(ss - sc)
        mean_ds = float(np.mean(ds))
        max_ds = float(np.max(ds))
    else:
        mean_dh = 0.0
        max_dh = 0.0
        mean_ds = 0.0
        max_ds = 0.0

    # Perceptibility assessment based on human visual threshold
    # JND for human eye in natural complex images is roughly 1-2% in luminance/color (PSNR < 36 dB)
    if psnr >= 50.0 or psnr == float("inf"):
        human_verdict = "Completely Imperceptible (Stealth Grade)"
        verdict_color = "#2ecc71"
    elif psnr >= 40.0:
        human_verdict = "Practically Imperceptible"
        verdict_color = "#27ae60"
    else:
        human_verdict = "Slight Artifacts Possible"
        verdict_color = "#f39c12"

    return {
        "total_pixels": total_pixels,
        "width": w,
        "height": h,
        "changed_pixels": changed_pixels_count,
        "changed_pixel_pct": changed_pixel_pct,
        "mse": float(mse),
        "psnr": float(psnr),
        "mean_hue_shift_deg": mean_dh,
        "max_hue_shift_deg": max_dh,
        "mean_sat_shift": mean_ds,
        "max_sat_shift": max_ds,
        "human_verdict": human_verdict,
        "verdict_color": verdict_color,
        "r_changed_pct": float(np.mean(channel_diff[:, :, 0]) * 100.0),
        "g_changed_pct": float(np.mean(channel_diff[:, :, 1]) * 100.0),
        "b_changed_pct": float(np.mean(channel_diff[:, :, 2]) * 100.0),
        "downsampled_for_analysis": downsampled,
    }


def _draw_color_wheel_background(ax, resolution: int = 180, alpha: float = 0.3):
    """Draws a smooth 360° circular HSV color wheel background on a polar axis."""
    theta = np.linspace(0, 2 * np.pi, resolution)
    r = np.linspace(0, 1.0, 50)
    T, R = np.meshgrid(theta, r)
    
    # H = angle / 2pi, S = radius, V = 1.0
    H = T / (2 * np.pi)
    S = R
    V = np.ones_like(H) * 0.95
    hsv = np.stack([H, S, V], axis=-1)
    rgb = hsv_to_rgb(hsv)
    
    # Use pcolormesh on polar coordinates
    ax.pcolormesh(T, R, np.zeros_like(T), color=rgb.reshape(-1, 3), shading='auto', alpha=alpha, zorder=1)


def generate_color_wheel_figure(
    cover_img: Image.Image,
    stego_img: Image.Image,
    max_sample_pixels: int = 40000,
    dark_mode: bool = True
) -> Figure:
    """
    Generates a high-quality 3-subplot comparison figure:
      1. Cover Image Color Wheel (Before)
      2. Stego Image Color Wheel (After)
      3. Steganography Perturbation Wheel (Altered pixels & Color Shifts)
    """
    bg_color = "#181a1f" if dark_mode else "#f8f9fa"
    text_color = "#e1e4e8" if dark_mode else "#1f2328"
    grid_color = "#353b45" if dark_mode else "#d0d7de"

    fig = Figure(figsize=(11.5, 4.2), facecolor=bg_color, dpi=100)
    
    # Convert images
    c_arr = np.array(cover_img.convert("RGB"), dtype=np.float32)
    s_arr = np.array(stego_img.convert("RGB"), dtype=np.float32)
    h, w, _ = c_arr.shape
    total_pixels = h * w
    
    diff = np.abs(c_arr - s_arr)
    changed_mask = np.any(diff > 0, axis=2)
    changed_indices = np.where(changed_mask)
    num_changed = len(changed_indices[0])

    # Downsample if image is large for smooth real-time rendering
    if total_pixels > max_sample_pixels:
        step = int(np.ceil(np.sqrt(total_pixels / max_sample_pixels)))
        c_sampled = c_arr[::step, ::step, :] / 255.0
        s_sampled = s_arr[::step, ::step, :] / 255.0
    else:
        c_sampled = c_arr / 255.0
        s_sampled = s_arr / 255.0

    c_flat = c_sampled.reshape(-1, 3)
    s_flat = s_sampled.reshape(-1, 3)

    hsv_c = rgb_to_hsv(c_flat)
    hsv_s = rgb_to_hsv(s_flat)

    # Angle theta = Hue * 2pi, radius r = Saturation
    theta_c = hsv_c[:, 0] * 2 * np.pi
    r_c = hsv_c[:, 1]
    
    theta_s = hsv_s[:, 0] * 2 * np.pi
    r_s = hsv_s[:, 1]

    # --- Subplot 1: Before (Cover Image Color Wheel) ---
    ax1 = fig.add_subplot(131, projection='polar', facecolor=bg_color)
    _draw_color_wheel_background(ax1, alpha=0.35)
    
    # Subsample scatter points for rendering clarity
    n_scatter = min(6000, len(theta_c))
    idx = np.random.choice(len(theta_c), n_scatter, replace=False) if len(theta_c) > n_scatter else np.arange(len(theta_c))
    ax1.scatter(theta_c[idx], r_c[idx], c=c_flat[idx], s=7, alpha=0.6, edgecolors='none', zorder=3)
    
    ax1.set_title("BEFORE: Cover Color Wheel\n(Pure Original Distribution)", 
                  color=text_color, fontsize=10, fontweight="bold", pad=12)

    # --- Subplot 2: After (Stego Image Color Wheel) ---
    ax2 = fig.add_subplot(132, projection='polar', facecolor=bg_color)
    _draw_color_wheel_background(ax2, alpha=0.35)
    
    idx_s = np.random.choice(len(theta_s), n_scatter, replace=False) if len(theta_s) > n_scatter else np.arange(len(theta_s))
    ax2.scatter(theta_s[idx_s], r_s[idx_s], c=s_flat[idx_s], s=7, alpha=0.6, edgecolors='none', zorder=3)
    
    ax2.set_title("AFTER: Stego Color Wheel\n(Visually Identical to Eyes)", 
                  color=text_color, fontsize=10, fontweight="bold", pad=12)

    # --- Subplot 3: Steganography Residual Wheel (Revealing the Changes!) ---
    ax3 = fig.add_subplot(133, projection='polar', facecolor=bg_color)
    _draw_color_wheel_background(ax3, alpha=0.25)

    if num_changed > 0:
        # Extract changed pixel colors
        changed_c_rgb = c_arr[changed_indices] / 255.0
        changed_s_rgb = s_arr[changed_indices] / 255.0
        
        changed_hsv_c = rgb_to_hsv(changed_c_rgb)
        changed_hsv_s = rgb_to_hsv(changed_s_rgb)

        sample_size = min(5000, num_changed)
        sel = np.random.choice(num_changed, sample_size, replace=False) if num_changed > sample_size else np.arange(num_changed)
        
        ch_theta_c = changed_hsv_c[sel, 0] * 2 * np.pi
        ch_r_c = changed_hsv_c[sel, 1]
        
        # Plot altered pixel locations on the wheel
        ax3.scatter(ch_theta_c, ch_r_c, c='#e74c3c', s=10, alpha=0.8, edgecolors='none', 
                    label=f'Modified Bins ({num_changed:,} px)', zorder=4)
        
        title_text = f"FORENSIC WHEEL: Altered Colors\n(Exposing Hidden Data in {num_changed:,} Pixels)"
    else:
        title_text = "FORENSIC WHEEL: Altered Colors\n(No modifications detected)"

    ax3.set_title(title_text, color="#ff6b6b", fontsize=10, fontweight="bold", pad=12)

    # Styling all polar axes
    ticks = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    tick_labels = ['0° Red', '45°', '90° Grn', '135°', '180° Cyan', '225°', '270° Blue', '315°']
    
    for ax in (ax1, ax2, ax3):
        ax.set_xticks(ticks)
        ax.set_xticklabels(tick_labels, color=text_color, fontsize=7.5)
        ax.set_ylim(0, 1.0)
        ax.set_yticks([0.25, 0.5, 0.75, 1.0])
        ax.set_yticklabels(['', '', '', 'Sat 1.0'], color=text_color, fontsize=6.5)
        ax.grid(color=grid_color, linestyle=':', linewidth=0.6, alpha=0.7)
        ax.spines['polar'].set_color(grid_color)

    fig.tight_layout(pad=2.0)
    return fig


def generate_difference_figure(
    cover_img: Image.Image,
    stego_img: Image.Image,
    dark_mode: bool = True
) -> Figure:
    """
    Generates a 3-panel forensic inspection figure:
      1. Human Vision Difference (Difference as seen by eye: purely black / 0)
      2. 50x Amplified Residual Difference Heatmap (shows exact spatial footprint of hidden data)
      3. LSB Bit-Plane 0 (Cover vs Stego bit-plane comparison showing high-entropy payload noise)
    """
    bg_color = "#181a1f" if dark_mode else "#f8f9fa"
    text_color = "#e1e4e8" if dark_mode else "#1f2328"

    fig = Figure(figsize=(11.5, 3.8), facecolor=bg_color, dpi=100)

    c_arr = np.array(cover_img.convert("RGB"), dtype=np.int16)
    s_arr = np.array(stego_img.convert("RGB"), dtype=np.int16)
    
    # Raw difference (what human eye sees: essentially 0 everywhere)
    raw_diff = np.abs(c_arr - s_arr)
    
    # 50x amplified difference (reveals exact pixel modifications)
    amplified_diff = np.clip(raw_diff * 50, 0, 255).astype(np.uint8)

    # LSB Bit Plane 0
    lsb_cover = (np.array(cover_img.convert("L"), dtype=np.uint8) & 1) * 255
    lsb_stego = (np.array(stego_img.convert("L"), dtype=np.uint8) & 1) * 255

    # Panel 1: Raw Difference (Visual Reality)
    ax1 = fig.add_subplot(131, facecolor=bg_color)
    ax1.imshow(raw_diff.astype(np.uint8))
    ax1.set_title("Human Vision: Raw Difference\n(All Black = 100% Invisible to Eye)", 
                  color=text_color, fontsize=9.5, fontweight="bold")
    ax1.axis('off')

    # Panel 2: 50x Amplified Spatial Heatmap
    ax2 = fig.add_subplot(132, facecolor=bg_color)
    im2 = ax2.imshow(amplified_diff)
    ax2.set_title("Forensic 50x Amplified Map\n(Reveals Exact Embedded Footprint)", 
                  color="#00d2d3", fontsize=9.5, fontweight="bold")
    ax2.axis('off')

    # Panel 3: Stego LSB Bit Plane 0 (Shows high-entropy data noise)
    ax3 = fig.add_subplot(133, facecolor=bg_color)
    ax3.imshow(lsb_stego, cmap='gray')
    ax3.set_title("LSB Bit-Plane 0 Noise\n(Hidden Data Replaces Natural Smoothness)", 
                  color="#ff9f43", fontsize=9.5, fontweight="bold")
    ax3.axis('off')

    fig.tight_layout(pad=1.5)
    return fig


def generate_comparison_figure(
    cover_img: Image.Image,
    stego_img: Image.Image,
    dark_mode: bool = True
) -> tuple[Figure, dict]:
    """
    Section 1: Before vs After side-by-side comparison.
    Returns (fig, clickable_images_map) where clickable_images_map maps each
    matplotlib Axes to (title, PIL.Image) for click-to-enlarge inspection.
    """
    bg_color = "#181a1f" if dark_mode else "#f8f9fa"
    text_color = "#e1e4e8" if dark_mode else "#1f2328"

    fig = Figure(figsize=(11.5, 5.4), facecolor=bg_color, dpi=100, layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.04, wspace=0.03, hspace=0.02)

    cover_disp, _ = _scaled_for_analysis(cover_img)
    stego_disp, _ = _scaled_for_analysis(stego_img)

    c_arr = np.array(cover_disp.convert("RGB"), dtype=np.uint8)
    s_arr = np.array(stego_disp.convert("RGB"), dtype=np.uint8)

    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1])

    # Panel 1: Cover photo (BEFORE)
    ax1 = fig.add_subplot(gs[0, 0], facecolor=bg_color)
    ax1.imshow(c_arr)
    ax1.set_title("BEFORE: Cover Image\n(Original, nothing hidden yet • Click to zoom)",
                  color=text_color, fontsize=11, fontweight="bold")
    ax1.axis('off')

    # Panel 2: Stego photo (AFTER)
    ax2 = fig.add_subplot(gs[0, 1], facecolor=bg_color)
    ax2.imshow(s_arr)
    ax2.set_title("AFTER: Stego Image\n(Data hidden inside - looks identical • Click to zoom)",
                  color=text_color, fontsize=11, fontweight="bold")
    ax2.axis('off')

    clickable_images = {
        ax1: ("BEFORE: Cover Image (Original)", cover_img.convert("RGB")),
        ax2: ("AFTER: Stego Image (Data Hidden Inside)", stego_img.convert("RGB")),
    }
    return fig, clickable_images


def generate_forensic_proof_figure(
    cover_img: Image.Image,
    stego_img: Image.Image,
    dark_mode: bool = True
) -> tuple[Figure, dict]:
    """
    Section 2: 50x Amplified Difference & LSB Bit-Plane 0 side-by-side.
    Returns (fig, clickable_images_map) for click-to-enlarge inspection.
    """
    bg_color = "#181a1f" if dark_mode else "#f8f9fa"

    fig = Figure(figsize=(11.5, 5.4), facecolor=bg_color, dpi=100, layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.04, wspace=0.03, hspace=0.02)

    cover_disp, _ = _scaled_for_analysis(cover_img)
    stego_disp, _ = _scaled_for_analysis(stego_img)

    c_arr = np.array(cover_disp.convert("RGB"), dtype=np.uint8)
    s_arr = np.array(stego_disp.convert("RGB"), dtype=np.uint8)

    raw_diff = np.abs(c_arr.astype(np.int16) - s_arr.astype(np.int16))
    amplified_diff = np.clip(raw_diff * 50, 0, 255).astype(np.uint8)
    lsb_stego = (np.array(stego_disp.convert("L"), dtype=np.uint8) & 1) * 255

    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1])

    # Panel 1: 50x Amplified diff heatmap
    ax1 = fig.add_subplot(gs[0, 0], facecolor=bg_color)
    ax1.imshow(amplified_diff)
    ax1.set_title("50x Amplified Difference\n(Every altered pixel, lit up • Click to zoom)",
                  color="#00d2d3", fontsize=11, fontweight="bold")
    ax1.axis('off')

    # Panel 2: LSB Bit-plane view
    ax2 = fig.add_subplot(gs[0, 1], facecolor=bg_color)
    ax2.imshow(lsb_stego, cmap='gray')
    ax2.set_title("LSB Bit-Plane 0\n(The bit layer the payload lives in • Click to zoom)",
                  color="#ff9f43", fontsize=11, fontweight="bold")
    ax2.axis('off')

    clickable_images = {
        ax1: ("50x Amplified Difference", Image.fromarray(amplified_diff)),
        ax2: ("LSB Bit-Plane 0", Image.fromarray(lsb_stego)),
    }
    return fig, clickable_images


def generate_hue_histogram_figure(
    cover_img: Image.Image,
    stego_img: Image.Image,
    dark_mode: bool = True
) -> Figure:
    """
    Generates a 360° Hue Angular Frequency Histogram showing pixel density around the wheel
    for Before vs After, and highlights color bin perturbations.
    """
    bg_color = "#181a1f" if dark_mode else "#f8f9fa"
    text_color = "#e1e4e8" if dark_mode else "#1f2328"
    grid_color = "#353b45" if dark_mode else "#d0d7de"

    fig = Figure(figsize=(11.5, 3.6), facecolor=bg_color, dpi=100)

    c_arr = np.array(cover_img.convert("RGB"), dtype=np.float32) / 255.0
    s_arr = np.array(stego_img.convert("RGB"), dtype=np.float32) / 255.0

    hsv_c = rgb_to_hsv(c_arr.reshape(-1, 3))
    hsv_s = rgb_to_hsv(s_arr.reshape(-1, 3))

    # Mask out very dark or desaturated pixels where hue is unstable
    sat_mask_c = hsv_c[:, 1] > 0.08
    sat_mask_s = hsv_s[:, 1] > 0.08

    hues_c = hsv_c[sat_mask_c, 0] * 360.0
    hues_s = hsv_s[sat_mask_s, 0] * 360.0

    bins = np.linspace(0, 360, 73)  # 5-degree bins
    hist_c, _ = np.histogram(hues_c, bins=bins)
    hist_s, _ = np.histogram(hues_s, bins=bins)
    bin_centers = (bins[:-1] + bins[1:]) / 2.0
    bin_diff = np.abs(hist_s.astype(np.int64) - hist_c.astype(np.int64))

    # Linear comparison
    ax1 = fig.add_subplot(121, facecolor=bg_color)
    ax1.plot(bin_centers, hist_c, label='Before (Cover)', color='#3498db', linewidth=1.5)
    ax1.plot(bin_centers, hist_s, label='After (Stego)', color='#2ecc71', linewidth=1.5, linestyle='--')
    ax1.set_xlabel('Hue Angle (Degrees 0°-360°)', color=text_color, fontsize=8.5)
    ax1.set_ylabel('Pixel Count', color=text_color, fontsize=8.5)
    ax1.set_title("360° Hue Spectrum Frequency Distribution", color=text_color, fontsize=9.5, fontweight='bold')
    ax1.legend(loc='upper right', facecolor=bg_color, edgecolor=grid_color, labelcolor=text_color, fontsize=8)
    ax1.tick_params(colors=text_color, labelsize=7.5)
    ax1.grid(color=grid_color, linestyle=':', linewidth=0.5)

    # Bin perturbations / delta
    ax2 = fig.add_subplot(122, facecolor=bg_color)
    ax2.bar(bin_centers, bin_diff, width=4.5, color='#e74c3c', alpha=0.85, edgecolor='none')
    ax2.set_xlabel('Hue Angle (Degrees 0°-360°)', color=text_color, fontsize=8.5)
    ax2.set_ylabel('Absolute Frequency Shift (|Stego - Cover|)', color=text_color, fontsize=8.5)
    ax2.set_title("Color Bin Perturbation (Forensic Hue Deltas)", color="#ff6b6b", fontsize=9.5, fontweight='bold')
    ax2.tick_params(colors=text_color, labelsize=7.5)
    ax2.grid(color=grid_color, linestyle=':', linewidth=0.5)

    fig.tight_layout(pad=1.5)
    return fig
