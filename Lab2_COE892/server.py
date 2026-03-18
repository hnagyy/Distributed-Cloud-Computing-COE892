import grpc
from concurrent import futures
import os

import rover_pb2
import rover_pb2_grpc


DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
MAP_PATH = os.path.join(DATA_DIR, "map.txt")
MINES_PATH = os.path.join(DATA_DIR, "mines.txt")
COMMAND_DIR = os.path.join(DATA_DIR, "commands")


def load_map():
    with open(MAP_PATH, "r") as f:
        rows, cols = map(int, f.readline().split())
        grid_lines = []
        for _ in range(rows):
            grid_lines.append(f.readline().strip())
    return rows, cols, grid_lines


def load_mines():
    mines = {}
    with open(MINES_PATH, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            x, y, serial = line.split()
            mines[(int(x), int(y))] = serial
    return mines


def load_commands(rover_id: int) -> str:
    path = os.path.join(COMMAND_DIR, f"rover_{rover_id}.txt")
    with open(path, "r") as f:
        return f.read().strip()


class RoverService(rover_pb2_grpc.RoverServiceServicer):
    def __init__(self):
        self.rows, self.cols, self.grid_lines = load_map()
        self.mines = load_mines()

    def GetMap(self, request, context):
        return rover_pb2.MapResponse(
            rows=self.rows,
            cols=self.cols,
            grid=self.grid_lines
        )

    def GetCommandStream(self, request, context):
        commands = load_commands(request.rover_id)
        for ch in commands:
            yield rover_pb2.CommandChunk(command=ch)

    def GetMineSerial(self, request, context):
        serial = self.mines.get((request.x, request.y), "")
        return rover_pb2.MineResponse(serial=serial)

    def SendMinePIN(self, request, context):
        print(f"[SERVER] Rover {request.rover_id} disarmed serial={request.serial} pin={request.pin}")
        return rover_pb2.StatusResponse(message="PIN received")

    def NotifyCompletion(self, request, context):
        status = "SUCCESS" if request.success else "FAILED"
        print(f"[SERVER] Rover {request.rover_id} finished: {status}. Reason: {request.reason}")
        return rover_pb2.StatusResponse(message="Completion recorded")


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    rover_pb2_grpc.add_RoverServiceServicer_to_server(RoverService(), server)
    server.add_insecure_port("[::]:50051")
    server.start()
    print("gRPC Server running on port 50051...")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()


