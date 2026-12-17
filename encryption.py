def simple_custom_hash(text: str) -> str:
    # Start with a large prime number as the initial state
    hash_value = 0x811c9dc5
    prime = 0x01000193

    for char in text:
        # XOR the current hash with the character's ASCII/Unicode value
        hash_value ^= ord(char)
        # Multiply by a prime and keep it within 32 bits
        hash_value = (hash_value * prime) & 0xffffffff
        # Bitwise shift to further scramble the pattern
        hash_value ^= (hash_value >> 13)

    # Return as an 8-character hexadecimal string
    return f"{hash_value:08x}"

def decrypt_hash(hash_value: str) -> str:
    # This is a placeholder function. In practice, hashes are one-way functions and cannot be decrypted.
    return "Decryption not possible for hash values."
