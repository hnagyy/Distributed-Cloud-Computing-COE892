import requests
import time

# Constants
ROVER_COUNT = 10
DIRECTIONS = [(-1,0), (0,1), (1,0), (0,-1)]  # N, E, S, W

# Load map once (original copy)
with open("map.txt", "r") as f:
    rows, cols = map(int, f.readline().split())
    base_map = [list(map(int, f.readline().split())) for _ in range(rows)]

# Start timing
start_time = time.time()

# Loop through each rover
for rover_id in range(1, ROVER_COUNT + 1):
    # Reset map and starting position
    land = [row[:] for row in base_map]  # make a copy
    path_map = [["0" for _ in range(cols)] for _ in range(rows)]
    x, y = 0, 0
    direction = 1  # South
    path_map[x][y] = "*"

    # Get commands from local API
    res = requests.get(f"http://127.0.0.1:8000/lab1/rover/{rover_id}")
    commands = res.json()["commands"]

    for cmd in commands:
        if cmd == "L":
            direction = (direction - 1) % 4
        elif cmd == "R":
            direction = (direction + 1) % 4
        elif cmd == "M":
            dx, dy = DIRECTIONS[direction]
            nx, ny = x + dx, y + dy
            if 0 <= nx < rows and 0 <= ny < cols:
                if land[nx][ny] > 0:
                    print(f"Rover {rover_id} 💥 Hit mine at ({nx}, {ny}) — no dig! Stopping.")
                    break
                x, y = nx, ny
        elif cmd == "D":
            if land[x][y] > 0:
                print(f"Rover {rover_id} 🧨 Dug mine at ({x},{y})")

        path_map[x][y] = "*"

    # Save the path to file
    with open(f"path_{rover_id}.txt", "w") as f:
        for row in path_map:
            f.write(" ".join(row) + "\n")

# End timing
end_time = time.time()
print(f"Total time for all {ROVER_COUNT} rovers: {end_time - start_time:.4f} seconds")




