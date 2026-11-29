"""
StegoEngine - Robust Least Significant Bit (LSB) Steganography Engine.
Supports hiding both plain text messages and arbitrary binary files,
with optional password-based encryption, zlib compression, and CRC32 integrity verification.
"""

import os
import zlib
import struct
import hashlib
import hmac
import numpy as np
from PIL import Image

# Magic signature to verify stego container
MAGIC_HEADER = b"STG1"
TYPE_TEXT = 1
TYPE_FILE = 2

MAC_TAG_SIZE = 32  # bytes, HMAC-SHA256 digest size


def _derive_master_key(password: str, salt: bytes) -> bytes:
    """PBKDF2-HMAC-SHA256: turns the password into a single strong 32-byte key."""
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations=10000, dklen=32)


def _derive_subkeys(master_key: bytes) -> tuple:
    """
    Key separation: derive two INDEPENDENT keys from the one master key, one for
    encryption and one for authentication (HMAC), instead of using the same key
    material for both. This is standard practice — reusing one key across two
    different cryptographic primitives can leak information between them.
    Each sub-key is itself just an HMAC of the master key with a distinct label,
    so recovering one sub-key doesn't help recover the other.
    """
    enc_key = hmac.new(master_key, b"stego-encryption-key", hashlib.sha256).digest()
    mac_key = hmac.new(master_key, b"stego-integrity-key", hashlib.sha256).digest()
    return enc_key, mac_key


def _expand_keystream(key: bytes, length: int) -> bytes:
    """Stretch a fixed-size key into a keystream of any length using SHA-256 in counter mode."""
    stream = bytearray()
    counter = 0
    while len(stream) < length:
        block = hashlib.sha256(key + struct.pack(">I", counter)).digest()
        stream.extend(block)
        counter += 1
    return bytes(stream[:length])


def _xor_cipher(data: bytes, keystream: bytes) -> bytes:
    """XOR data with keystream."""
    return bytes(a ^ b for a, b in zip(data, keystream))


def calculate_capacity(width: int, height: int, channels: int = 3, bits_per_channel: int = 1) -> dict:
    """
    Calculate maximum storage capacity of an image in bits and bytes.
    Standard 1-bit LSB allows 1 bit per color channel per pixel.
    """
    total_bits = width * height * channels * bits_per_channel
    total_bytes = total_bits // 8
    # Estimate header overhead: fixed fields (24) + salt (16) + filename-len (2)
    # + HMAC tag (32) + a margin for the filename itself = ~96-128 bytes worst case
    usable_bytes = max(0, total_bytes - 128)
    return {
        "total_bits": total_bits,
        "total_bytes": total_bytes,
        "usable_bytes": usable_bytes,
        "capacity_kb": usable_bytes / 1024,
        "capacity_mb": usable_bytes / (1024 * 1024),
    }


