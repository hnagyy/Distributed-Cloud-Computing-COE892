import pika
import json
import hashlib
import random
import string
import sys


# PIN cracking function (same idea as Lab 1)
def crack_pin(serial):
    while True:
        pin = "".join(random.choices(string.ascii_letters + string.digits, k=4))
        h = hashlib.sha256((serial + pin).encode()).hexdigest()

        if h.startswith("000000"):
            return pin


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 deminer.py <deminer_id>")
        return

    deminer_id = sys.argv[1]

    # Connect to RabbitMQ
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host="localhost")
    )
    channel = connection.channel()

    # Queue where rovers send mines
    channel.queue_declare(queue="Demine-Queue")

    # Queue where deminers send results
    channel.queue_declare(queue="Defused-Mines")

    print(f"[DEMINER {deminer_id}] Waiting for mine tasks...")

    def callback(ch, method, properties, body):
        data = json.loads(body)

        rover_id = data["rover_id"]
        x = data["x"]
        y = data["y"]
        serial = data["serial"]

        print(f"[DEMINER {deminer_id}] Received mine from Rover {rover_id} at ({x},{y})")
        print(f"[DEMINER {deminer_id}] Cracking PIN for serial {serial}...")

        pin = crack_pin(serial)

        print(f"[DEMINER {deminer_id}] PIN found: {pin}")

        result = {
            "x": x,
            "y": y,
            "serial": serial,
            "pin": pin
        }

        channel.basic_publish(
            exchange="",
            routing_key="Defused-Mines",
            body=json.dumps(result)
        )

        print(f"[DEMINER {deminer_id}] Mine defused and sent to Ground Control\n")

    channel.basic_consume(
        queue="Demine-Queue",
        on_message_callback=callback,
        auto_ack=True
    )

    channel.start_consuming()


if __name__ == "__main__":
    main()



