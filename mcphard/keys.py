"""Client API keys. The server stores only SHA-256 hashes, never the keys (DECISIONS D3).

    python -m mcphard.keys new

prints a fresh key once (give it to the client) and its hash (put it in the policy file).
"""

import hashlib
import secrets

KEY_PREFIX = "mcph_"


def new_key() -> str:
    """A random key with 256 bits from the OS CSPRNG."""
    return KEY_PREFIX + secrets.token_urlsafe(32)


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def main() -> None:
    key = new_key()
    print(f"key (give to the client, shown once): {key}")
    print(f"key_sha256 (put in the policy file):  {key_hash(key)}")


if __name__ == "__main__":
    main()
