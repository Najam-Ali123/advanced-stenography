import os
import sys
import customtkinter as ctk
from gui import SteganographyApp

def run():
    print("1. Creating app instance...", flush=True)
    app = SteganographyApp()
    app.update()
    print("2. App created and updated.", flush=True)

    print("3. Loading demo sample...", flush=True)
    app._load_demo_sample()
    app.update()
    assert app.cover_image is not None
    print("4. Cover image loaded successfully.", flush=True)

    print("5. Executing stego encoding...", flush=True)
    app._execute_encoding()
    app.update()
    assert app.stego_image is not None
    assert app.current_metrics is not None
    print(f"6. Encoding done! PSNR={app.current_metrics['psnr']:.2f} dB, Changed={app.current_metrics['changed_pixels']}", flush=True)

    print("7. Testing analysis plot view changes...", flush=True)
    views = [
        "🎡 Polar Color Wheels",
        "📈 360° Hue Distribution",
        "🔬 50x Amplified Spatial Map"
    ]
    for v in views:
        app._on_analysis_view_change(v)
        app.update()
        safe_v = v.encode("ascii", "replace").decode("ascii")
        print(f"   -> Rendered view: {safe_v}", flush=True)

    print("8. Testing text extraction...", flush=True)
    app._use_last_encoded()
    app._execute_extraction()
    app.update()
    assert app.extracted_result is not None
    assert "CLASSIFIED" in app.extracted_result["text"]
    print("9. Extracted text verified successfully!", flush=True)

    print("9b. Testing File Steganography (Binary File Embed & Extract)...", flush=True)
    test_bin_file = os.path.join("sample_data", "test_binary.bin")
    dummy_bytes = b"BINARY_MAGIC_DATA_12345\x00\xFF\xAA\x55" * 10
    with open(test_bin_file, "wb") as f:
        f.write(dummy_bytes)

    app.seg_payload.set("📁 Secret File (Any Format)")
    app._on_payload_type_change("📁 Secret File (Any Format)")
    app.secret_file_path = test_bin_file
    app._update_payload_stats()
    app._execute_encoding()
    app.update()

    # Extract binary file
    app._use_last_encoded()
    app._execute_extraction()
    app.update()
    assert app.extracted_result is not None
    assert app.extracted_result["type"] == "file"
    assert app.extracted_result["data"] == dummy_bytes
    print("9c. Binary file steganography verified byte-for-byte!", flush=True)

    print("10. Destroying app...", flush=True)
    app.destroy()
    print("11. SUCCESS! All integration tests passed without issues.", flush=True)

if __name__ == "__main__":
    run()
