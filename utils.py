"""
Utils - Helper functions for Image Steganography GUI App.
Provides file sizing, image thumbnail generation, sample asset creation, and format verification.
"""

import os
from PIL import Image, ImageDraw, ImageFont
import numpy as np


def format_bytes(size_bytes: int) -> str:
    """Format bytes into human-readable string (B, KB, MB, GB)."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def load_image_rgb(file_path: str) -> Image.Image:
    """Loads an image from file and ensures it is converted to RGB mode."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    img = Image.open(file_path)
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img


def get_image_info(img: Image.Image, file_path: str = "") -> dict:
    """Returns a dictionary of image dimensions, format, and capacity."""
    w, h = img.size
    total_pixels = w * h
    total_channel_bytes = total_pixels * 3
    max_payload_bytes = (total_channel_bytes // 8) - 128  # minus header margin (incl. HMAC tag)
    
    file_size_str = "In-memory"
    if file_path and os.path.exists(file_path):
        file_size_str = format_bytes(os.path.getsize(file_path))

    return {
        "width": w,
        "height": h,
        "resolution": f"{w} x {h} px",
        "total_pixels": total_pixels,
        "color_mode": img.mode,
        "file_size": file_size_str,
        "max_capacity_bytes": max(0, max_payload_bytes),
        "max_capacity_str": format_bytes(max(0, max_payload_bytes)),
    }


def create_sample_assets(target_dir: str = "sample_data"):
    """
    Creates a colorful sample cover image and secret test files
    for quick demonstration and testing of the steganography application.
    """
    os.makedirs(target_dir, exist_ok=True)
    cover_path = os.path.join(target_dir, "sample_cover.png")
    secret_txt_path = os.path.join(target_dir, "secret_message.txt")
    secret_file_path = os.path.join(target_dir, "confidential_memo.txt")

    # Generate colorful gradient image with shapes (ideal for color wheel demonstration)
    if not os.path.exists(cover_path):
        w, h = 600, 450
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        # Create rich multi-color gradient (Red, Green, Blue, Yellow, Cyan)
        for y in range(h):
            for x in range(w):
                arr[y, x, 0] = int(255 * (x / w))                     # Red gradient
                arr[y, x, 1] = int(255 * (y / h))                     # Green gradient
                arr[y, x, 2] = int(255 * (1.0 - ((x + y) / (w + h)))) # Blue gradient
        
        sample_img = Image.fromarray(arr, mode="RGB")
        draw = ImageDraw.Draw(sample_img)
        
        # Draw some vibrant circles and rectangles
        draw.ellipse([80, 80, 240, 240], fill=(255, 105, 180), outline=(255, 255, 255), width=3)
        draw.rectangle([340, 100, 520, 260], fill=(0, 210, 211), outline=(255, 255, 255), width=3)
        draw.polygon([(300, 320), (220, 420), (380, 420)], fill=(255, 204, 0), outline=(255, 255, 255), width=3)
        
        # Add labels
        draw.text((115, 150), "STEGO LAB", fill=(255, 255, 255))
        draw.text((365, 170), "COVER IMAGE", fill=(30, 30, 30))
        draw.text((260, 380), "SAMPLE", fill=(30, 30, 30))
        
        sample_img.save(cover_path, "PNG")

    if not os.path.exists(secret_txt_path):
        with open(secret_txt_path, "w", encoding="utf-8") as f:
            f.write(
                "CLASSIFIED MESSAGE:\n\n"
                "This confidential message was embedded invisibly inside the image using LSB Steganography.\n"
                "Even with 4K computer monitors and zoomed lenses, human eyes cannot see a 0.39% color variation.\n"
                "However, the Color Wheel Analyzer mathematically traces every altered chromaticity bin!\n\n"
                "Timestamp: 2026-10-20 | Mission: Classified Image Steganography."
            )

    if not os.path.exists(secret_file_path):
        with open(secret_file_path, "w", encoding="utf-8") as f:
            f.write(
                "--- PROJECT DELTA CONFIDENTIAL BRIEFING ---\n"
                "Agent: 007\n"
                "Payload Type: Embedded Binary File\n"
                "Status: Successfully Hidden in Lossless PNG Matrix\n"
                "Forensics: Zero perceptual degradation (PSNR > 60 dB).\n"
            )

    return cover_path, secret_txt_path
