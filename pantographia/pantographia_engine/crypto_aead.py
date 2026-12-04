"""Standard Cryptography for ZKAEDI PANTOGRAPHIA OMEGA v4.5:
- RFC 5869 HKDF-SHA256
- RFC 8439 ChaCha20-Poly1305 AEAD (verified against RFC 8439 Section 2.8.2 & Node OpenSSL)
- RFC 8032 Ed25519 Asymmetric Release Signatures via OpenSSL-backed Node crypto
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import struct
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Tuple


def hkdf_sha256(salt: bytes, ikm: bytes, info: bytes, length: int = 32) -> bytes:
    if length <= 0 or length > 255 * 32:
        raise ValueError("Invalid HKDF output length")
    prk = hmac.new(salt if salt else b"\x00" * 32, ikm, hashlib.sha256).digest()
    okm = bytearray()
    t = b""
    ctr = 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes((ctr,)), hashlib.sha256).digest()
        okm.extend(t)
        ctr += 1
    return bytes(okm[:length])


def _rotl32(v: int, c: int) -> int:
    return ((v << c) | (v >> (32 - c))) & 0xFFFFFFFF


def _quarter_round(s: List[int], a: int, b: int, c: int, d: int) -> None:
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF
    s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF
    s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotl32(s[b] ^ s[c], 7)


def chacha20_block(key32: bytes, counter: int, nonce12: bytes) -> bytes:
    if len(key32) != 32:
        raise ValueError("ChaCha20 key must be exactly 32 bytes")
    if len(nonce12) != 12:
        raise ValueError("ChaCha20 nonce must be exactly 12 bytes")
    st = list(struct.unpack("<4I8I1I3I", b"expand 32-byte k" + key32 + struct.pack("<I", counter) + nonce12))
    w = list(st)
    for _ in range(10):
        _quarter_round(w, 0, 4, 8, 12)
        _quarter_round(w, 1, 5, 9, 13)
        _quarter_round(w, 2, 6, 10, 14)
        _quarter_round(w, 3, 7, 11, 15)
        _quarter_round(w, 0, 5, 10, 15)
        _quarter_round(w, 1, 6, 11, 12)
        _quarter_round(w, 2, 7, 8, 13)
        _quarter_round(w, 3, 4, 9, 14)
    return struct.pack("<16I", *((w[i] + st[i]) & 0xFFFFFFFF for i in range(16)))


def chacha20_xor(key32: bytes, counter: int, nonce12: bytes, data: bytes) -> bytes:
    out = bytearray(data)
    for off in range(0, len(data), 64):
        blk = chacha20_block(key32, counter + (off // 64), nonce12)
        for i in range(min(64, len(data) - off)):
            out[off + i] ^= blk[i]
    return bytes(out)


def poly1305_mac(otk32: bytes, msg: bytes) -> bytes:
    if len(otk32) != 32:
        raise ValueError("Poly1305 one-time key must be 32 bytes")
    r = int.from_bytes(otk32[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(otk32[16:32], "little")
    p = (1 << 130) - 5
    acc = 0
    for i in range(0, len(msg), 16):
        blk = msg[i : i + 16]
        n = int.from_bytes(blk + b"\x01", "little")
        acc = ((acc + n) * r) % p
    return ((acc + s) & ((1 << 128) - 1)).to_bytes(16, "little")


def _pad16(data: bytes) -> bytes:
    rem = len(data) % 16
    return b"" if rem == 0 else (b"\x00" * (16 - rem))


def aead_chacha20_poly1305_encrypt(
    key32: bytes,
    nonce12: bytes,
    plaintext: bytes,
    aad: bytes = b"",
) -> Tuple[bytes, bytes]:
    otk = chacha20_block(key32, 0, nonce12)[:32]
    ct = chacha20_xor(key32, 1, nonce12, plaintext)
    mac_data = aad + _pad16(aad) + ct + _pad16(ct) + struct.pack("<QQ", len(aad), len(ct))
    return ct, poly1305_mac(otk, mac_data)


def aead_chacha20_poly1305_decrypt(
    key32: bytes,
    nonce12: bytes,
    ciphertext: bytes,
    tag16: bytes,
    aad: bytes = b"",
) -> bytes:
    if len(tag16) != 16:
        raise ValueError("Poly1305 AEAD tag must be 16 bytes")
    otk = chacha20_block(key32, 0, nonce12)[:32]
    mac_data = aad + _pad16(aad) + ciphertext + _pad16(ciphertext) + struct.pack("<QQ", len(aad), len(ciphertext))
    expected_tag = poly1305_mac(otk, mac_data)
    if not hmac.compare_digest(expected_tag, tag16):
        raise ValueError("ChaCha20-Poly1305 AEAD authentication tag mismatch")
    return chacha20_xor(key32, 1, nonce12, ciphertext)


def verify_rfc8439_test_vector() -> bool:
    """Verify exact RFC 8439 Section 2.8.2 AEAD test vector."""
    key = bytes.fromhex("808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f")
    nonce = bytes.fromhex("070000004041424344454647")
    aad = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
    pt = (
        b"Ladies and Gentlemen of the class of '99: "
        b"If I could offer you only one tip for the future, sunscreen would be it."
    )
    expected_ct = bytes.fromhex(
        "d31a8d34648e60db7b86afbc53ef7ec2a4aded51296e08fea9e2b5a736ee62d6"
        "3dbea45e8ca9671282fafb69da92728b1a71de0a9e060b2905d6a5b67ecd3b36"
        "92ddbd7f2d778b8c9803aee328091b58fab324e4fad675945585808b4831d7bc"
        "3ff4def08e4b7a9de576d26586cec64b6116"
    )
    expected_tag = bytes.fromhex("1ae10b594f09e26a7e902ecbd0600691")

    ct, tag = aead_chacha20_poly1305_encrypt(key, nonce, pt, aad)
    if ct != expected_ct or tag != expected_tag:
        return False
    dec = aead_chacha20_poly1305_decrypt(key, nonce, ct, tag, aad)
    return dec == pt


def verify_openssl_chacha20_poly1305_parity() -> Dict[str, Any]:
    """Differential check against Node/OpenSSL chacha20-poly1305 implementation."""
    key = bytes.fromhex("00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff")
    nonce = bytes.fromhex("0102030405060708090a0b0c")
    aad = b"pantographia-v4.5-aead-aad"
    pt = b"ZKAEDI-PANTOGRAPHIA-SECRET-VAULT-PARITY"
    ct, tag = aead_chacha20_poly1305_encrypt(key, nonce, pt, aad)

    js = (
        "const c = require('node:crypto');\n"
        f"const k = Buffer.from('{key.hex()}', 'hex');\n"
        f"const n = Buffer.from('{nonce.hex()}', 'hex');\n"
        f"const aad = Buffer.from('{aad.hex()}', 'hex');\n"
        f"const pt = Buffer.from('{pt.hex()}', 'hex');\n"
        "const ci = c.createCipheriv('chacha20-poly1305', k, n, { authTagLength: 16 });\n"
        "ci.setAAD(aad);\n"
        "const ct = Buffer.concat([ci.update(pt), ci.final()]);\n"
        "const tag = ci.getAuthTag();\n"
        "console.log(JSON.stringify({ ct_hex: ct.toString('hex'), tag_hex: tag.toString('hex') }));\n"
    )
    proc = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=10)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"verified": False, "error": proc.stderr.strip()}
    ossl = json.loads(proc.stdout.strip())
    match = (ossl.get("ct_hex") == ct.hex()) and (ossl.get("tag_hex") == tag.hex())
    return {"verified": match, "ct_match": ossl.get("ct_hex") == ct.hex(), "tag_match": ossl.get("tag_hex") == tag.hex()}


# ---------------------------------------------------------------------------
# Asymmetric Ed25519 Authority (Private key kept strictly outside release dir)
# ---------------------------------------------------------------------------

def ensure_ed25519_keypair(private_key_path: Path, public_key_path: Path) -> str:
    """Ensure persistent Ed25519 authority keypair exists; return public key SHA-256 fingerprint."""
    private_key_path.parent.mkdir(parents=True, exist_ok=True)
    public_key_path.parent.mkdir(parents=True, exist_ok=True)
    if not private_key_path.exists():
        js = (
            "const fs = require('node:fs'), c = require('node:crypto');\n"
            "const { publicKey, privateKey } = c.generateKeyPairSync('ed25519');\n"
            "fs.writeFileSync(process.argv[1], privateKey.export({ type: 'pkcs8', format: 'pem' }), 'utf8');\n"
            "fs.writeFileSync(process.argv[2], publicKey.export({ type: 'spki', format: 'pem' }), 'utf8');\n"
        )
        proc = subprocess.run(["node", "-e", js, str(private_key_path), str(public_key_path)], capture_output=True, text=True, timeout=10)
        if proc.returncode != 0:
            raise RuntimeError(f"Ed25519 keygen failed: {proc.stderr}")
    elif not public_key_path.exists():
        js = (
            "const fs = require('node:fs'), c = require('node:crypto');\n"
            "const priv = c.createPrivateKey(fs.readFileSync(process.argv[1], 'utf8'));\n"
            "const pub = c.createPublicKey(priv);\n"
            "fs.writeFileSync(process.argv[2], pub.export({ type: 'spki', format: 'pem' }), 'utf8');\n"
        )
        proc = subprocess.run(["node", "-e", js, str(private_key_path), str(public_key_path)], capture_output=True, text=True, timeout=10)
        if proc.returncode != 0:
            raise RuntimeError(f"Ed25519 pubkey export failed: {proc.stderr}")

    pub_bytes = public_key_path.read_bytes()
    return hashlib.sha256(pub_bytes).hexdigest()[:24]


def sign_ed25519_bytes(private_key_path: Path, message_bytes: bytes) -> str:
    """Sign message_bytes with Ed25519 private key PEM; return base64 signature."""
    msg_b64 = base64.b64encode(message_bytes).decode("ascii")
    js = (
        "const fs = require('node:fs'), c = require('node:crypto');\n"
        "const priv = c.createPrivateKey(fs.readFileSync(process.argv[1], 'utf8'));\n"
        "const msg = Buffer.from(process.argv[2], 'base64');\n"
        "const sig = c.sign(null, msg, priv);\n"
        "console.log(sig.toString('base64'));\n"
    )
    proc = subprocess.run(["node", "-e", js, str(private_key_path), msg_b64], capture_output=True, text=True, timeout=10)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"Ed25519 signing failed: {proc.stderr}")
    return proc.stdout.strip()


def verify_ed25519_signature(public_key_path: Path, message_bytes: bytes, signature_b64: str) -> bool:
    """Verify Ed25519 signature using ONLY the published SPKI public key PEM."""
    if not public_key_path.exists() or not signature_b64:
        return False
    msg_b64 = base64.b64encode(message_bytes).decode("ascii")
    js = (
        "const fs = require('node:fs'), c = require('node:crypto');\n"
        "try {\n"
        "  const pub = c.createPublicKey(fs.readFileSync(process.argv[1], 'utf8'));\n"
        "  const msg = Buffer.from(process.argv[2], 'base64');\n"
        "  const sig = Buffer.from(process.argv[3], 'base64');\n"
        "  const ok = c.verify(null, msg, pub, sig);\n"
        "  console.log(ok ? 'VALID' : 'INVALID');\n"
        "} catch (e) { console.log('INVALID'); }\n"
    )
    proc = subprocess.run(
        ["node", "-e", js, str(public_key_path), msg_b64, signature_b64.strip()],
        capture_output=True, text=True, timeout=10,
    )
    return proc.returncode == 0 and proc.stdout.strip() == "VALID"
