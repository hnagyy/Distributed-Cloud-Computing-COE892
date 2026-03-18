import sys
import grpc
import pika
import json

import rover_pb2
import rover_pb2_grpc


# Directions: N, E, S, W
DIRS = [(-1, 0), (0, 1), (1, 0), (0, -1)]
DIR_NAMES = ["N", "E", "S", "W"]


def parse_grid(grid_lines):
    return [[int(x) for x in line.split()] for line in grid_lines]


def main():

    if len(sys.argv) != 2:
        print("Usage: python3 rover.py <rover_id>")
        return

    rover_id = int(sys.argv[1])

    # Connect to gRPC server
    channel = grpc.insecure_channel("127.0.0.1:50051")
    stub = rover_pb2_grpc.RoverServiceStub(channel)

    # Connect to RabbitMQ
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host="localhost")
    )
    mq_channel = connection.channel()

    mq_channel.queue_declare(queue="Demine-Queue")

    print(f"[ROVER {rover_id}] Connected to Ground Control")

    # Get map
    map_resp = stub.GetMap(rover_pb2.Empty())

    rows = map_resp.rows
    cols = map_resp.cols

    land = parse_grid(map_resp.grid)

    # Start position
    x, y = 0, 0
    direction = 2  # South

    print(f"[ROVER {rover_id}] Starting at (0,0) facing S")

    # Stream commands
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
            nx = x + dx
            ny = y + dy

            if not (0 <= nx < rows and 0 <= ny < cols):
                continue

            # Check for mine
            if land[nx][ny] > 0:

                print(f"[ROVER {rover_id}] Mine detected at ({nx},{ny})")

                mine_resp = stub.GetMineSerial(
                    rover_pb2.MineRequest(x=nx, y=ny)
                )

                serial = mine_resp.serial

                print(f"[ROVER {rover_id}] Serial received: {serial}")

                message = {
                    "rover_id": rover_id,
                    "x": nx,
                    "y": ny,
                    "serial": serial
                }

                mq_channel.basic_publish(
                    exchange="",
                    routing_key="Demine-Queue",
                    body=json.dumps(message)
                )

                print(f"[ROVER {rover_id}] Sent mine to Demine-Queue")

            x = nx
            y = ny

    print(f"[ROVER {rover_id}] Finished at ({x},{y}) facing {DIR_NAMES[direction]}")

    connection.close()


if __name__ == "__main__":
    main()



