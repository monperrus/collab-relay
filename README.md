# Gakoy Collab Relay

The relay server for [Gakoy Collab](https://github.com/monperrus/collab). It
serves the browser editor and relays Yjs document updates between browsers and
the local `gakoy-collab` watcher.

Sessions are end-to-end encrypted: `/__e2ee__` forwards frames between the
members of a session without being able to read them, and stores nothing. The
other endpoints serve CLI versions older than encryption, and `--no-e2ee`.

## Deploy

The production service is deployed as the Dokku app `collab` at
`https://collab.gakoy.com`.

```bash
git push dokku main
```

## Test

The browser editor has end-to-end checks that run the relay locally and
drive headless Chromium (need Python Playwright and Pillow):

```bash
npm run build
python3 test/e2e_encryption.py   # needs a checkout of the CLI, see COLLAB_REPO
python3 test/e2e_goto_line.py
python3 test/e2e_selection.py
python3 test/e2e_undo.py
```

The user-facing CLI is maintained in
[monperrus/collab](https://github.com/monperrus/collab); research and
architecture notes are in
[monperrus/collab-notes](https://github.com/monperrus/collab-notes).
