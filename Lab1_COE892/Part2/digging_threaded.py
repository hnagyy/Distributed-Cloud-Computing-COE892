import hashlib
import random
import string
import time
import threading

# Load mines from file
mines = []
with open("mines.txt", "r") as f:
    for line in f:
        x, y, serial = line.strip().split()
        mines.append((int(x), int(y), serial))

# Function to generate a random PIN
def generate_pin(length=4):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

# Function to crack a single mine
def crack_mine(serial):
    attempts = 0
    while True:
        pin = generate_pin()
        key = serial + pin
        hash_val = hashlib.sha256(key.encode()).hexdigest()
        attempts += 1
        if hash_val.startswith("000000"):
            print(f"[Thread] Disarmed {serial} with PIN: {pin} after {attempts} attempts")
            break

# Start timing
start = time.time()

# Create and start threads
threads = []
for _, _, serial in mines:
    t = threading.Thread(target=crack_mine, args=(serial,))
    threads.append(t)
    t.start()

# Wait for all threads to finish
for t in threads:
    t.join()

end = time.time()
print(f"\n Total time (threaded): {end - start:.4f} seconds")
