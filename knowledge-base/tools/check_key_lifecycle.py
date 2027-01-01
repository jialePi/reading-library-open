"""Toy math and lifecycle checks; no secure key exchange implementation."""

p, g = 23, 5
alice_secret, bob_secret, charlie_secret = 6, 15, 7
alice_public = pow(g, alice_secret, p)
bob_public = pow(g, bob_secret, p)
charlie_public = pow(g, charlie_secret, p)
assert (alice_public, bob_public, charlie_public) == (8, 19, 17)
assert pow(bob_public, alice_secret, p) == pow(alice_public, bob_secret, p) == 2
alice_to_charlie = pow(charlie_public, alice_secret, p)
charlie_to_alice = pow(alice_public, charlie_secret, p)
bob_to_charlie = pow(charlie_public, bob_secret, p)
charlie_to_bob = pow(bob_public, charlie_secret, p)
assert alice_to_charlie == charlie_to_alice
assert bob_to_charlie == charlie_to_bob
assert alice_to_charlie != bob_to_charlie

keys = {"K1": "encrypt-and-decrypt"}
archives = {"A": "K1"}


def can_use(key_id, operation):
    state = keys.get(key_id)
    return state == "encrypt-and-decrypt" or (state == "decrypt-only" and operation == "decrypt")


assert can_use("K1", "encrypt") and can_use("K1", "decrypt")
keys["K1"] = "decrypt-only"
keys["K2"] = "encrypt-and-decrypt"
assert keys[archives["A"]] == "decrypt-only"
assert not can_use("K1", "encrypt") and can_use("K1", "decrypt")
assert can_use("K2", "encrypt")
archives["A"] = "K2"  # teaching migration marker, not real re-encryption
keys["K1"] = "revoked"
assert archives["A"] == "K2" and not can_use("K1", "decrypt")
print("CRYPTO-KEYS: toy DH identity gap and lifecycle state checks passed")
