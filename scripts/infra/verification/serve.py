"""Serve the server of the product, with the rooms of rooms.py in place of those of Equipaggio.

    python serve.py <port> <port of the rooms>

The address of Equipaggio is the same for every deployment, and no credential changes it.
"""

import sys

import uvicorn

from app.services import transport

transport.client.base_url = f"http://127.0.0.1:{sys.argv[2]}/api"
uvicorn.run("app.main:app", port=int(sys.argv[1]))
