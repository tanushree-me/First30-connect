from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

# 1. Generate a unique Ed25519 key pair for the drone
private_key = ed25519.Ed25519PrivateKey.generate()
public_key = private_key.public_key()

# 2. Export as hex strings (easy to store or display in your demo)
private_hex = private_key.private_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PrivateFormat.Raw,
    encryption_algorithm=serialization.NoEncryption()
).hex()

public_hex = public_key.public_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PublicFormat.Raw
).hex()

print("=== RELAY-DRONE-01 KEYS ===")
print(f"Private Key (Keep on Drone / USB): {private_hex}")
print(f"Public Key  (Load on GCS Dashboard): {public_hex}")