def embed_data(
    cover_image: Image.Image,
    payload_data: bytes,
    is_file: bool = False,
    filename: str = "",
    password: str = None,
    compress: bool = True
) -> Image.Image:
    """
    Embeds binary payload (text or file) into the cover image using LSB steganography.
    Returns a new PIL Image containing the hidden data.
    """
    # Ensure RGB mode
    if cover_image.mode != "RGB":
        cover_image = cover_image.convert("RGB")
    
    img_array = np.array(cover_image, dtype=np.uint8)
    h, w, c = img_array.shape
    total_channel_bytes = h * w * c
    
    # 1. Compute CRC32 of original payload
    crc = zlib.crc32(payload_data) & 0xFFFFFFFF
    orig_size = len(payload_data)

    # 2. Compress if requested
    compressed_flag = 0
    processed_payload = payload_data
    if compress:
        try:
            compressed = zlib.compress(payload_data, level=9)
            if len(compressed) < len(payload_data):
                processed_payload = compressed
                compressed_flag = 1
        except Exception:
            pass

    # 3. Encrypt if password provided
    encrypted_flag = 0
    salt = b""
    mac_key = None
    if password:
        encrypted_flag = 1
        salt = os.urandom(16)
        master_key = _derive_master_key(password, salt)
        enc_key, mac_key = _derive_subkeys(master_key)
        keystream = _expand_keystream(enc_key, len(processed_payload))
        processed_payload = _xor_cipher(processed_payload, keystream)

    # 4. Generate a random scatter seed. This is independent of the password —
    # it exists purely to spread the payload across pseudorandom pixel
    # positions instead of writing it sequentially from the top-left corner,
    # which is what makes naive LSB tools show up as one tight cluster under
    # steganalysis (see the Forensic Wheel / amplified-diff view).
    rng_seed = struct.unpack(">I", os.urandom(4))[0]

    # 5. Construct Header
    # Format:
    # MAGIC (4 bytes): b"STG1"
    # Type (1 byte): 1 = Text, 2 = File
    # Encrypted Flag (1 byte): 0 or 1
    # Compressed Flag (1 byte): 0 or 1
    # Reserved (1 byte): 0
    # Payload Length (4 bytes, uint32)
    # Original Size (4 bytes, uint32)
    # CRC32 (4 bytes, uint32)
    # Scatter Seed (4 bytes, uint32)
    # Salt (16 bytes if encrypted, otherwise 0 bytes)
    # Filename Len (2 bytes, uint16) + Filename UTF-8 (if file)
    data_type = TYPE_FILE if is_file else TYPE_TEXT
    base_header = bytearray()
    base_header.extend(MAGIC_HEADER)
    base_header.extend(struct.pack(">BBBBIIII",
                                   data_type,
                                   encrypted_flag,
                                   compressed_flag,
                                   0,
                                   len(processed_payload),
                                   orig_size,
                                   crc,
                                   rng_seed))
    if encrypted_flag:
        base_header.extend(salt)
    
    if is_file:
        fn_bytes = filename.encode("utf-8")
        base_header.extend(struct.pack(">H", len(fn_bytes)))
        base_header.extend(fn_bytes)
    else:
        base_header.extend(struct.pack(">H", 0))

    # 6. HMAC-SHA256 integrity tag (password-protected case only — without a
    # password there's no secret to key an HMAC with, so only CRC32 applies).
    # Computed over EVERYTHING that came before it (header) plus the
    # ciphertext, using the separate mac_key — never the encryption key.
    # This is "verify-then-decrypt": the tag is checked on extraction BEFORE
    # any attempt to decrypt or decompress, so tampered/garbage data never
    # reaches those steps at all.
    if encrypted_flag:
        mac_tag = hmac.new(mac_key, bytes(base_header) + processed_payload, hashlib.sha256).digest()
        base_header.extend(mac_tag)

    header_bytes = bytes(base_header)
    header_bits = np.unpackbits(np.frombuffer(header_bytes, dtype=np.uint8))
    payload_bits = np.unpackbits(np.frombuffer(processed_payload, dtype=np.uint8))

    header_bit_count = len(header_bits)
    payload_bit_count = len(payload_bits)
    required_bits = header_bit_count + payload_bit_count

    if required_bits > total_channel_bytes:
        raise ValueError(
            f"Payload is too large for this image! "
            f"Image can store up to {total_channel_bytes // 8:,} bytes, "
            f"but payload package requires {(required_bits + 7) // 8:,} bytes."
        )

    # Flatten image array
    flat_img = img_array.reshape(-1)

    # The header is always written sequentially in the first N slots, so a
    # reader can locate and parse it (magic, flags, seed, length) without
    # already knowing the scatter pattern.
    flat_img[:header_bit_count] = (flat_img[:header_bit_count] & 0xFE) | header_bits

    # The payload itself is scattered across a pseudorandom sample of the
    # remaining pixel slots, seeded by rng_seed. Same seed + same arguments
    # always reproduces the same scatter positions on extraction.
    # Using choice(..., replace=False) instead of a full permutation keeps
    # memory proportional to the payload size, not the whole image — a full
    # permutation of a 32-megapixel image's index space alone costs ~700+ MB
    # before a single payload bit is even written.
    remaining_count = total_channel_bytes - header_bit_count
    rng = np.random.default_rng(rng_seed)
    chosen = rng.choice(remaining_count, size=payload_bit_count, replace=False)
    target_offsets = header_bit_count + chosen

    flat_img[target_offsets] = (flat_img[target_offsets] & 0xFE) | payload_bits

    # Reshape back to original dimensions
    stego_array = flat_img.reshape((h, w, c))
    return Image.fromarray(stego_array, mode="RGB")


