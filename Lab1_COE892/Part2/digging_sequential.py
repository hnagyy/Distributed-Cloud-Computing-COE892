import hashlib
import random
import string
import time

# Load mines
mines = []
with open("mines.txt", "r") as f:
    for line in f:
        x, y, serial = line.strip().split()
        mines.append((int(x), int(y), serial))

# Function to generate a random PIN
def generate_pin(length=4):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

# Function to try cracking one mine
def crack_mine(serial):
    attempts = 0
    while True:
        pin = generate_pin()
        key = serial + pin
        hash_val = hashlib.sha256(key.encode()).hexdigest()
        attempts += 1
        if hash_val.startswith("000000"):
            print(f"Disarmed {serial} with PIN: {pin} after {attempts} attempts")
            return pin

# Time the full cracking process
start = time.time()

for x, y, serial in mines:
    crack_mine(serial)

end = time.time()
print(f"\n Total time (sequential): {end - start:.4f} seconds")
