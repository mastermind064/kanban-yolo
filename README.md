# Project Management MVP

Local MVP for a project management Kanban app.

## Start

Windows:

```powershell
.\scripts\start-windows.ps1
```

Linux:

```sh
sh scripts/start-linux.sh
```

macOS:

```sh
sh scripts/start-mac.sh
```

Open `http://localhost:8000` and sign in with `user` / `password`.

## Stop

Windows:

```powershell
.\scripts\stop-windows.ps1
```

Linux:

```sh
sh scripts/stop-linux.sh
```

macOS:

```sh
sh scripts/stop-mac.sh
```

## Smoke Check

```sh
curl http://localhost:8000/api/health
```

AI connectivity from `backend/`:

```sh
uv --native-tls run python scripts/ai_smoke.py
```

Set `OPENAI_CA_BUNDLE` only if your network requires an extra PEM certificate bundle.