def extract_data(stego_image: Image.Image, password: str = None) -> dict:
    """
    Extracts hidden data from a stego image.
    Returns a dict with:
      - 'type': 'text' or 'file'
      - 'data': bytes or str
      - 'filename': str (if file)
      - 'size': int
      - 'crc_valid': bool
      - 'compressed': bool
      - 'encrypted': bool
    """
    if stego_image.mode != "RGB":
        stego_image = stego_image.convert("RGB")
        
    img_array = np.array(stego_image, dtype=np.uint8)
    flat_img = img_array.reshape(-1)

    def _ensure_header_bytes(buf: bytes, need_total_bytes: int) -> bytes:
        """Re-reads a larger prefix of the sequential header region if the
        current buffer doesn't yet cover need_total_bytes. Header fields are
        always written sequentially from the start, so this is always safe."""
        if len(buf) >= need_total_bytes:
            return buf
        needed_bits = need_total_bytes * 8
        bits = flat_img[:needed_bits] & 1
        return np.packbits(bits).tobytes()

    # 1. Read a generous header probe (128 bytes) to parse the fixed header.
    # Grown dynamically below for unusually long filenames or if encryption
    # pushes the header past this initial guess.
    min_bits = 128 * 8
    if len(flat_img) < min_bits:
        raise ValueError("Image is too small to contain a valid stego container.")
        
    initial_bits = flat_img[:min_bits] & 1
    initial_bytes = np.packbits(initial_bits).tobytes()
    
    # Check Magic Header
    if not initial_bytes.startswith(MAGIC_HEADER):
        raise ValueError("No hidden steganography data found in this image (missing signature).")
    
    # Unpack fixed header fields
    # MAGIC(4) + TYPE(1) + ENC(1) + COMP(1) + RSV(1) + PAYLOAD_LEN(4) + ORIG_SIZE(4) + CRC(4) + SCATTER_SEED(4)
    # Total fixed prefix = 4 + 1 + 1 + 1 + 1 + 4 + 4 + 4 + 4 = 24 bytes
    fixed_hdr_fmt = ">4sBBBBIIII"
    fixed_hdr_size = struct.calcsize(fixed_hdr_fmt)
    magic, data_type, encrypted_flag, compressed_flag, rsv, payload_len, orig_size, crc, rng_seed = struct.unpack(
        fixed_hdr_fmt, initial_bytes[:fixed_hdr_size]
    )
    
    offset = fixed_hdr_size
    salt = b""
    if encrypted_flag:
        salt = initial_bytes[offset:offset+16]
        offset += 16
        if not password:
            raise PermissionError("This hidden content is password protected. Please enter the password.")
            
    # Read filename length
    fn_len = struct.unpack(">H", initial_bytes[offset:offset+2])[0]
    offset += 2
    
    filename = ""
    if data_type == TYPE_FILE and fn_len > 0:
        initial_bytes = _ensure_header_bytes(initial_bytes, offset + fn_len)
        filename = initial_bytes[offset:offset+fn_len].decode("utf-8", errors="replace")
        offset += fn_len

    # Everything up to here (magic + fixed fields + salt + filename info) is
    # exactly what embed_data hashed into the MAC tag — capture it now,
    # before reading the tag itself.
    header_before_mac_bytes_count = offset
    initial_bytes = _ensure_header_bytes(initial_bytes, offset)
    header_without_mac_bytes = initial_bytes[:header_before_mac_bytes_count]

    mac_tag = b""
    if encrypted_flag:
        initial_bytes = _ensure_header_bytes(initial_bytes, offset + MAC_TAG_SIZE)
        mac_tag = initial_bytes[offset:offset + MAC_TAG_SIZE]
        offset += MAC_TAG_SIZE

    total_header_bytes = offset
    header_bit_count = total_header_bytes * 8
    payload_bit_count = payload_len * 8
    total_channel_bytes = len(flat_img)

    if header_bit_count + payload_bit_count > total_channel_bytes:
        raise ValueError("Image file corrupted or truncated: payload length exceeds image size.")

    # Rebuild the exact same pseudorandom scatter positions used at embed
    # time (same seed + same arguments = same sample), then pull the
    # payload bits back from those positions.
    remaining_count = total_channel_bytes - header_bit_count
    rng = np.random.default_rng(rng_seed)
    chosen = rng.choice(remaining_count, size=payload_bit_count, replace=False)
    target_offsets = header_bit_count + chosen

    all_bits = flat_img[target_offsets] & 1
    raw_payload = np.packbits(all_bits).tobytes()

    # Decrypt if encrypted — but verify integrity FIRST ("verify-then-decrypt").
    # The HMAC tag is checked against the header + ciphertext before we ever
    # attempt to decrypt or decompress: a wrong password or any tampering is
    # caught here immediately, instead of producing garbage that gets fed
    # into zlib.decompress() (which is both a worse error experience and,
    # in general, bad practice — never decompress unauthenticated data).
    if encrypted_flag:
        master_key = _derive_master_key(password, salt)
        enc_key, mac_key = _derive_subkeys(master_key)

        expected_mac = hmac.new(mac_key, header_without_mac_bytes + raw_payload, hashlib.sha256).digest()
        if not hmac.compare_digest(expected_mac, mac_tag):
            raise PermissionError(
                "Integrity check failed: wrong password, or the hidden data has been tampered with."
            )

        keystream = _expand_keystream(enc_key, len(raw_payload))
        raw_payload = _xor_cipher(raw_payload, keystream)
        
    # Decompress if compressed
    if compressed_flag:
        try:
            raw_payload = zlib.decompress(raw_payload)
        except Exception as e:
            if encrypted_flag:
                raise PermissionError("Incorrect password or corrupted steganography data.")
            raise ValueError(f"Decompression failed: {e}")
            
    # Verify CRC32
    actual_crc = zlib.crc32(raw_payload) & 0xFFFFFFFF
    crc_matches = (actual_crc == crc)
    
    if encrypted_flag and not crc_matches:
        raise PermissionError("Incorrect password (CRC check failed).")
        
    result = {
        "type": "file" if data_type == TYPE_FILE else "text",
        "data": raw_payload,
        "filename": filename if data_type == TYPE_FILE else "",
        "size": len(raw_payload),
        "crc_valid": crc_matches,
        "compressed": bool(compressed_flag),
        "encrypted": bool(encrypted_flag),
        # True only when a password was used AND the HMAC tag matched —
        # genuine cryptographic proof the data wasn't tampered with.
        # None when no password was used (CRC32 is the only check then).
        "integrity_verified": True if encrypted_flag else None,
    }
    
    if data_type == TYPE_TEXT:
        try:
            result["text"] = raw_payload.decode("utf-8")
        except UnicodeDecodeError:
            result["text"] = raw_payload.decode("utf-8", errors="replace")
            
    return result
