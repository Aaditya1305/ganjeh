import pytest

from ganjeh_core.crypto import (
    DecryptionError,
    MasterKey,
    decode_master_key,
    encode_key,
    generate_key,
)


@pytest.fixture
def master() -> MasterKey:
    return MasterKey(generate_key())


def test_round_trip_persian_text(master: MasterKey) -> None:
    cipher, wrapped = master.new_user_cipher(7)
    blob = cipher.encrypt("سلام دنیا 🌱", "body")
    assert b"\xd8\xb3" not in blob  # no UTF-8 Persian bytes leak
    assert master.user_cipher(wrapped, 7).decrypt(blob, "body") == "سلام دنیا 🌱"


def test_ciphertext_is_bound_to_user_and_field(master: MasterKey) -> None:
    alice, alice_wrapped = master.new_user_cipher(1)
    bob, _ = master.new_user_cipher(2)
    blob = alice.encrypt("secret", "body")
    with pytest.raises(DecryptionError):
        alice.decrypt(blob, "title")
    with pytest.raises(DecryptionError):
        bob.decrypt(blob, "body")
    with pytest.raises(DecryptionError):
        master.unwrap(alice_wrapped, 2)


def test_tampering_is_detected(master: MasterKey) -> None:
    cipher, _ = master.new_user_cipher(1)
    blob = bytearray(cipher.encrypt("x", "f"))
    blob[-1] ^= 1
    with pytest.raises(DecryptionError):
        cipher.decrypt(bytes(blob), "f")
    with pytest.raises(DecryptionError, match="format"):
        cipher.decrypt(b"\x09short", "f")


def test_nonces_are_unique(master: MasterKey) -> None:
    cipher, _ = master.new_user_cipher(1)
    assert cipher.encrypt("same", "f") != cipher.encrypt("same", "f")


def test_blind_index_is_stable_per_user_and_differs_across_users(master: MasterKey) -> None:
    alice, wrapped = master.new_user_cipher(1)
    bob, _ = master.new_user_cipher(2)
    again = master.user_cipher(wrapped, 1)
    assert alice.term_hash("سفر") == again.term_hash("سفر")
    assert alice.term_hash("سفر") != bob.term_hash("سفر")
    assert -(2**63) <= alice.term_hash("سفر") < 2**63


def test_master_key_encoding_and_validation() -> None:
    key = generate_key()
    assert decode_master_key(encode_key(key)) == key
    with pytest.raises(ValueError, match="32 bytes"):
        decode_master_key(encode_key(b"short"))
    with pytest.raises(ValueError, match="32 bytes"):
        MasterKey(b"short")


def test_repr_never_leaks_keys(master: MasterKey) -> None:
    cipher, _ = master.new_user_cipher(3)
    assert "redacted" in repr(master)
    assert "redacted" in repr(cipher)
