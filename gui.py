"""
GUI Application for Image Steganography with Forensic Color Wheel Analysis.
Built with CustomTkinter and Matplotlib.
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image, ImageTk
import numpy as np

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

import stego_engine
import color_wheel_analyzer
import utils


class SteganographyApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Window Configuration ---
        self.title("Image Steganography GUI App")
        self.geometry("1260x860")
        self.minsize(1080, 720)
        
        # Configure appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # State Variables
        self.cover_image: Image.Image = None
        self.cover_path: str = ""
        self.stego_image: Image.Image = None
        self.stego_path: str = ""
        
        self.secret_file_path: str = ""
        self.extracted_result: dict = None
        
        # Color wheel / Analysis state
        self.analysis_cover: Image.Image = None
        self.analysis_stego: Image.Image = None
        self.current_metrics: dict = None
        self.current_analysis_view: str = "🖼️ Before vs After Comparison"
        self.canvas_widget = None
        self.clickable_axes_map: dict = {}

        # Build UI
        self._build_header()
        self._build_tabs()
        self._build_footer()

        # Generate sample assets and pre-load demo if available
        self._init_samples()

    def _init_samples(self):
        """Generates sample cover and secret files in background."""
        try:
            cover_path, secret_path = utils.create_sample_assets()
            self.sample_cover_path = cover_path
            self.sample_secret_path = secret_path
        except Exception as e:
            print("Failed to initialize sample assets:", e)

    # -------------------------------------------------------------
    # UI CONSTRUCTION
    # -------------------------------------------------------------
    def _build_header(self):
        """Top Header Bar with App Title, Subtitle, and Quick Actions."""
        header_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=("#e2e8f0", "#181a1f"), height=70)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)

        # Title & Subtitle container
        title_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_box.pack(side="left", padx=20, pady=10)

        app_title = ctk.CTkLabel(
            title_box, 
            text="🔒 Image Steganography GUI App", 
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=("#1e293b", "#f8fafc")
        )
        app_title.pack(anchor="w")

        app_sub = ctk.CTkLabel(
            title_box, 
            text="Conceal Secret Messages & Files in Images • Forensic Color Wheel Steganalysis", 
            font=ctk.CTkFont(size=12),
            text_color=("#64748b", "#94a3b8")
        )
        app_sub.pack(anchor="w")

        # Right control panel (Demo button + Theme toggle)
        right_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        right_box.pack(side="right", padx=20, pady=10)

        demo_btn = ctk.CTkButton(
            right_box,
            text="✨ Load Demo Sample",
            width=150,
            height=32,
            fg_color=("#3b82f6", "#2563eb"),
            hover_color=("#2563eb", "#1d4ed8"),
            command=self._load_demo_sample
        )
        demo_btn.pack(side="left", padx=8)

        self.theme_switch = ctk.CTkSwitch(
            right_box,
            text="Dark Mode",
            command=self._toggle_theme,
            font=ctk.CTkFont(size=12)
        )
        self.theme_switch.select()
        self.theme_switch.pack(side="left", padx=8)

    def _build_tabs(self):
        """Build Main Navigation Tabs."""
        self.tabview = ctk.CTkTabview(self, corner_radius=10)
        self.tabview.pack(fill="both", expand=True, padx=16, pady=8)

        self.tab_encode = self.tabview.add("  🔒 Hide Data (Encode)  ")
        self.tab_decode = self.tabview.add("  🔓 Extract Data (Decode)  ")
        self.tab_analysis = self.tabview.add("  🎡 Color Wheel & Steganalysis  ")

        self._build_encode_tab()
        self._build_decode_tab()
        self._build_analysis_tab()

    # -------------------------------------------------------------
    # TAB 1: ENCODE / HIDE DATA
    # -------------------------------------------------------------
    def _build_encode_tab(self):
        tab = self.tab_encode

        # Two-column layout
        left_col = ctk.CTkFrame(tab, corner_radius=8)
        left_col.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)

        right_col = ctk.CTkFrame(tab, corner_radius=8)
        right_col.pack(side="right", fill="both", expand=True, padx=(4, 8), pady=8)

        # === LEFT COLUMN: Cover Image ===
        ctk.CTkLabel(
            left_col, 
            text="1. Cover Image Selection", 
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14, 8))

        btn_row = ctk.CTkFrame(left_col, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=4)

        ctk.CTkButton(
            btn_row, 
            text="📁 Browse Cover Image", 
            command=self._browse_cover_image,
            height=34
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            btn_row, 
            text="✨ Use Sample", 
            width=100, 
            height=34,
            fg_color=("#475569", "#334155"),
            command=self._load_sample_cover
        ).pack(side="right", padx=(4, 0))

        # Thumbnail Container
        self.cover_preview_frame = ctk.CTkFrame(left_col, height=240, fg_color=("#cbd5e1", "#0f172a"))
        self.cover_preview_frame.pack(fill="x", padx=16, pady=10)
        self.cover_preview_frame.pack_propagate(False)

        self.cover_preview_label = ctk.CTkLabel(
            self.cover_preview_frame, 
            text="No Image Loaded\nClick 'Browse Cover Image' or 'Use Sample'",
            text_color=("#64748b", "#94a3b8")
        )
        self.cover_preview_label.pack(expand=True)

        # Image Specs Card
        self.cover_specs_frame = ctk.CTkFrame(left_col, fg_color=("#f1f5f9", "#1e293b"))
        self.cover_specs_frame.pack(fill="x", padx=16, pady=8)

        self.lbl_cover_res = ctk.CTkLabel(self.cover_specs_frame, text="Resolution: —", font=ctk.CTkFont(size=12))
        self.lbl_cover_res.pack(anchor="w", padx=12, pady=(8, 2))

        self.lbl_cover_size = ctk.CTkLabel(self.cover_specs_frame, text="File Size: —", font=ctk.CTkFont(size=12))
        self.lbl_cover_size.pack(anchor="w", padx=12, pady=2)

        self.lbl_cover_cap = ctk.CTkLabel(
            self.cover_specs_frame, 
            text="Max Hidden Payload Capacity: —", 
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#0284c7", "#38bdf8")
        )
        self.lbl_cover_cap.pack(anchor="w", padx=12, pady=(2, 8))

        # === RIGHT COLUMN: Secret Payload & Actions ===
        ctk.CTkLabel(
            right_col, 
            text="2. Secret Payload & Options", 
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14, 8))

        # Segmented button: Text Message vs File
        self.payload_type_var = ctk.StringVar(value="text")
        self.seg_payload = ctk.CTkSegmentedButton(
            right_col, 
            values=["💬 Secret Message (Text)", "📁 Secret File (Any Format)"],
            command=self._on_payload_type_change,
            height=32
        )
        self.seg_payload.set("💬 Secret Message (Text)")
        self.seg_payload.pack(fill="x", padx=16, pady=4)

        # Text Message Frame
        self.text_payload_frame = ctk.CTkFrame(right_col, fg_color="transparent")
        self.text_payload_frame.pack(fill="both", expand=True, padx=16, pady=4)

        self.msg_textbox = ctk.CTkTextbox(
            self.text_payload_frame, 
            height=130, 
            font=ctk.CTkFont(size=13)
        )
        self.msg_textbox.pack(fill="both", expand=True, pady=(4, 4))
        self.msg_textbox.insert("0.0", "Type your secret message here...")
        self.msg_textbox.bind("<KeyRelease>", self._update_payload_stats)

        # File Payload Frame (Hidden by default)
        self.file_payload_frame = ctk.CTkFrame(right_col, fg_color="transparent")

        file_select_row = ctk.CTkFrame(self.file_payload_frame, fg_color="transparent")
        file_select_row.pack(fill="x", pady=6)

        ctk.CTkButton(
            file_select_row, 
            text="📂 Choose File to Hide", 
            command=self._browse_secret_file,
            height=34
        ).pack(side="left", padx=(0, 8))

        self.lbl_secret_file_info = ctk.CTkLabel(
            file_select_row, 
            text="No file selected", 
            text_color=("#64748b", "#94a3b8"),
            font=ctk.CTkFont(size=12)
        )
        self.lbl_secret_file_info.pack(side="left")

        # Capacity Indicator & Stats Bar
        stats_frame = ctk.CTkFrame(right_col, fg_color="transparent")
        stats_frame.pack(fill="x", padx=16, pady=4)

        self.lbl_capacity_stats = ctk.CTkLabel(
            stats_frame, 
            text="Payload: 0 B | 0.0% of capacity used", 
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#94a3b8")
        )
        self.lbl_capacity_stats.pack(anchor="w")

        self.capacity_progressbar = ctk.CTkProgressBar(stats_frame, height=8)
        self.capacity_progressbar.set(0)
        self.capacity_progressbar.pack(fill="x", pady=(2, 6))

        # Security & Compression Options
        opts_frame = ctk.CTkFrame(right_col, fg_color=("#f1f5f9", "#1e293b"))
        opts_frame.pack(fill="x", padx=16, pady=6)

        self.compress_var = ctk.BooleanVar(value=True)
        self.chk_compress = ctk.CTkCheckBox(
            opts_frame, 
            text="🗜️ Enable zlib Compression (Reduces payload size)", 
            variable=self.compress_var,
            font=ctk.CTkFont(size=12)
        )
        self.chk_compress.pack(anchor="w", padx=12, pady=(8, 4))

        self.encrypt_var = ctk.BooleanVar(value=False)
        self.chk_encrypt = ctk.CTkCheckBox(
            opts_frame, 
            text="🔒 Password Protection (PBKDF2-SHA256 Encrypted)", 
            variable=self.encrypt_var,
            command=self._toggle_password_field,
            font=ctk.CTkFont(size=12)
        )
        self.chk_encrypt.pack(anchor="w", padx=12, pady=4)

        self.pwd_frame = ctk.CTkFrame(opts_frame, fg_color="transparent")
        self.txt_encode_password = ctk.CTkEntry(
            self.pwd_frame, 
            placeholder_text="Enter secret encryption password...", 
            show="*", 
            height=30
        )
        self.txt_encode_password.pack(side="left", fill="x", expand=True, padx=(12, 6), pady=(0, 8))

        self.show_pwd_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.pwd_frame, 
            text="Show", 
            variable=self.show_pwd_var, 
            command=self._toggle_show_pwd,
            width=50,
            font=ctk.CTkFont(size=11)
        ).pack(side="right", padx=(0, 12), pady=(0, 8))

        # Big Action Button
        self.btn_encode = ctk.CTkButton(
            right_col,
            text="🚀 Hide Data & Generate Stego Image",
            font=ctk.CTkFont(size=15, weight="bold"),
            height=44,
            fg_color=("#059669", "#10b981"),
            hover_color=("#047857", "#059669"),
            command=self._execute_encoding
        )
        self.btn_encode.pack(fill="x", padx=16, pady=(8, 4))

        # Encode Success/Result Card
        self.encode_result_card = ctk.CTkFrame(right_col, fg_color=("#ecfdf5", "#064e3b"))
        self.encode_result_label = ctk.CTkLabel(
            self.encode_result_card, 
            text="✅ Ready. Select an image and click Hide Data.",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#065f46", "#6ee7b7")
        )
        self.encode_result_label.pack(side="left", padx=12, pady=8)

        self.btn_save_stego = ctk.CTkButton(
            self.encode_result_card,
            text="💾 Save Stego Image",
            width=130,
            height=28,
            fg_color=("#047857", "#059669"),
            command=self._save_stego_image
        )
        self.btn_save_stego.pack(side="right", padx=(4, 8), pady=6)

        self.btn_view_analysis = ctk.CTkButton(
            self.encode_result_card,
            text="🎡 View Color Wheel",
            width=140,
            height=28,
            fg_color=("#0284c7", "#0284c7"),
            command=self._switch_to_analysis
        )
        self.btn_view_analysis.pack(side="right", padx=(8, 4), pady=6)

    # -------------------------------------------------------------
    # TAB 2: EXTRACT / DECODE DATA
    # -------------------------------------------------------------
    def _build_decode_tab(self):
        tab = self.tab_decode

        left_col = ctk.CTkFrame(tab, corner_radius=8)
        left_col.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)

        right_col = ctk.CTkFrame(tab, corner_radius=8)
        right_col.pack(side="right", fill="both", expand=True, padx=(4, 8), pady=8)

        # === LEFT COLUMN: Stego Image Input ===
        ctk.CTkLabel(
            left_col, 
            text="1. Encoded Stego Image", 
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14, 8))

        btn_row = ctk.CTkFrame(left_col, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=4)

        ctk.CTkButton(
            btn_row, 
            text="📁 Browse Stego Image", 
            command=self._browse_stego_image,
            height=34
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            btn_row, 
            text="⚡ Use Last Encoded", 
            width=130, 
            height=34,
            fg_color=("#475569", "#334155"),
            command=self._use_last_encoded
        ).pack(side="right", padx=(4, 0))

        # Thumbnail Container
        self.stego_preview_frame = ctk.CTkFrame(left_col, height=240, fg_color=("#cbd5e1", "#0f172a"))
        self.stego_preview_frame.pack(fill="x", padx=16, pady=10)
        self.stego_preview_frame.pack_propagate(False)

        self.stego_preview_label = ctk.CTkLabel(
            self.stego_preview_frame, 
            text="No Stego Image Loaded\nSelect an image containing hidden data",
            text_color=("#64748b", "#94a3b8")
        )
        self.stego_preview_label.pack(expand=True)

        # Image Specs Card
        self.stego_specs_frame = ctk.CTkFrame(left_col, fg_color=("#f1f5f9", "#1e293b"))
        self.stego_specs_frame.pack(fill="x", padx=16, pady=8)

        self.lbl_stego_res = ctk.CTkLabel(self.stego_specs_frame, text="Resolution: —", font=ctk.CTkFont(size=12))
        self.lbl_stego_res.pack(anchor="w", padx=12, pady=(8, 2))

        self.lbl_stego_size = ctk.CTkLabel(self.stego_specs_frame, text="File Size: —", font=ctk.CTkFont(size=12))
        self.lbl_stego_size.pack(anchor="w", padx=12, pady=(2, 8))

        # === RIGHT COLUMN: Decryption & Reveal ===
        ctk.CTkLabel(
            right_col, 
            text="2. Extraction & Decryption", 
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14, 8))

        pwd_frame = ctk.CTkFrame(right_col, fg_color=("#f1f5f9", "#1e293b"))
        pwd_frame.pack(fill="x", padx=16, pady=6)

        ctk.CTkLabel(
            pwd_frame, 
            text="Optional Password (if carrier is encrypted):", 
            font=ctk.CTkFont(size=12)
        ).pack(anchor="w", padx=12, pady=(8, 2))

        pwd_input_row = ctk.CTkFrame(pwd_frame, fg_color="transparent")
        pwd_input_row.pack(fill="x", padx=12, pady=(0, 8))

        self.txt_decode_password = ctk.CTkEntry(
            pwd_input_row, 
            placeholder_text="Enter password (leave blank if none)...", 
            show="*", 
            height=32
        )
        self.txt_decode_password.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.show_decode_pwd_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            pwd_input_row, 
            text="Show", 
            variable=self.show_decode_pwd_var, 
            command=self._toggle_show_decode_pwd,
            width=50,
            font=ctk.CTkFont(size=11)
        ).pack(side="right")

        # Extract Button
        self.btn_extract = ctk.CTkButton(
            right_col,
            text="🔓 Extract & Reveal Hidden Data",
            font=ctk.CTkFont(size=15, weight="bold"),
            height=44,
            fg_color=("#2563eb", "#3b82f6"),
            hover_color=("#1d4ed8", "#2563eb"),
            command=self._execute_extraction
        )
        self.btn_extract.pack(fill="x", padx=16, pady=8)

        # Extraction Result Box
        self.extract_result_frame = ctk.CTkFrame(right_col, fg_color=("#f1f5f9", "#1e293b"))
        self.extract_result_frame.pack(fill="both", expand=True, padx=16, pady=(4, 8))

        self.lbl_extract_status = ctk.CTkLabel(
            self.extract_result_frame, 
            text="Awaiting extraction...", 
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=("#64748b", "#94a3b8")
        )
        self.lbl_extract_status.pack(anchor="w", padx=12, pady=(8, 4))

        self.extract_textbox = ctk.CTkTextbox(
            self.extract_result_frame, 
            height=140, 
            font=ctk.CTkFont(size=13)
        )
        self.extract_textbox.pack(fill="both", expand=True, padx=12, pady=4)
        self.extract_textbox.configure(state="disabled")

        action_row = ctk.CTkFrame(self.extract_result_frame, fg_color="transparent")
        action_row.pack(fill="x", padx=12, pady=(4, 8))

        self.btn_copy_extracted = ctk.CTkButton(
            action_row, 
            text="📋 Copy to Clipboard", 
            command=self._copy_extracted_text,
            width=140,
            height=30,
            state="disabled"
        )
        self.btn_copy_extracted.pack(side="left", padx=(0, 6))

        self.btn_save_extracted_file = ctk.CTkButton(
            action_row, 
            text="💾 Save Extracted File", 
            command=self._save_extracted_file,
            width=150,
            height=30,
            fg_color=("#059669", "#10b981"),
            state="disabled"
        )
        self.btn_save_extracted_file.pack(side="left", padx=6)

    # -------------------------------------------------------------
    # TAB 3: COLOR WHEEL & STEGANALYSIS INSPECTOR
    # -------------------------------------------------------------
    def _build_analysis_tab(self):
        tab = self.tab_analysis

        # Top Control & Explanation Strip
        top_strip = ctk.CTkFrame(tab, corner_radius=8, fg_color=("#f1f5f9", "#1e293b"))
        top_strip.pack(fill="x", padx=8, pady=(8, 4))

        # View Selector
        ctk.CTkLabel(
            top_strip, 
            text="Analysis View:", 
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="left", padx=(14, 6), pady=8)

        self.seg_analysis_view = ctk.CTkSegmentedButton(
            top_strip,
            values=[
                "🖼️ Before vs After Comparison",
                "🔬 Forensic Diff & LSB Bit-Plane",
            ],
            command=self._on_analysis_view_change,
            height=30
        )
        self.seg_analysis_view.set("🖼️ Before vs After Comparison")
        self.seg_analysis_view.pack(side="left", padx=6, pady=8)

        # Export Plot button
        btn_export_plot = ctk.CTkButton(
            top_strip,
            text="💾 Export Plot",
            width=100,
            height=30,
            fg_color=("#475569", "#334155"),
            command=self._export_analysis_plot
        )
        btn_export_plot.pack(side="right", padx=14, pady=8)

        # Plot Container Frame (Matplotlib FigureCanvasTkAgg)
        self.plot_container = ctk.CTkFrame(tab, corner_radius=8, fg_color=("#e2e8f0", "#181a1f"))
        self.plot_container.pack(fill="both", expand=True, padx=8, pady=4)

        self.empty_plot_label = ctk.CTkLabel(
            self.plot_container,
            text="🖼️ Before vs After Comparison Awaiting Data\n\n"
                 "1. Go to 'Hide Data' tab\n"
                 "2. Select a Cover Image and secret message/file\n"
                 "3. Click 'Hide Data & Generate Stego Image'\n"
                 "The Cover photo, Stego photo, amplified diff heatmap, and bit-plane view will render here!",
            font=ctk.CTkFont(size=14),
            text_color=("#64748b", "#94a3b8")
        )
        self.empty_plot_label.pack(expand=True)

        # Bottom Forensic Metrics Dashboard Cards
        metrics_frame = ctk.CTkFrame(tab, corner_radius=8, fg_color=("#f1f5f9", "#1e293b"))
        metrics_frame.pack(fill="x", padx=8, pady=(4, 8))

        # 6 Grid Metric Cards
        self.cards = {}
        metric_configs = [
            ("verdict", "Human Eye Detectability", "—", "#10b981"),
            ("psnr", "PSNR (Signal-to-Noise)", "— dB", "#38bdf8"),
            ("mse", "Mean Squared Error", "—", "#a855f7"),
            ("altered", "Altered Pixels", "—", "#f43f5e"),
            ("hue_shift", "Mean Hue Shift (ΔH)", "—°", "#fbbf24"),
            ("sat_shift", "Mean Saturation Shift (ΔS)", "—", "#06b6d4"),
        ]

        for i, (key, title, default_val, accent_color) in enumerate(metric_configs):
            card = ctk.CTkFrame(metrics_frame, fg_color=("#ffffff", "#272a33"), corner_radius=6)
            card.pack(side="left", fill="both", expand=True, padx=4, pady=6)

            lbl_t = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=10), text_color=("#64748b", "#94a3b8"))
            lbl_t.pack(anchor="w", padx=8, pady=(4, 0))

            lbl_v = ctk.CTkLabel(
                card, 
                text=default_val, 
                font=ctk.CTkFont(size=12, weight="bold"), 
                text_color=accent_color
            )
            lbl_v.pack(anchor="w", padx=8, pady=(0, 4))
            self.cards[key] = lbl_v

    def _build_footer(self):
        """Bottom status bar with quick tips."""
        footer_frame = ctk.CTkFrame(self, corner_radius=0, height=26, fg_color=("#e2e8f0", "#181a1f"))
        footer_frame.pack(fill="x", side="bottom")
        footer_frame.pack_propagate(False)

        self.lbl_footer_status = ctk.CTkLabel(
            footer_frame, 
            text="Ready • Images must be saved as lossless PNG to preserve LSB steganography data.",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#94a3b8")
        )
        self.lbl_footer_status.pack(side="left", padx=16)

    # -------------------------------------------------------------
    # EVENT HANDLERS & INTERACTIONS
    # -------------------------------------------------------------
    def _toggle_theme(self):
        if self.theme_switch.get() == 1:
            ctk.set_appearance_mode("dark")
        else:
            ctk.set_appearance_mode("light")
        # Re-render plot with updated theme if available
        if self.analysis_cover and self.analysis_stego:
            self._render_analysis_plot()

    def _on_payload_type_change(self, choice):
        if "Text" in choice:
            self.file_payload_frame.pack_forget()
            self.text_payload_frame.pack(fill="both", expand=True, padx=16, pady=4)
        else:
            self.text_payload_frame.pack_forget()
            self.file_payload_frame.pack(fill="both", expand=True, padx=16, pady=4)
        self._update_payload_stats()

    def _toggle_password_field(self):
        if self.encrypt_var.get():
            self.pwd_frame.pack(fill="x", pady=2)
        else:
            self.pwd_frame.pack_forget()

    def _toggle_show_pwd(self):
        self.txt_encode_password.configure(show="" if self.show_pwd_var.get() else "*")

    def _toggle_show_decode_pwd(self):
        self.txt_decode_password.configure(show="" if self.show_decode_pwd_var.get() else "*")

    def _browse_cover_image(self):
        path = filedialog.askopenfilename(
            title="Select Cover Image",
            filetypes=[
                ("Image Files", "*.png;*.jpg;*.jpeg;*.bmp;*.webp;*.tiff"),
                ("All Files", "*.*")
            ]
        )
        if path:
            self._load_cover_image(path)

    def _load_sample_cover(self):
        if hasattr(self, "sample_cover_path") and os.path.exists(self.sample_cover_path):
            self._load_cover_image(self.sample_cover_path)
        else:
            messagebox.showwarning("Sample Not Found", "Sample cover image was not found.")

    def _load_demo_sample(self):
        """Loads demo cover image and demo secret text message."""
        self._load_sample_cover()
        if hasattr(self, "sample_secret_path") and os.path.exists(self.sample_secret_path):
            with open(self.sample_secret_path, "r", encoding="utf-8") as f:
                content = f.read()
            self.seg_payload.set("💬 Secret Message (Text)")
            self._on_payload_type_change("💬 Secret Message (Text)")
            self.msg_textbox.delete("0.0", "end")
            self.msg_textbox.insert("0.0", content)
            self._update_payload_stats()
            self.lbl_footer_status.configure(
                text="Demo sample loaded! Click 'Hide Data & Generate Stego Image' to test."
            )

    def _load_cover_image(self, path: str):
        try:
            img = utils.load_image_rgb(path)
            self.cover_image = img
            self.cover_path = path

            # Update preview thumbnail
            self._update_thumbnail(img, self.cover_preview_label, self.cover_preview_frame)

            # Update specs
            info = utils.get_image_info(img, path)
            self.lbl_cover_res.configure(text=f"Resolution: {info['resolution']}")
            self.lbl_cover_size.configure(text=f"File Size: {info['file_size']} | Pixels: {info['total_pixels']:,}")
            self.lbl_cover_cap.configure(text=f"Max Hidden Capacity: {info['max_capacity_str']} (1-bit LSB)")

            self._update_payload_stats()
            self.lbl_footer_status.configure(text=f"Cover Image Loaded: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("Image Load Error", f"Failed to load image:\n{e}")

    def _browse_secret_file(self):
        path = filedialog.askopenfilename(
            title="Select Secret File to Hide",
            filetypes=[("All Files", "*.*")]
        )
        if path:
            self.secret_file_path = path
            fname = os.path.basename(path)
            fsize = utils.format_bytes(os.path.getsize(path))
            self.lbl_secret_file_info.configure(
                text=f"{fname} ({fsize})", 
                text_color=("#0284c7", "#38bdf8")
            )
            self._update_payload_stats()

    def _update_payload_stats(self, event=None):
        if not self.cover_image:
            self.lbl_capacity_stats.configure(text="Please load a cover image first.")
            self.capacity_progressbar.set(0)
            return

        info = utils.get_image_info(self.cover_image)
        max_bytes = info["max_capacity_bytes"]

        is_text = "Text" in self.seg_payload.get()
        if is_text:
            text_content = self.msg_textbox.get("0.0", "end-1c")
            payload_len = len(text_content.encode("utf-8"))
            count_label = f"Message: {len(text_content):,} chars, {payload_len:,} bytes"
        else:
            if self.secret_file_path and os.path.exists(self.secret_file_path):
                payload_len = os.path.getsize(self.secret_file_path)
                count_label = f"File: {os.path.basename(self.secret_file_path)} ({utils.format_bytes(payload_len)})"
            else:
                payload_len = 0
                count_label = "No file chosen"

        ratio = min(1.0, payload_len / max_bytes) if max_bytes > 0 else 0
        pct = ratio * 100.0

        color = "#10b981" if pct < 60 else ("#f59e0b" if pct < 85 else "#ef4444")
        self.capacity_progressbar.set(ratio)
        self.capacity_progressbar.configure(progress_color=color)

        self.lbl_capacity_stats.configure(
            text=f"{count_label} | {pct:.2f}% of {info['max_capacity_str']} used",
            text_color=color
        )

    def _update_thumbnail(self, pil_img: Image.Image, label_widget: ctk.CTkLabel, container_widget: ctk.CTkFrame):
        """Generates a high-quality aspect-ratio-preserved thumbnail for the given label."""
        cw = max(260, container_widget.winfo_width() if container_widget.winfo_width() > 50 else 260)
        ch = max(220, container_widget.winfo_height() if container_widget.winfo_height() > 50 else 220)

        # Maintain aspect ratio
        thumb = pil_img.copy()
        target_w = max(50, cw - 20)
        target_h = max(50, ch - 20)
        thumb.thumbnail((target_w, target_h), Image.Resampling.LANCZOS)
        tw, th = thumb.size

        ctk_img = ctk.CTkImage(light_image=thumb, dark_image=thumb, size=(tw, th))
        label_widget.configure(image=ctk_img, text="")
        label_widget.image = ctk_img

    # -------------------------------------------------------------
    # EXECUTION: ENCODE / HIDE
    # -------------------------------------------------------------
    def _execute_encoding(self):
        if not self.cover_image:
            messagebox.showwarning("Missing Image", "Please load a Cover Image first.")
            return

        is_text = "Text" in self.seg_payload.get()
        if is_text:
            text = self.msg_textbox.get("0.0", "end-1c")
            if not text.strip():
                messagebox.showwarning("Empty Message", "Please type a message to hide.")
                return
            payload_bytes = text.encode("utf-8")
            is_file = False
            filename = ""
        else:
            if not self.secret_file_path or not os.path.exists(self.secret_file_path):
                messagebox.showwarning("Missing File", "Please choose a secret file to hide.")
                return
            with open(self.secret_file_path, "rb") as f:
                payload_bytes = f.read()
            is_file = True
            filename = os.path.basename(self.secret_file_path)

        password = self.txt_encode_password.get() if self.encrypt_var.get() else None
        if self.encrypt_var.get() and not password:
            messagebox.showwarning("Password Required", "You checked Password Protection but left the password blank.")
            return

        compress = self.compress_var.get()

        try:
            self.btn_encode.configure(state="disabled", text="⏳ Encoding Data into Image Matrix...")
            self.lbl_footer_status.configure(text="Embedding payload using LSB algorithm...")
            self.update_idletasks()

            # Execute embedding
            stego = stego_engine.embed_data(
                cover_image=self.cover_image,
                payload_data=payload_bytes,
                is_file=is_file,
                filename=filename,
                password=password,
                compress=compress
            )

            self.stego_image = stego
            self.analysis_cover = self.cover_image
            self.analysis_stego = stego

            self.encode_result_card.pack(fill="x", padx=16, pady=8)
            self.encode_result_label.configure(
                text="✅ Data Hidden Successfully! (computing forensic metrics...)"
            )
            self.lbl_footer_status.configure(
                text="Payload embedded successfully! Computing forensic metrics..."
            )

        except Exception as e:
            messagebox.showerror("Steganography Error", f"Failed to encode data:\n{e}")
            self.btn_encode.configure(state="normal", text="🚀 Hide Data & Generate Stego Image")
            return
        finally:
            self.btn_encode.configure(state="normal", text="🚀 Hide Data & Generate Stego Image")

        # Metrics + dashboard are computed separately from the embed step
        # itself: the stego image above is already valid and saveable even
        # if this part hits a problem (e.g. on an unusually low-memory
        # machine), so a failure here is shown as its own warning rather
        # than a false "encoding failed".
        try:
            metrics = color_wheel_analyzer.compute_metrics(self.cover_image, self.stego_image)
            self.current_metrics = metrics

            note = " (metrics estimated from a downsampled copy for this very large image)" if metrics.get("downsampled_for_analysis") else ""
            self.encode_result_label.configure(
                text=f"✅ Data Hidden Successfully! (PSNR: {metrics['psnr']:.1f} dB | {metrics['changed_pixels']:,} px altered){note}"
            )
            self.lbl_footer_status.configure(
                text=f"Payload embedded successfully! {metrics['changed_pixels']:,} pixels modified (100% invisible to eye)."
            )
            self._render_analysis_plot()
        except Exception as e:
            self.encode_result_label.configure(text="✅ Data Hidden Successfully! (forensic dashboard unavailable)")
            self.lbl_footer_status.configure(text="Stego image ready — you can still save it below.")
            messagebox.showwarning(
                "Dashboard Unavailable",
                f"Your stego image was created successfully and can be saved, "
                f"but the forensic metrics/dashboard couldn't be computed:\n{e}"
            )

    def _save_stego_image(self):
        if not self.stego_image:
            messagebox.showwarning("No Stego Image", "Please generate a stego image first.")
            return

        path = filedialog.asksaveasfilename(
            title="Save Stego Image (Lossless PNG Required)",
            defaultextension=".png",
            filetypes=[("PNG Lossless Image (*.png)", "*.png"), ("Bitmap Image (*.bmp)", "*.bmp")]
        )
        if path:
            try:
                self.stego_image.save(path, format="PNG")
                self.stego_path = path
                messagebox.showinfo("Saved", f"Stego image successfully saved to:\n{path}")
                self.lbl_footer_status.configure(text=f"Stego image saved to: {os.path.basename(path)}")
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save image:\n{e}")

    def _switch_to_analysis(self):
        self.tabview.set("  🎡 Color Wheel & Steganalysis  ")

    # -------------------------------------------------------------
    # TAB 2: EXECUTION: DECODE / EXTRACT
    # -------------------------------------------------------------
    def _browse_stego_image(self):
        path = filedialog.askopenfilename(
            title="Select Stego Image to Decode",
            filetypes=[
                ("PNG Lossless Images", "*.png;*.bmp;*.tiff"),
                ("All Images", "*.png;*.jpg;*.jpeg;*.bmp;*.webp;*.tiff"),
                ("All Files", "*.*")
            ]
        )
        if path:
            self._load_stego_image(path)

    def _use_last_encoded(self):
        if self.stego_image:
            self._load_stego_image_from_obj(self.stego_image, "In-Memory Stego Image")
        else:
            messagebox.showwarning("No Image", "No stego image has been generated in this session yet.")

    def _load_stego_image(self, path: str):
        try:
            img = utils.load_image_rgb(path)
            self._load_stego_image_from_obj(img, path)
        except Exception as e:
            messagebox.showerror("Load Error", f"Failed to load stego image:\n{e}")

    def _load_stego_image_from_obj(self, img: Image.Image, path_str: str):
        self.stego_image = img
        self.stego_path = path_str

        self._update_thumbnail(img, self.stego_preview_label, self.stego_preview_frame)
        info = utils.get_image_info(img, path_str if os.path.exists(path_str) else "")
        self.lbl_stego_res.configure(text=f"Resolution: {info['resolution']}")
        self.lbl_stego_size.configure(text=f"File Size: {info['file_size']} | Pixels: {info['total_pixels']:,}")

        self.lbl_extract_status.configure(text="Stego Image Loaded. Ready to extract.")
        self.lbl_footer_status.configure(text=f"Stego Image Ready: {os.path.basename(path_str)}")

    def _execute_extraction(self):
        if not self.stego_image:
            messagebox.showwarning("Missing Image", "Please load a Stego Image to extract.")
            return

        password = self.txt_decode_password.get()
        if not password:
            password = None

        try:
            self.btn_extract.configure(state="disabled", text="⏳ Extracting Data...")
            self.lbl_footer_status.configure(text="Extracting LSB bitstream and verifying checksum...")
            self.update_idletasks()

            res = stego_engine.extract_data(self.stego_image, password=password)
            self.extracted_result = res

            crc_status = "CRC32 Validated ✓" if res["crc_valid"] else "CRC32 Mismatch ⚠️"
            enc_status = "Encrypted ✓" if res["encrypted"] else "Unencrypted"
            comp_status = "Decompressed ✓" if res["compressed"] else "Raw"
            # HMAC integrity is only meaningful when a password was used —
            # without one there's no secret to authenticate with, so only
            # CRC32 (accidental-corruption) checking applies.
            if res["integrity_verified"] is True:
                integrity_status = "HMAC Integrity Verified ✓"
            else:
                integrity_status = "No HMAC (unencrypted)"

            if res["type"] == "text":
                self.lbl_extract_status.configure(
                    text=f"🎉 Text Message Found! ({utils.format_bytes(res['size'])}) • {integrity_status} • {crc_status} • {enc_status} • {comp_status}",
                    text_color=("#059669", "#10b981")
                )
                self.extract_textbox.configure(state="normal")
                self.extract_textbox.delete("0.0", "end")
                self.extract_textbox.insert("0.0", res["text"])
                self.extract_textbox.configure(state="disabled")

                self.btn_copy_extracted.configure(state="normal")
                self.btn_save_extracted_file.configure(state="disabled")

            else:
                fname = res["filename"] or "extracted_file.bin"
                self.lbl_extract_status.configure(
                    text=f"📁 Hidden File Found: '{fname}' ({utils.format_bytes(res['size'])}) • {integrity_status} • {crc_status} • {enc_status}",
                    text_color=("#0284c7", "#38bdf8")
                )
                self.extract_textbox.configure(state="normal")
                self.extract_textbox.delete("0.0", "end")
                self.extract_textbox.insert(
                    "0.0", 
                    f"Binary File Payload Extracted:\n"
                    f"• Original Filename: {fname}\n"
                    f"• Size: {res['size']:,} bytes ({utils.format_bytes(res['size'])})\n"
                    f"• HMAC Integrity: {integrity_status}\n"
                    f"• Checksum: {crc_status}\n"
                    f"Click 'Save Extracted File' below to write this file to your computer."
                )
                self.extract_textbox.configure(state="disabled")

                self.btn_copy_extracted.configure(state="disabled")
                self.btn_save_extracted_file.configure(state="normal")

            self.lbl_footer_status.configure(text="Hidden data successfully extracted and verified!")

        except PermissionError as pe:
            messagebox.showerror("Authentication Failed", str(pe))
            self.lbl_extract_status.configure(text=f"❌ {pe}", text_color="#ef4444")
        except Exception as e:
            messagebox.showerror("Extraction Failed", f"Could not extract steganography data:\n{e}")
            self.lbl_extract_status.configure(text="❌ No valid steganography signature found.", text_color="#ef4444")
        finally:
            self.btn_extract.configure(state="normal", text="🔓 Extract & Reveal Hidden Data")

    def _copy_extracted_text(self):
        if self.extracted_result and self.extracted_result.get("text"):
            self.clipboard_clear()
            self.clipboard_append(self.extracted_result["text"])
            messagebox.showinfo("Copied", "Secret message copied to clipboard!")

    def _save_extracted_file(self):
        if not self.extracted_result or self.extracted_result.get("type") != "file":
            return

        orig_name = self.extracted_result.get("filename") or "extracted_file.bin"
        ext = os.path.splitext(orig_name)[1]

        save_path = filedialog.asksaveasfilename(
            title="Save Extracted File",
            initialfile=orig_name,
            filetypes=[("Original Extension", f"*{ext}"), ("All Files", "*.*")]
        )
        if save_path:
            try:
                with open(save_path, "wb") as f:
                    f.write(self.extracted_result["data"])
                messagebox.showinfo("Saved", f"Extracted file saved successfully:\n{save_path}")
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save file:\n{e}")

    # -------------------------------------------------------------
    # TAB 3: COLOR WHEEL & STEGANALYSIS RENDERING
    # -------------------------------------------------------------
    def _on_analysis_view_change(self, choice):
        self.current_analysis_view = choice
        self._render_analysis_plot()

    def _on_plot_image_click(self, event):
        """Opens the clicked plot image in a zoomable & pannable popup window."""
        if event.inaxes is None or event.inaxes not in self.clickable_axes_map:
            return
        title, pil_img = self.clickable_axes_map[event.inaxes]
        self._open_image_popup(title, pil_img)

    def _open_image_popup(self, title: str, pil_img: Image.Image):
        """Displays a zoomable & pannable popup window showing the clicked image."""
        popup = ctk.CTkToplevel(self)
        popup.title(title)
        popup.geometry("1020x800")
        popup.transient(self)
        popup.grab_set()

        # Top bar: Title + Zoom controls
        top_bar = ctk.CTkFrame(popup, fg_color="transparent")
        top_bar.pack(fill="x", padx=16, pady=(12, 6))

        ctk.CTkLabel(
            top_bar,
            text=f"{title}  ({pil_img.width} × {pil_img.height} px)",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left")

        controls = ctk.CTkFrame(top_bar, fg_color="transparent")
        controls.pack(side="right")

        lbl_zoom = ctk.CTkLabel(controls, text="100%", width=55, font=ctk.CTkFont(size=12, weight="bold"))
        lbl_zoom.pack(side="right", padx=(6, 0))

        # Canvas for smooth zoom + drag-to-pan
        bg_hex = "#0f172a" if ctk.get_appearance_mode() == "Dark" else "#cbd5e1"
        canvas = tk.Canvas(popup, bg=bg_hex, highlightthickness=0, cursor="fleur")
        canvas.pack(fill="both", expand=True, padx=16, pady=(4, 8))

        state = {
            "zoom": 1.0,
            "offset_x": 0.0,
            "offset_y": 0.0,
            "drag_start_x": 0,
            "drag_start_y": 0,
            "tk_img": None,
            "initialized": False,
        }

        def _render_canvas():
            cw = max(1, canvas.winfo_width())
            ch = max(1, canvas.winfo_height())
            z = state["zoom"]

            new_w = max(1, int(pil_img.width * z))
            new_h = max(1, int(pil_img.height * z))

            # Use NEAREST when zooming > 2x so individual pixels/LSB noise stay crisp
            resample = Image.Resampling.NEAREST if z > 2.0 else Image.Resampling.LANCZOS
            resized = pil_img.resize((new_w, new_h), resample)
            tk_img = ImageTk.PhotoImage(resized)
            state["tk_img"] = tk_img

            canvas.delete("all")
            cx = (cw / 2.0) + state["offset_x"]
            cy = (ch / 2.0) + state["offset_y"]
            canvas.create_image(cx, cy, image=tk_img, anchor="center")
            lbl_zoom.configure(text=f"{int(round(z * 100))}%")

        def _fit_to_window():
            cw = max(200, canvas.winfo_width() - 24)
            ch = max(200, canvas.winfo_height() - 24)
            fit_scale = min(cw / pil_img.width, ch / pil_img.height)
            state["zoom"] = fit_scale
            state["offset_x"] = 0.0
            state["offset_y"] = 0.0
            _render_canvas()

        def _set_zoom(new_zoom: float, anchor_x=None, anchor_y=None):
            new_zoom = max(0.1, min(20.0, new_zoom))
            if anchor_x is not None and anchor_y is not None:
                cw = canvas.winfo_width() / 2.0
                ch = canvas.winfo_height() / 2.0
                ratio = new_zoom / state["zoom"]
                state["offset_x"] = (anchor_x - cw) - ratio * ((anchor_x - cw) - state["offset_x"])
                state["offset_y"] = (anchor_y - ch) - ratio * ((anchor_y - ch) - state["offset_y"])
            state["zoom"] = new_zoom
            _render_canvas()

        def _on_mousewheel(event):
            factor = 1.2 if event.delta > 0 else (1.0 / 1.2)
            _set_zoom(state["zoom"] * factor, event.x, event.y)

        def _on_drag_start(event):
            state["drag_start_x"] = event.x
            state["drag_start_y"] = event.y

        def _on_drag_move(event):
            dx = event.x - state["drag_start_x"]
            dy = event.y - state["drag_start_y"]
            state["drag_start_x"] = event.x
            state["drag_start_y"] = event.y
            state["offset_x"] += dx
            state["offset_y"] += dy
            _render_canvas()

        def _on_canvas_configure(event):
            if not state["initialized"] and event.width > 50 and event.height > 50:
                state["initialized"] = True
                _fit_to_window()
            elif state["initialized"]:
                _render_canvas()

        # Buttons: Fit, 100%, Zoom Out (-), Zoom In (+)
        ctk.CTkButton(controls, text="Fit", width=55, height=28, command=_fit_to_window).pack(side="right", padx=3)
        ctk.CTkButton(controls, text="100%", width=55, height=28, command=lambda: _set_zoom(1.0)).pack(side="right", padx=3)
        ctk.CTkButton(controls, text="＋", width=36, height=28, command=lambda: _set_zoom(state["zoom"] * 1.25)).pack(side="right", padx=3)
        ctk.CTkButton(controls, text="－", width=36, height=28, command=lambda: _set_zoom(state["zoom"] / 1.25)).pack(side="right", padx=3)

        canvas.bind("<MouseWheel>", _on_mousewheel)
        canvas.bind("<ButtonPress-1>", _on_drag_start)
        canvas.bind("<B1-Motion>", _on_drag_move)
        canvas.bind("<Configure>", _on_canvas_configure)

        bottom_bar = ctk.CTkFrame(popup, fg_color="transparent")
        bottom_bar.pack(fill="x", padx=16, pady=(0, 12))

        ctk.CTkLabel(
            bottom_bar,
            text="Scroll mouse wheel to zoom in/out • Click and drag to pan",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#94a3b8")
        ).pack(side="left")

        ctk.CTkButton(bottom_bar, text="Close", width=110, height=30, command=popup.destroy).pack(side="right")

    def _render_analysis_plot(self):
        if not self.analysis_cover or not self.analysis_stego:
            return

        is_dark = (ctk.get_appearance_mode() == "Dark")

        # Hide placeholder
        self.empty_plot_label.pack_forget()

        # Section 1: Before vs After | Section 2: 50x Amplified Diff & LSB Bit-Plane 0
        if "Forensic Diff" in self.current_analysis_view:
            fig, clickable_map = color_wheel_analyzer.generate_forensic_proof_figure(
                self.analysis_cover, self.analysis_stego, dark_mode=is_dark
            )
        else:
            fig, clickable_map = color_wheel_analyzer.generate_comparison_figure(
                self.analysis_cover, self.analysis_stego, dark_mode=is_dark
            )

        self.current_figure = fig
        self.clickable_axes_map = clickable_map

        # Clear existing canvas if any
        if self.canvas_widget:
            self.canvas_widget.get_tk_widget().destroy()

        canvas = FigureCanvasTkAgg(fig, master=self.plot_container)
        canvas.draw()
        canvas.mpl_connect("button_press_event", self._on_plot_image_click)
        canvas.get_tk_widget().pack(fill="both", expand=True)
        self.canvas_widget = canvas

        # Update metric cards
        if not self.current_metrics:
            self.current_metrics = color_wheel_analyzer.compute_metrics(self.analysis_cover, self.analysis_stego)

        m = self.current_metrics
        self.cards["verdict"].configure(text=m["human_verdict"], text_color=m["verdict_color"])
        self.cards["psnr"].configure(text=f"{m['psnr']:.2f} dB")
        self.cards["mse"].configure(text=f"{m['mse']:.4f}")
        self.cards["altered"].configure(text=f"{m['changed_pixels']:,} ({m['changed_pixel_pct']:.2f}%)")
        self.cards["hue_shift"].configure(text=f"{m['mean_hue_shift_deg']:.3f}°")
        self.cards["sat_shift"].configure(text=f"{m['mean_sat_shift']:.4f}")

    def _export_analysis_plot(self):
        if not hasattr(self, "current_figure") or not self.current_figure:
            messagebox.showwarning("No Plot", "No analysis plot has been rendered yet.")
            return

        path = filedialog.asksaveasfilename(
            title="Export Color Wheel Analysis Plot",
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"), ("PDF Document", "*.pdf"), ("SVG Vector", "*.svg")]
        )
        if path:
            try:
                self.current_figure.savefig(path, dpi=200, bbox_inches="tight")
                messagebox.showinfo("Export Successful", f"Analysis plot exported to:\n{path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export plot:\n{e}")


def main():
    app = SteganographyApp()
    app.mainloop()


if __name__ == "__main__":
    main()
