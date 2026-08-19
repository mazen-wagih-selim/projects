"""Standalone launcher for the Down Syndrome care agent UI."""

from __future__ import annotations

import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.agent_app:app", host="127.0.0.1", port=8001, reload=True)
