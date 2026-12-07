from pwdlib import PasswordHash

pwd = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
    """Generate a secure hash for a plaintext password."""
    return pwd.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return pwd.verify(plain_password, hashed_password)
