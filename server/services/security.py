from argon2 import PasswordHasher
from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
    InvalidHashError,
)

password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Zwraca bezpieczny hash hasła."""
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    password_hash: str
) -> bool:
    """Sprawdza, czy hasło odpowiada zapisanemu hash."""
    try:
        return password_hasher.verify(
            password_hash,
            plain_password
        )
    except (
        VerifyMismatchError,
        VerificationError,
        InvalidHashError
    ):
        return False

_DUMMY_HASH = password_hasher.hash("hasło-nieistniejącego-konta")

def burn_password_check(plain_password: str) -> None:
    verify_password(plain_password, _DUMMY_HASH)