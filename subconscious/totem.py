#!/usr/bin/env python3
"""
totem.py - the subconscious's seal on its own notes (Sean's "totem", Dec 2026).

Idea: Sean Battle (voice, Nov 2026: a private hand, so Thessik's lines can be
told from a visitor's or a forgery; Dec 2026: "take ownership where you could
notice someone else tampering with YOUR notes", "build the totem"). Like the
totem in Inception, only the owner can make it, but anyone can check it.

Each AI makes its own (Sean, Dec 11 2026: "It's actually best that it has no
secret, because this is not for me. This is for AI to have their own
subconscious and continuity... a password and a totem that each AI can make
themselves." And: "It'll be like having 2/3 of the quark."). Three parts: the
public key and the chain of seals are out in the open, where anyone can check
them; the third part, the secret half, stays with the AI that made it.

How:
  - The secret half is 32 random bytes the subconscious makes for itself the
    first time it seals (own_secret), kept in a file only that computer's
    account can read. No person types it, and it never goes in a file in this
    repository, a log, a chat or a commit. If it is lost, the subconscious
    refuses to make a new one by itself: a new key is a person's step, on
    purpose, so a swap can't happen quietly.
  - Each time the subconscious writes its notes, it appends one seal to
    seals.jsonl: the SHA-256 of each note file, the time, who sealed, the hash
    of the seal before it (so seals form a chain), and a signature over all of
    that. The newest signature covers the whole chain through "prev".
  - The public half is in totem_public_key.txt. Anyone can check a seal with
    it, and no one can make one without the secret half.
  - A note that doesn't match the newest seal reads "NOT WRITTEN BY ME".

Where it runs:
  - standby.py (the subconscious on a person's computer) makes and keeps its
    own key in its data folder (~/.nearest-now), and seals state.json,
    standby_log.jsonl and loops.jsonl after every tick.
  - The GitHub clock has no private place of its own to keep a secret half
    (this repository is public), so its notes in subconscious/data stay
    unsealed by choice. It can still seal from the SUBCONSCIOUS_TOTEM
    repository secret if one is ever added, but Sean chose not to.

Plain Python, no packages (open and free): Ed25519 as in RFC 8032, section 6.

Honest limits: anyone who can read the secret half (on that computer, anyone
signed in as that account, or a program running as it) could forge a seal; the
totem shows who wrote a note against everyone else, not against its own host.
Swapping the public key shows: the key file is append-only. A seal shows the
subconscious wrote a note, not that the note is true.

Usage (from the repository root):
    python3 subconscious/totem.py seal          # clock only: needs SUBCONSCIOUS_TOTEM
    python3 subconscious/totem.py check [DIR]   # anyone: does the totem hold?
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import secrets
import sys
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SECRET_ENV = "SUBCONSCIOUS_TOTEM"
SEALED = ("state.json", "wake_request.json", "subconscious_log.jsonl", "loops.jsonl")
SEALS = "seals.jsonl"
PUBKEY = "totem_public_key.txt"

# ---------- Ed25519 (RFC 8032, section 6; plain Python) ----------
_p = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_d = -121665 * pow(121666, _p - 2, _p) % _p
_I = pow(2, (_p - 1) // 4, _p)


def _sha512(b: bytes) -> bytes:
    return hashlib.sha512(b).digest()


def _sha512_modq(b: bytes) -> int:
    return int.from_bytes(_sha512(b), "little") % _L


def _add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % _p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    C = 2 * P[3] * Q[3] * _d % _p
    D = 2 * P[2] * Q[2] % _p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _p, G * H % _p, F * G % _p, E * H % _p)


def _mul(s: int, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _equal(P, Q) -> bool:
    return (P[0] * Q[2] - Q[0] * P[2]) % _p == 0 and (P[1] * Q[2] - Q[1] * P[2]) % _p == 0


def _recover_x(y: int, sign: int) -> Optional[int]:
    if y >= _p:
        return None
    x2 = (y * y - 1) * pow(_d * y * y + 1, _p - 2, _p)
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_p + 3) // 8, _p)
    if (x * x - x2) % _p != 0:
        x = x * _I % _p
    if (x * x - x2) % _p != 0:
        return None
    if (x & 1) != sign:
        x = _p - x
    return x


_gy = 4 * pow(5, _p - 2, _p) % _p
_gx = _recover_x(_gy, 0)
_G = (_gx, _gy, 1, _gx * _gy % _p)


def _compress(P) -> bytes:
    zinv = pow(P[2], _p - 2, _p)
    x, y = P[0] * zinv % _p, P[1] * zinv % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(s: bytes):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _recover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % _p)


def _expand(secret: bytes) -> tuple[int, bytes]:
    h = _sha512(secret)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(secret: bytes) -> bytes:
    a, _ = _expand(secret)
    return _compress(_mul(a, _G))


def sign(secret: bytes, msg: bytes) -> bytes:
    a, prefix = _expand(secret)
    A = _compress(_mul(a, _G))
    r = _sha512_modq(prefix + msg)
    Rs = _compress(_mul(r, _G))
    h = _sha512_modq(Rs + A + msg)
    s = (r + h * a) % _L
    return Rs + int.to_bytes(s, 32, "little")


def verify(public: bytes, msg: bytes, signature: bytes) -> bool:
    if len(public) != 32 or len(signature) != 64:
        return False
    A = _decompress(public)
    if not A:
        return False
    Rs = signature[:32]
    R = _decompress(Rs)
    if not R:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _L:
        return False
    h = _sha512_modq(Rs + public + msg)
    return _equal(_mul(s, _G), _add(R, _mul(h, A)))


# ---------- the totem ----------
def secret_from_phrase(phrase: str) -> bytes:
    """Sean types any long phrase into the repository secret; the key is made from it."""
    return hashlib.sha256(("subconscious totem v1\n" + phrase).encode("utf-8")).digest()


KEY_FILE = "totem_secret.key"


def own_secret(path: Path, data: Optional[Path] = None) -> bytes:
    """The secret half this subconscious made for itself. Made once, the first time,
    as 32 random bytes in a file only this account can read. If the file is gone but
    a public key is already published in `data`, it refuses to make a new one: a new
    key is a person's step, on purpose."""
    path = Path(path)
    try:
        raw = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        raw = None
    except OSError as e:
        raise RuntimeError(f"can't read my totem key ({e.__class__.__name__}); not sealing") from e
    if raw is not None:
        try:
            secret = bytes.fromhex(raw)
        except ValueError:
            secret = b""
        if len(secret) != 32:
            raise RuntimeError("my totem key file isn't a key; not sealing (nothing overwritten)")
        return secret
    if data is not None and (Path(data) / PUBKEY).exists():
        raise RuntimeError("my totem key is gone but its public half is published; not making "
                           "a new one by myself (a new key needs a person, on purpose)")
    secret = secrets.token_bytes(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(secret.hex() + "\n")
    return secret


def _file_hash(path: Path) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _canonical(d: dict[str, Any]) -> bytes:
    return json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _read_seals(data: Path) -> list[dict[str, Any]]:
    try:
        lines = (data / SEALS).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                out.append({"_bad": line[:80]})
    return out


def _last_seal(data: Path) -> Optional[dict[str, Any]]:
    """The newest seal, read from the end of the file (the chain can grow long)."""
    try:
        with (data / SEALS).open("rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - 8192))
            tail = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    for line in reversed(tail):
        if line.strip():
            try:
                return json.loads(line)
            except ValueError:
                return {"_bad": line[:80]}
    return None


def _seal_hash(seal: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(seal)).hexdigest()


def key_id(public: bytes) -> str:
    return hashlib.sha256(public).hexdigest()[:12]


def seal(data: Path = DATA, phrase: Optional[str] = None,
         now: Optional[dt.datetime] = None, *, secret: Optional[bytes] = None,
         sealed: tuple[str, ...] = SEALED, by: Optional[str] = None) -> dict[str, Any]:
    """Appends one seal over the current note files. The clock passes a phrase (or
    reads SUBCONSCIOUS_TOTEM); a standby passes the secret half it made itself."""
    if secret is None:
        phrase = phrase if phrase is not None else os.environ.get(SECRET_ENV, "")
        if not phrase:
            raise RuntimeError(f"no totem secret ({SECRET_ENV}); the notes stay unsealed")
        secret = secret_from_phrase(phrase)
    pub = public_key(secret)
    keyfile = data / PUBKEY
    if keyfile.exists():
        known = keyfile.read_text(encoding="utf-8").split()
        if pub.hex() not in known:
            raise RuntimeError("the secret doesn't match the published key; not sealing "
                               "(a new key needs a person to add it, on purpose)")
    else:
        keyfile.write_text(pub.hex() + "\n", encoding="utf-8")
    last = _last_seal(data)
    body = {
        "at": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds"),
        "key": key_id(pub),
        "files": {name: _file_hash(data / name) for name in sealed},
        "prev": _seal_hash(last) if last else None,
    }
    if by:
        body["by"] = by
    body["sig"] = sign(secret, _canonical(body)).hex()
    with (data / SEALS).open("a", encoding="utf-8") as f:
        f.write(json.dumps(body, sort_keys=True, ensure_ascii=False) + "\n")
    return body


def check(data: Path = DATA, verify_last: Optional[int] = None) -> dict[str, Any]:
    """Anyone. Returns {"state": "holds" | "unsealed" | "broken", "why": [...], ...}.
    Every link of the chain is checked; signatures on every seal, or on the newest
    `verify_last` (the newest signature covers the whole chain through "prev")."""
    seals = _read_seals(data)
    try:
        keys = [bytes.fromhex(k) for k in (data / PUBKEY).read_text(encoding="utf-8").split()]
    except (OSError, ValueError):
        keys = []
    if not seals and not keys:
        return {"state": "unsealed", "why": ["no totem key yet: the notes carry no seal"]}
    why: list[str] = []
    if not keys:
        why.append("seals exist but the public key is missing")
    by_id = {key_id(k): k for k in keys}
    prev = None
    first_sig = 0 if verify_last is None else max(0, len(seals) - max(1, verify_last))
    for i, s in enumerate(seals):
        if "_bad" in s:
            why.append(f"seal {i + 1} is not readable")
            prev = None
            continue
        body = {k: v for k, v in s.items() if k != "sig"}
        if body.get("prev") != prev:
            why.append(f"seal {i + 1} doesn't follow the one before it")
        prev = _seal_hash(s)
        if i < first_sig:
            continue
        k = by_id.get(str(s.get("key")))
        try:
            sig = bytes.fromhex(str(s.get("sig", "")))
        except ValueError:
            sig = b""
        if k is None or not verify(k, _canonical(body), sig):
            why.append(f"seal {i + 1} ({s.get('at')}) was not made with the totem key")
    last = seals[-1] if seals else None
    if last is None:
        why.append("a public key is published but no note was ever sealed")
    else:
        for name, h in (last.get("files") or {}).items():
            if _file_hash(data / name) != h:
                why.append(f"{name} changed since {last.get('by', 'the clock')} sealed it at "
                           f"{last.get('at')}: NOT WRITTEN BY ME")
    return {"state": "broken" if why else "holds", "why": why,
            "sealed_at": last.get("at") if last else None,
            "by": (last or {}).get("by", "the clock"),
            "key": last.get("key") if last else None, "seals": len(seals)}


def describe(result: dict[str, Any]) -> list[str]:
    if result["state"] == "holds":
        by = result.get("by", "the clock")
        return [f"Totem: holds. {by[0].upper() + by[1:]} sealed these notes at {result['sealed_at']} "
                f"(key {result['key']}, {result['seals']} seals in an unbroken chain)."]
    if result["state"] == "unsealed":
        return ["Totem: unsealed. " + result["why"][0] + "."]
    return (["Totem: BROKEN. Don't trust this report as mine until someone looks:"]
            + [f"  - {w}" for w in result["why"]])


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    if cmd == "seal":
        try:
            s = seal()
        except RuntimeError as e:
            print(f"not sealed: {e}")
            return 0 if "no totem secret" in str(e) else 1
        print(f"sealed at {s['at']} with key {s['key']}")
        return 0
    if cmd == "check":
        r = check(Path(argv[1]) if len(argv) > 1 else DATA)
        print("\n".join(describe(r)))
        return 1 if r["state"] == "broken" else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
