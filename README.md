# Image Steganography GUI App
### *Conceal Secret Messages & Files in Images • Forensic Color Wheel Steganalysis*

A Python-based desktop application that implements Least Significant Bit (LSB) steganography to invisibly conceal plain text messages or arbitrary binary files inside images. The app features a **Forensic Color Wheel Analyzer** that visualizes before-and-after chromaticity shifts—scientifically demonstrating how steganographic changes that are 100% invisible to human eyes are exposed across the 360° color spectrum.

---

## 🌟 Key Features

1. **Dual Steganography Modes:**
   - 💬 **Secret Message (Text):** Hide UTF-8 text messages of any length (up to image capacity) with real-time character and byte counters.
   - 📁 **Secret File (Any Format):** Hide arbitrary files (PDFs, documents, executables, ZIP archives, audio, or images) preserving original filename and extension.

2. **Forensic Color Wheel & Steganalysis (Before vs After):**
   - **🎡 Polar Color Wheel (Before vs After):** Plots 2D Hue ($\theta \in [0^\circ, 360^\circ]$) vs Saturation ($r \in [0, 1]$) chromaticity distributions on circular polar wheels.
   - **🔴 Forensic Residual Wheel:** Isolates altered pixels and projects chromaticity shift vectors ($\Delta H, \Delta S$), pinpointing the exact color regions altered by the payload.
   - **📈 360° Hue Frequency Distribution:** Side-by-side angular spectrum and forensic frequency delta bars.
   - **🔬 50x Amplified Spatial Difference & Bit-Plane 0:** Shows why human eyes see uniform black (0 difference) while a 50x boost reveals the embedded payload matrix.

3. **Military-Grade Security & Integrity:**
   - **Optional Encryption:** PBKDF2-HMAC-SHA256 key derivation with 16-byte random cryptographic salt.
   - **Integrity Verification:** 32-bit CRC checksum guarantees byte-for-byte extraction fidelity.
   - **zlib Compression:** Optimizes payload storage, reduces pixel disruption, and maximizes capacity.

4. **Modern Responsive GUI:**
   - Dark and Light mode themes powered by CustomTkinter.
   - Real-time image capacity progress bar.
   - One-click **Demo Sample** button for testing.
   - High-DPI Matplotlib integration with export options (PNG, PDF, SVG).

---

## 🧠 Scientific Principle: Why Human Eyes Can't Detect It, But the Color Wheel Can

### 1. The Human Visual System (HVS) Limitation
- The human eye perceives brightness and contrast according to Weber-Fechner's Law. In natural images, the **Just Noticeable Difference (JND)** threshold for human photoreceptors is roughly **1% to 2%** in luminance and even higher for chromaticity.
- Modifying the least significant bit (LSB) changes an 8-bit color channel ($0 - 255$) by at most $\pm 1$ unit:
  $$\Delta I = \frac{1}{255} \approx 0.39\%$$
- Because $0.39\% \ll 1\%$, the changes are completely absorbed by the human visual cortex. Both the cover and stego images look **100% visually indistinguishable**.
- Metrics confirm this stealth: **PSNR > 60 dB** (anything above 36 dB is imperceptible to human eyes).

### 2. How the Color Wheel Exposes the Changes
- By transforming pixel RGB triplets into **Polar Cylindrical Coordinates (HSV)**:
  - **Hue Angle ($\theta$):** $\theta = \arctan2(\sqrt{3}(G - B), 2R - G - B) \in [0, 2\pi]$
  - **Saturation Radius ($r$):** $r = \frac{\max(R,G,B) - \min(R,G,B)}{\max(R,G,B)}$
- In high-dimensional polar color space, even a single-level change in RGB alters the angular trajectory ($\Delta H$) or saturation radius ($\Delta S$).
- The **Forensic Color Wheel** isolates pixels where modifications occurred, exposing the chromaticity bins and vectors where the secret data was embedded.

---

## 📁 Project Architecture

```
grp_project/
│
├── main.py                     # Primary application entry point
├── gui.py                      # CustomTkinter GUI layout, tabs, and canvas integration
├── stego_engine.py             # LSB Steganography engine (vectorized embed/extract, CRC32, encryption)
├── color_wheel_analyzer.py     # Polar HSV Color Wheel, Hue histograms, and forensic metrics
├── utils.py                    # Image loaders, thumbnail helpers, capacity calculations, sample generator
├── test_gui_integration.py     # Comprehensive automated test suite
├── requirements.txt            # Python dependencies
└── sample_data/                # Built-in demo assets
    ├── sample_cover.png        # Vibrant cover test image
    ├── secret_message.txt      # Sample confidential message
    ├── confidential_memo.txt   # Sample confidential document
    ├── color_wheel_demo.png    # Pre-rendered color wheel comparison
    └── spatial_difference_demo.png # Pre-rendered 50x amplified difference map
```

---

## 🚀 Installation & Getting Started

### 1. Requirements
- Python 3.10+ (Fully compatible with Python 3.14+)
- Dependencies: `customtkinter`, `pillow`, `numpy`, `matplotlib`

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Launch the Application
```bash
python main.py
```

---

## 📖 Step-by-Step User Guide

### 🔒 1. Hiding a Secret Message or File (Encode)
1. In the **Hide Data (Encode)** tab:
   - Click **"Browse Cover Image"** or click **"Use Sample"** to load the built-in demo image.
2. Under **Secret Payload**:
   - Choose **"💬 Secret Message (Text)"** and type or paste your message.
   - OR choose **"📁 Secret File"** and click **"Choose File to Hide"** to select any document, PDF, or archive.
3. *(Optional)* Check **"Password Protection"** and set a secret decryption password.
4. Click **"🚀 Hide Data & Generate Stego Image"**.
5. Once encoded:
   - Click **"💾 Save Stego Image"** and save it as a lossless `.png` file.
   - Click **"🎡 View Color Wheel"** to analyze the invisible changes!

### 🔓 2. Extracting Hidden Data (Decode)
1. Go to the **Extract Data (Decode)** tab.
2. Click **"Browse Stego Image"** (or click **"Use Last Encoded"** to test directly).
3. If password-protected, enter the password in the password field.
4. Click **"🔓 Extract & Reveal Hidden Data"**.
5. The application verifies the container signature and CRC32 checksum:
   - If **Text**: displays the message with a **"Copy to Clipboard"** button.
   - If **File**: displays original filename/size and enables the **"Save Extracted File"** button.

### 🎡 3. Inspecting the Color Wheel
1. Open the **Color Wheel & Steganalysis** tab.
2. Switch between the 3 views:
   - **🎡 Polar Color Wheels:** Cover Wheel vs Stego Wheel vs Forensic Perturbation Wheel.
   - **📈 360° Hue Distribution:** Spectrum frequency and difference spikes.
   - **🔬 50x Amplified Spatial Map:** Raw difference (human eye) vs 50x boosted heatmap vs Bit-plane 0 noise.
3. Review the forensic dashboard cards (PSNR, MSE, altered pixels, mean $\Delta H$, and mean $\Delta S$).
4. Click **"💾 Export Plot"** to save high-resolution plots for reports or presentations.

---

## 🧪 Running Automated Tests
To run the automated integration test suite:
```bash
python test_gui_integration.py
```
This tests:
- GUI initialization and demo loading
- Vectorized LSB text encoding & decoding
- Vectorized LSB binary file encoding & decoding
- Password encryption & rejection of wrong credentials
- Rendering of all 3 forensic Color Wheel views
