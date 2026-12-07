# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

import base64
import datetime
import json
import os

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.x509.oid import NameOID

# Verhoeff multiplication table
_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)

# Verhoeff permutation table
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)

# Verhoeff inverse table
_VERHOEFF_INV = (0, 4, 3, 2, 1, 5, 6, 7, 8, 9)


def _to_verhoeff_digits(value):
    """Convert alphanumeric string to decimal digit string per INTA Moadian spec.
    Digits 0-9 stay as-is; letters A-Z are converted to ASCII decimal code.
    """
    parts = []
    for ch in str(value).upper():
        if ch.isdigit():
            parts.append(ch)
        else:
            parts.append(str(ord(ch)))
    return ''.join(parts)


def compute_verhoeff_check_digit(value):
    """Compute the Verhoeff check digit (0-9) for an alphanumeric or numeric string."""
    digits = _to_verhoeff_digits(value)
    c = 0
    for i, item in enumerate(reversed(digits), start=1):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(item)]]
    return str(_VERHOEFF_INV[c])


def validate_verhoeff(value_with_check):
    """Validate that the trailing check digit matches the Verhoeff checksum."""
    s = str(value_with_check).strip()
    if len(s) < 2 or not s[-1].isdigit():
        return False
    expected = compute_verhoeff_check_digit(s[:-1])
    return s[-1] == expected


def generate_tax_id(fiscal_id, invoice_date, serial_number):
    """Generate the 22-character Moadian Tax ID (شماره منحصر به فرد مالیاتی).

    Structure:
    - 6 chars: Fiscal Memory ID (شناسه یکتای حافظه مالیاتی)
    - 5 chars: Hex representation of days since 1970-01-01
    - 10 chars: Hex representation of internal serial number (inno)
    - 1 char: Verhoeff check digit
    """
    fid = (fiscal_id or '').strip().upper()
    if len(fid) != 6 or not fid.isalnum():
        raise ValueError("شناسه یکتای حافظه مالیاتی باید دقیقاً ۶ کاراکتر حروف و عدد باشد.")

    if isinstance(invoice_date, datetime.datetime):
        inv_date = invoice_date.date()
    elif isinstance(invoice_date, datetime.date):
        inv_date = invoice_date
    else:
        raise ValueError("تاریخ فاکتور نامعتبر است.")

    epoch = datetime.date(1970, 1, 1)
    days = (inv_date - epoch).days
    if days < 0 or days > 0xFFFFF:
        raise ValueError("تاریخ فاکتور خارج از بازه مجاز سامانه مودیان است.")

    serial_int = int(serial_number)
    if serial_int < 0 or serial_int > 0xFFFFFFFFFF:
        raise ValueError("شماره سریال صورتحساب خارج از بازه ۱۰ کاراکتر هگز است.")

    date_hex = format(days, '05X')
    serial_hex = format(serial_int, '010X')
    base_21 = f"{fid}{date_hex}{serial_hex}"
    check_digit = compute_verhoeff_check_digit(base_21)
    return f"{base_21}{check_digit}"


def validate_tax_id(tax_id):
    """Validate 22-character Moadian Tax ID format and Verhoeff check digit."""
    if not tax_id or len(tax_id) != 22 or not tax_id.isalnum():
        return False
    return validate_verhoeff(tax_id)


def b64url_encode(data):
    """URL-safe Base64 encoding without padding."""
    if isinstance(data, str):
        data = data.encode('utf-8')
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def b64url_decode(s):
    """URL-safe Base64 decoding with automatic padding."""
    pad = '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def _extract_x5c_from_pem(cert_pem):
    """Extract clean base64 DER string from a PEM certificate if valid."""
    if not cert_pem:
        return None
    pem_bytes = cert_pem.encode('utf-8') if isinstance(cert_pem, str) else cert_pem
    try:
        cert = x509.load_pem_x509_certificate(pem_bytes)
        der = cert.public_bytes(serialization.Encoding.DER)
        return base64.b64encode(der).decode('ascii')
    except Exception:
        # If raw base64 or public key PEM was pasted instead of X509 cert
        lines = [
            line.strip() for line in cert_pem.splitlines()
            if line.strip() and not line.strip().startswith('-----')
        ]
        return ''.join(lines) if lines else None


def sign_jws(payload_dict, private_key_pem, certificate_pem=None):
    """Create a compact JWS (RS256) token for Moadian API v2."""
    if not private_key_pem:
        raise ValueError("کلید خصوصی RSA مودی در تنظیمات وارد نشده است.")

    pem_bytes = private_key_pem.encode('utf-8') if isinstance(private_key_pem, str) else private_key_pem
    private_key = serialization.load_pem_private_key(pem_bytes, password=None)

    header = {
        'alg': 'RS256',
        'typ': 'JWT',
    }
    x5c_val = _extract_x5c_from_pem(certificate_pem)
    if x5c_val:
        header['x5c'] = [x5c_val]

    header_b64 = b64url_encode(json.dumps(header, separators=(',', ':'), ensure_ascii=False))
    payload_b64 = b64url_encode(json.dumps(payload_dict, separators=(',', ':'), ensure_ascii=False))
    signing_input = f"{header_b64}.{payload_b64}".encode('ascii')

    signature = private_key.sign(
        signing_input,
        padding.PKCS1v15(),
        hashes.SHA256(),
    )
    sig_b64 = b64url_encode(signature)
    return f"{header_b64}.{payload_b64}.{sig_b64}"


def encrypt_jwe(payload_data, public_key_pem):
    """Encrypt payload using JWE (RSA-OAEP-256 + A256GCM) per Moadian API v2."""
    if not public_key_pem:
        raise ValueError("کلید عمومی سازمان امور مالیاتی در تنظیمات وارد نشده است.")

    pem_bytes = public_key_pem.encode('utf-8') if isinstance(public_key_pem, str) else public_key_pem
    if b'BEGIN CERTIFICATE' in pem_bytes:
        cert = x509.load_pem_x509_certificate(pem_bytes)
        public_key = cert.public_key()
    else:
        public_key = serialization.load_pem_public_key(pem_bytes)

    if isinstance(payload_data, (dict, list)):
        plaintext = json.dumps(payload_data, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    elif isinstance(payload_data, str):
        plaintext = payload_data.encode('utf-8')
    else:
        plaintext = payload_data

    header = {
        'alg': 'RSA-OAEP-256',
        'enc': 'A256GCM',
    }
    header_b64 = b64url_encode(json.dumps(header, separators=(',', ':')))

    cek = os.urandom(32)  # 256-bit AES key
    iv = os.urandom(12)   # 96-bit GCM nonce

    encrypted_key = public_key.encrypt(
        cek,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )

    aesgcm = AESGCM(cek)
    encrypted = aesgcm.encrypt(iv, plaintext, header_b64.encode('ascii'))
    ciphertext = encrypted[:-16]
    tag = encrypted[-16:]

    return '.'.join([
        header_b64,
        b64url_encode(encrypted_key),
        b64url_encode(iv),
        b64url_encode(ciphertext),
        b64url_encode(tag),
    ])


def generate_test_rsa_keypair(common_name='OdooLearn Moadian Test'):
    """Generate a 2048-bit RSA private key and self-signed X.509 certificate for Sandbox/Mock testing."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode('ascii')

    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, 'IR'),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, 'OdooLearn Taxpayer Test'),
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=3650))
        .sign(private_key, hashes.SHA256())
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode('ascii')
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode('ascii')

    return private_pem, cert_pem, public_pem
