import grpc
from concurrent import futures
import time
import os
import pika
import json
import threading

import rover_pb2
import rover_pb2_grpc


DATA_DIR = "data"
COMMAND_DIR = os.path.join(DATA_DIR, "commands")
MAP_FILE = os.path.join(DATA_DIR, "map.txt")
MINES_FILE = os.path.join(DATA_DIR, "mines.txt")


# -----------------------------
# Load map
# -----------------------------
def load_map():

    with open(MAP_FILE, "r") as f:
        lines = f.read().strip().split("\n")

    rows, cols = map(int, lines[0].split())

    grid = lines[1:]

    return rows, cols, grid


# -----------------------------
# Load mine serials
# -----------------------------
def load_mines():

    mines = {}

    with open(MINES_FILE, "r") as f:
        for line in f:
            x, y, serial = line.strip().split()
            mines[(int(x), int(y))] = serial

    return mines


# -----------------------------
# gRPC Service
# -----------------------------
class RoverService(rover_pb2_grpc.RoverServiceServicer):

    def __init__(self):
        self.rows, self.cols, self.grid = load_map()
        self.mines = load_mines()

    def GetMap(self, request, context):

        return rover_pb2.MapResponse(
            rows=self.rows,
            cols=self.cols,
            grid=self.grid
        )

    def GetCommandStream(self, request, context):

        rover_id = request.rover_id

        cmd_file = os.path.join(COMMAND_DIR, f"rover_{rover_id}.txt")

        if not os.path.exists(cmd_file):
            return

        with open(cmd_file, "r") as f:
            commands = f.read().strip()

        for c in commands:
            yield rover_pb2.CommandChunk(command=c)

    def GetMineSerial(self, request, context):

        serial = self.mines.get((request.x, request.y), "")

        return rover_pb2.MineResponse(serial=serial)


# -----------------------------
# RabbitMQ listener
# -----------------------------
def listen_for_defused_mines():

    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host="localhost")
    )

    channel = connection.channel()

    channel.queue_declare(queue="Defused-Mines")

    print("[GROUND CONTROL] Waiting for defused mines...")

    def callback(ch, method, properties, body):

        data = json.loads(body)

        print(
            f"[GROUND CONTROL] Mine defused at ({data['x']},{data['y']}) "
            f"Serial: {data['serial']} PIN: {data['pin']}"
        )

    channel.basic_consume(
        queue="Defused-Mines",
        on_message_callback=callback,
        auto_ack=True
    )

    channel.start_consuming()


# -----------------------------
# Start server
# -----------------------------
def serve():

    # Start RabbitMQ listener in background
    threading.Thread(target=listen_for_defused_mines, daemon=True).start()

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    rover_pb2_grpc.add_RoverServiceServicer_to_server(
        RoverService(), server
    )

    server.add_insecure_port("[::]:50051")

    server.start()

    print("gRPC Ground Control running on port 50051")

    try:
        while True:
            time.sleep(86400)
    except KeyboardInterrupt:
        server.stop(0)


if __name__ == "__main__":
    serve()



