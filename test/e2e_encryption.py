"""End-to-end check of encrypted sessions: real CLI, relay and browser.

Shares a folder with the `gakoy-collab` checkout given in COLLAB_REPO (default:
../../collab), opens the printed URL in headless Chromium, edits on both sides,
and checks that no request the page makes carries the key or a file name.
Exits non-zero on the first failed check.

    npm run build && python3 test/e2e_encryption.py
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from playwright.sync_api import sync_playwright

from e2e_goto_line import RELAY, check, free_port, wait_http

COLLAB = Path(os.environ.get("COLLAB_REPO", RELAY.parent.parent / "collab"))


def until(predicate: Callable[[], bool], timeout: float = 10) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def main() -> None:
    port = free_port()
    processes = [subprocess.Popen(["node", "server.js"], cwd=RELAY, env={**os.environ, "PORT": str(port)},
                                  stdout=subprocess.DEVNULL)]
    try:
        wait_http(f"http://127.0.0.1:{port}")
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
            note = Path(tmp) / "secret-name.md"
            note.write_text("from disk\n")
            log = Path(tmp) / ".log"
            browser = p.chromium.launch()
            for target in (note, Path(tmp)):
                with log.open("w") as out:
                    processes.append(subprocess.Popen(
                        ["node", str(COLLAB / "watcher.js"), str(target), f"ws://127.0.0.1:{port}", "--no-window"],
                        stdout=out, stderr=out))
                if not until(lambda: "connected" in log.read_text()):
                    sys.exit(log.read_text())
                match = re.search(r"Editor\s*: (\S+)", log.read_text())
                assert match
                url = match.group(1)
                key = url.split("#key=")[1].split("&")[0]
                name = "file" if target == note else "folder"

                page = browser.new_page()
                requests: list[str] = []
                page.on("request", lambda r: requests.append(r.url))
                page.on("websocket", lambda w: requests.append(w.url))
                page.goto(url)
                if target != note:
                    page.locator(".file-item", has_text="secret-name.md").click()
                content = page.locator(".cm-content")
                before = note.read_text().splitlines()[0]
                check(f"{name}: the editor shows the file", until(lambda: before in content.inner_text()))
                content.click()
                page.keyboard.press("Control+Home")
                page.keyboard.type(f"typed-{name} ")
                check(f"{name}: typing reaches the disk", until(lambda: f"typed-{name}" in note.read_text()))
                note.write_text(note.read_text() + f"agent-{name}\n")
                check(f"{name}: a disk edit reaches the editor", until(lambda: f"agent-{name}" in content.inner_text()))
                check(f"{name}: the encrypted endpoint is used", any("/__e2ee__" in u for u in requests))
                check(f"{name}: no request carries the key or a file name",
                      not any(key in u.split("#")[0] or "secret-name" in u.split("#")[0] for u in requests))
                page.close()
    finally:
        for process in processes:
            process.terminate()


if __name__ == "__main__":
    main()
