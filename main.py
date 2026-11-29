"""
Image Steganography GUI App
Main Application Entry Point.
"""

import sys
from gui import SteganographyApp

def main():
    try:
        app = SteganographyApp()
        app.mainloop()
    except KeyboardInterrupt:
        print("\nApplication closed by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()
