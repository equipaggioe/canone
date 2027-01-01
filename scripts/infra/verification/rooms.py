"""Stand in for the video rooms of Equipaggio, on one machine and without coturn.

    python rooms.py key                          prints the public key of its webhooks
    python rooms.py <port> <port of the server>  serves the rooms, and tells the server of them

It answers what 18_videollamada.md of Equipaggio says: a key for each side, the signals of one to the
other, and who is in the room, by webhook. It keeps nothing, and a side that leaves does so at once.
"""

import asyncio
import base64
import json
import secrets
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import httpx
import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect

# It signs only for the product of this test.
SIGNER = Ed25519PrivateKey.from_private_bytes(bytes(32))
OTHER = {"guest": "host", "host": "guest"}


@dataclass
class Room:
    """Who may come in, and who is inside."""

    keys: dict[str, str] = field(default_factory=dict)
    inside: dict[str, WebSocket] = field(default_factory=dict)
    status: str = "open"


rooms: dict[str, Room] = {}
told: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
app = FastAPI()


def find(room_id: str) -> Room:
    """Return a room that did not end."""
    if room_id not in rooms:
        raise HTTPException(404)
    if rooms[room_id].status == "ended":
        raise HTTPException(409)
    return rooms[room_id]


def move(room_id: str, room: Room) -> None:
    """Tell the product who is in the room, if it changed."""
    if room.status == "ended":
        return
    status = "open" if "guest" not in room.inside else "active" if "host" in room.inside else "waiting"
    if status == room.status:
        return
    room.status = status
    moment = datetime.now(UTC).isoformat()
    data = {"id": room_id, "status": status}
    told.put_nowait({"type": f"video_room.{status}", "timestamp": moment, "data": data})


async def tell(port: str) -> None:
    """Send each webhook, in its order."""
    async with httpx.AsyncClient() as client:
        while True:
            body = json.dumps(await told.get()).encode()
            webhook_id, moment = str(uuid.uuid4()), str(int(time.time()))
            signature = SIGNER.sign(f"{webhook_id}.{moment}.".encode() + body)
            headers = {
                "webhook-id": webhook_id,
                "webhook-timestamp": moment,
                "webhook-signature": f"v1a,{base64.b64encode(signature).decode()}",
            }
            url = f"http://127.0.0.1:{port}/api/webhooks/equipaggio"
            response = await client.post(url, content=body, headers=headers)
            response.raise_for_status()


@app.put("/api/video-rooms/{room_id}")
async def put(room_id: str) -> None:
    """Open a room."""
    rooms.setdefault(room_id, Room())


@app.post("/api/video-rooms/{room_id}/keys")
async def key(room_id: str, request: Request) -> dict[str, str]:
    """Give a side its key; the previous one stops working."""
    side = (await request.json())["side"]
    room = find(room_id)
    room.keys[side] = secrets.token_urlsafe(32)
    if side in room.inside:
        await room.inside.pop(side).close(4401)
    return {"key": room.keys[side]}


@app.post("/api/video-rooms/{room_id}/end")
async def end(room_id: str) -> None:
    """End a room, and close its two sides."""
    room = find(room_id)
    room.status = "ended"
    for socket in list(room.inside.values()):
        await socket.close(1000)


@app.websocket("/api/video-rooms/websocket")
async def connect(socket: WebSocket) -> None:
    """Pass the signals of a side to the other."""
    await socket.accept("video-room")
    offered = socket.scope["subprotocols"][1]
    found = [
        (room_id, room, side)
        for room_id, room in rooms.items()
        for side, value in room.keys.items()
        if value == offered
    ]
    if not found:
        return await socket.close(4401)
    room_id, room, side = found[0]
    if room.status == "ended":
        return await socket.close(1000)
    room.inside[side] = socket
    move(room_id, room)
    peer = room.inside.get(OTHER[side])
    data = {"side": side, "peer": peer is not None, "relayOnly": False, "iceServers": []}
    await socket.send_json({"type": "ready", "data": data})
    if peer:
        await peer.send_json({"type": "peer_joined"})
    try:
        while True:
            signal = await socket.receive_json()
            if signal["type"] == "ice_servers":
                await socket.send_json({"type": "ice_servers", "data": {"iceServers": []}})
            elif OTHER[side] in room.inside:
                await room.inside[OTHER[side]].send_json(signal)
    except WebSocketDisconnect:
        pass
    if room.inside.get(side) is socket:
        del room.inside[side]
        move(room_id, room)
        if OTHER[side] in room.inside and room.status != "ended":
            await room.inside[OTHER[side]].send_json({"type": "peer_left"})


async def main(port: str, product: str) -> None:
    """Serve the rooms until it is stopped."""
    server = uvicorn.Server(uvicorn.Config(app, port=int(port), log_level="warning"))
    async with asyncio.TaskGroup() as group:
        group.create_task(tell(product))
        group.create_task(server.serve())


if __name__ == "__main__":
    if sys.argv[1] == "key":
        print("whpk_" + base64.b64encode(SIGNER.public_key().public_bytes_raw()).decode())
    else:
        asyncio.run(main(sys.argv[1], sys.argv[2]))
