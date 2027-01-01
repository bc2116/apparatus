"""Read the RFC 3161 token on this PE installer using objdump and OpenSSL.

This check compares the timestamp imprint to the embedded signature.
The Windows verification job establishes trust in Authenticode.
"""
from datetime import datetime, timezone
import re
import subprocess

from observe import check, sha


def openssl(data, *args):
    proc = subprocess.run(["openssl", *args], input=data, capture_output=True, timeout=30)
    check(proc.returncode == 0, "OpenSSL could not inspect timestamp metadata")
    return proc.stdout.decode("utf-8", errors="replace")


def inspect_timestamp(exe, expected):
    check(not exe.is_symlink() and exe.name == "apparatus-installer.exe", "file selection")
    data = exe.read_bytes()
    check(sha(data) == expected, "signed executable identity")
    details = subprocess.check_output(["objdump", "-p", exe], text=True, timeout=30)
    location = re.search(r"(?m)^\s*Entry 4\s+([\da-fA-F]+)\s+([\da-fA-F]+)\s+Security Directory", details)
    check(location, "PE certificate location")
    start, size = [int(value, 16) for value in location.groups()]
    check(start > 0 and 8 < size <= 2_000_000 and start + size == len(data), "certificate table")
    header = data[start:start + 8]
    length = int.from_bytes(header[:4], "little")
    check(header[4:] == b"\0\x02\x02\0" and 8 < length <= size < length + 8, "PKCS signed data")
    blob = data[start + 8:start + length]
    rows = openssl(blob, "asn1parse", "-inform", "DER").splitlines()
    # One signer, followed by one Microsoft RFC 3161 unsigned attribute.
    tag, = (i for i, row in enumerate(rows) if row.rstrip().endswith(":1.3.6.1.4.1.311.3.3.1"))
    check(tag >= 3 and tag + 2 < len(rows) and "cons: SET" in rows[tag + 1], "timestamp attribute")

    def field(row, depth, kind, content_only):
        m = re.match(r"^\s*(\d+):d=(\d+)\s+hl=\s*(\d+)\s+l=\s*(\d+)\s+", row)
        check(m and kind in row, "expected signature structure")
        pos, level, header, size = map(int, m.groups())
        end = pos + header + size
        check(level == depth and pos >= 0 and end <= len(blob) and size > 0, "field bounds")
        return blob[pos + (header if content_only else 0):end]

    signature = field(rows[tag - 3], 5, "prim: OCTET STRING", True)
    token = field(rows[tag + 2], 8, "cons: SEQUENCE", False)
    report = openssl(token, "ts", "-reply", "-token_in", "-text", "-in", "/dev/stdin")
    check("Status: Granted." in report and "Hash Algorithm: sha256" in report, "timestamp status")
    pieces = re.findall(r"(?m)^\s*[\da-f]{4} - ([\da-f -]{47})", report)
    imprint = "".join(pieces).replace("-", "").replace(" ", "")
    check(imprint == sha(signature), "timestamp does not match signature")
    stamp = re.search(r"(?m)^Time stamp:\s+(.+) GMT$", report)
    check(stamp, "missing timestamp")
    fmt = "%b %d %H:%M:%S" + (".%f" if "." in stamp[1] else "") + " %Y"
    observed = datetime.strptime(stamp[1], fmt).replace(tzinfo=timezone.utc)
    check(sha(exe.read_bytes()) == expected, "executable changed during inspection")
    return {"exe_sha256": expected, "signature_sha256": sha(signature), "token_sha256": sha(token),
            "sha256_imprint": imprint, "timestamp_utc": observed.isoformat(),
            "openssl": openssl(b"", "version").strip().split("  ")[0]}
