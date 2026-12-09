from datetime import date

from app.core.crypto import blind_index, decrypt, encrypt, normalize_phone
from app.services.attendance import age_months


def test_roundtrip_and_nonce():
    a, b = encrypt("Maria"), encrypt("Maria")
    assert a != b and "Maria" not in a
    assert decrypt(a) == decrypt(b) == "Maria"
    assert encrypt(None) is None and decrypt(None) is None


def test_blind_index_deterministic():
    assert blind_index("x") == blind_index("x") != blind_index("y")


def test_phone_normalize():
    assert normalize_phone("(11) 91234-5678") == "11912345678"


def test_age_months():
    assert age_months(date(2024, 1, 15), date(2026, 1, 14)) == 23
    assert age_months(date(2024, 1, 15), date(2026, 1, 15)) == 24
    assert age_months(date(2026, 6, 1), date(2026, 1, 1)) == 0
