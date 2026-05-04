from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi import WebSocket

mine_id_counter=1
rover_id_counter=1

app = FastAPI()

map_data = {"rows":5, "cols":5}
mines = {}
rovers = {}

class Mine(BaseModel):
    x: int
    y: int
    serial: str

@app.get("/mines")
def get_mines():
    return mines

@app.get("/mines/{mine_id}")
def get_mine(mine_id: int):
    if mine_id not in mines:
        raise HTTPException(status_code=404, detail="Mine not found")
    return mines[mine_id]

@app.post("/mines")
def create_mine(mine: Mine):
    global mine_id_counter
    mines[mine_id_counter] = mine.dict()
    mine_id_counter += 1
    return {"id": mine_id_counter - 1}

@app.put("/mines/{mine_id}")
def update_mine(mine_id: int, mine: Mine):
    if mine_id not in mines:
        raise HTTPException(status_code=404, detail="Mine not found")
    mines[mine_id] = mine.dict()
    return mines[mine_id]

@app.delete("/mines/{mine_id}")
def delete_mine(mine_id: int):
    if mine_id not in mines:
        raise HTTPException(status_code=404, detail="Mine not found")
    del mines[mine_id]
    return {"message": "Deleted"}

class Rover(BaseModel):
    commands: str

@app.get("/rovers")
def get_rovers():
    return rovers

@app.get("/rovers/{rover_id}")
def get_rover(rover_id: int):
    if rover_id not in rovers:
        raise HTTPException(status_code=404, detail="Rover not found")
    return rovers[rover_id]

@app.post("/rovers")
def create_rover(rover: Rover):
    global rover_id_counter
    rovers[rover_id_counter] = {
        "commands": rover.commands,
        "status": "Not Started",
        "position": [0, 0]
    }
    rover_id_counter += 1
    return {"id": rover_id_counter - 1}

@app.put("/rovers/{rover_id}")
def update_rover(rover_id: int, rover: Rover):
    if rover_id not in rovers:
        raise HTTPException(status_code=404, detail="Rover not found")

    if rovers[rover_id]["status"] not in ["Not Started", "Finished"]:
        raise HTTPException(status_code=400, detail="Cannot update rover")

    rovers[rover_id]["commands"] = rover.commands
    return rovers[rover_id]

@app.delete("/rovers/{rover_id}")
def delete_rover(rover_id: int):
    if rover_id not in rovers:
        raise HTTPException(status_code=404, detail="Rover not found")
    del rovers[rover_id]
    return {"message": "Deleted"}

@app.post("/rovers/{rover_id}/dispatch")
def dispatch_rover(rover_id: int):
    if rover_id not in rovers:
        raise HTTPException(status_code=404, detail="Rover not found")

    rover = rovers[rover_id]
    rover["status"] = "Moving"

    x, y = 0, 0
    path = []

    for cmd in rover["commands"]:
        if cmd == "M":
            x += 1  # simple movement
        path.append((x, y))

    rover["position"] = [x, y]
    rover["status"] = "Finished"

    return {
        "id": rover_id,
        "status": rover["status"],
        "position": rover["position"],
        "path": path
    }
class MapUpdate(BaseModel):
    rows: int
    cols: int

@app.get("/map")
def get_map():
    return map_data

@app.put("/map")
def update_map(data: MapUpdate):
    map_data["rows"] = data.rows
    map_data["cols"] = data.cols
    return {"message": "Map updated", "map": map_data}

@app.websocket("/ws/{rover_id}")
async def websocket_endpoint(websocket: WebSocket, rover_id: int):
    await websocket.accept()

    if rover_id not in rovers:
        await websocket.send_text("Rover not found")
        await websocket.close()
        return

    rover = rovers[rover_id]

    rover["status"] = "Moving"
    x, y = rover["position"]

    try:
        while True:
            command = await websocket.receive_text()

            if command == "M":
                x += 1
                rover["position"] = [x, y]
                await websocket.send_text(f"Moved to {x},{y}")

            elif command == "L":
                await websocket.send_text("Turned left")

            elif command == "R":
                await websocket.send_text("Turned right")

            elif command == "D":
                await websocket.send_text("Dig command received")

            else:
                await websocket.send_text("Invalid command")

    except:
        rover["status"] = "Finished"
        await websocket.close()



