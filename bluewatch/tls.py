"""HTTPS for the dashboard (Config > Security > HTTPS).

Modes:
- ``off``          plain HTTP only (the default)
- ``self-signed``  BlueWatch makes its own certificate for this host's name
                   and addresses; browsers warn until it is trusted (the
                   certificate can be downloaded and added to the device)
- ``own``          a certificate and key the operator pastes in, e.g. from
                   Let's Encrypt (DNS-01 with an own domain) or ``tailscale cert``

HTTPS runs on its own port (8443 by default) beside the plain HTTP port, so
nothing that already talks to port 8080 (the CYD display, ears, Home
Assistant) breaks. Browsers only allow desktop notifications (the drone
warning) on HTTPS.
"""

from __future__ import annotations

import datetime as dt
import ipaddress
import socket
import ssl
from pathlib import Path
from typing import Optional

from .config import DATA_DIR

TLS_DIR = DATA_DIR / "tls"
SELF_CERT, SELF_KEY = TLS_DIR / "selfsigned.crt", TLS_DIR / "selfsigned.key"
OWN_CERT, OWN_KEY = TLS_DIR / "own.crt", TLS_DIR / "own.key"
DEFAULT_PORT = 8443


def _local_addresses() -> list[str]:
    out = {"127.0.0.1"}
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))   # no packet is sent; picks the outgoing address
        out.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return sorted(out)


def make_self_signed(days: int = 825) -> tuple[Path, Path]:
    """A new EC P-256 certificate for this host's name and addresses."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    TLS_DIR.mkdir(parents=True, exist_ok=True)
    key = ec.generate_private_key(ec.SECP256R1())
    host = socket.gethostname() or "bluewatch"
    names: list = [x509.DNSName(host), x509.DNSName(host + ".local"), x509.DNSName("localhost")]
    names += [x509.IPAddress(ipaddress.ip_address(a)) for a in _local_addresses()]
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f"BlueWatch {host}")])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(minutes=5)).not_valid_after(now + dt.timedelta(days=days))
            .add_extension(x509.SubjectAlternativeName(names), critical=False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .sign(key, hashes.SHA256()))
    SELF_KEY.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    SELF_KEY.chmod(0o600)
    SELF_CERT.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return SELF_CERT, SELF_KEY


def save_own(cert_pem: str, key_pem: str) -> None:
    """Check that the pair loads, then store it."""
    TLS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_c, tmp_k = TLS_DIR / "check.crt", TLS_DIR / "check.key"
    tmp_c.write_text(cert_pem)
    tmp_k.write_text(key_pem)
    tmp_k.chmod(0o600)
    try:
        ssl.create_default_context(ssl.Purpose.CLIENT_AUTH).load_cert_chain(tmp_c, tmp_k)
    except (ssl.SSLError, OSError) as e:
        tmp_c.unlink(missing_ok=True)
        tmp_k.unlink(missing_ok=True)
        raise ValueError(f"The certificate and key do not load together: {e}") from e
    tmp_c.replace(OWN_CERT)
    tmp_k.replace(OWN_KEY)


def files_for(mode: str) -> Optional[tuple[Path, Path]]:
    if mode == "self-signed":
        if not (SELF_CERT.exists() and SELF_KEY.exists()):
            make_self_signed()
        return SELF_CERT, SELF_KEY
    if mode == "own" and OWN_CERT.exists() and OWN_KEY.exists():
        return OWN_CERT, OWN_KEY
    return None


def context_for(mode: str) -> Optional[ssl.SSLContext]:
    files = files_for(mode)
    if not files:
        return None
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ctx.load_cert_chain(*files)
    return ctx


def describe(mode: str) -> dict:
    """Subject, names and expiry of the certificate in use."""
    files = None
    if mode == "self-signed" and SELF_CERT.exists():
        files = SELF_CERT
    elif mode == "own" and OWN_CERT.exists():
        files = OWN_CERT
    if not files:
        return {}
    from cryptography import x509
    cert = x509.load_pem_x509_certificate(files.read_bytes())
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        names = [str(n.value) for n in san]
    except x509.ExtensionNotFound:
        names = []
    expires = getattr(cert, "not_valid_after_utc", None)   # cryptography 42+
    if expires is None:
        expires = cert.not_valid_after.replace(tzinfo=dt.timezone.utc)
    return {"subject": cert.subject.rfc4514_string(), "names": names, "expires": expires.isoformat()}
