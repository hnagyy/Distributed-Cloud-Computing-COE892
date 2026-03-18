import sys
import grpc
import hashlib
import random
import string

import rover_pb2
import rover_pb2_grpc


# Directions: N, E, S, W
DIRS = [(-1, 0), (0, 1), (1, 0), (0, -1)]
DIR_NAMES = ["N", "E", "S", "W"]


def crack_pin(serial):
    while True:
        pin = "".join(random.choices(string.ascii_letters + string.digits, k=4))
        h = hashlib.sha256((serial + pin).encode()).hexdigest()
        if h.startswith("000000"):
            return pin


def parse_grid(grid_lines):
    return [[int(x) for x in line.split()] for line in grid_lines]


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 client.py <rover_id>")
        return

    rover_id = int(sys.argv[1])

    channel = grpc.insecure_channel("127.0.0.1:50051")
    stub = rover_pb2_grpc.RoverServiceStub(channel)

    # Get map
    map_resp = stub.GetMap(rover_pb2.Empty())
    rows, cols = map_resp.rows, map_resp.cols
    land = parse_grid(map_resp.grid)

    # Start position
    x, y = 0, 0
    direction = 2  # South

    success = True
    reason = "Completed all commands"

    for chunk in stub.GetCommandStream(
        rover_pb2.RoverRequest(rover_id=rover_id)
    ):
        cmd = chunk.command

        if cmd == "L":
            direction = (direction - 1) % 4

        elif cmd == "R":
            direction = (direction + 1) % 4

        elif cmd == "M":
            dx, dy = DIRS[direction]
            nx, ny = x + dx, y + dy

            if not (0 <= nx < rows and 0 <= ny < cols):
                continue

            # Explosion if stepping onto mine
            if land[nx][ny] > 0:
                print(f"💥 Mine exploded at ({nx},{ny})")
                success = False
                reason = f"Mine exploded at ({nx},{ny})"
                break

            x, y = nx, ny

        elif cmd == "D":
            if land[x][y] > 0:
                print(f"Disarming mine at ({x},{y})")

                mine_resp = stub.GetMineSerial(
                    rover_pb2.MineRequest(x=x, y=y)
                )

                serial = mine_resp.serial
                pin = crack_pin(serial)

                stub.SendMinePIN(
                    rover_pb2.PinRequest(
                        rover_id=rover_id,
                        serial=serial,
                        pin=pin,
                    )
                )

                print("Mine disarmed.")
                land[x][y] = 0

    # Notify server
    stub.NotifyCompletion(
        rover_pb2.CompletionRequest(
            rover_id=rover_id,
            success=success,
            reason=reason,
        )
    )

    print(f"Rover {rover_id} finished at ({x},{y}) facing {DIR_NAMES[direction]}")
    print("Status:", "SUCCESS" if success else "FAILED", "-", reason)


if __name__ == "__main__":
    main()


