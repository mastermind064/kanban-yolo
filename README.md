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
When running with Docker, you can also place that PEM file at
`data/openai-ca.pem`; the backend will use it automatically.

## Manual AI Test

1. Start the app and open `http://localhost:8000`.
2. Sign in with `user` / `password`.
3. In the AI Assistant panel, send: `rename_column Backlog to Issue`.
4. Confirm that a proposed change appears.
5. Click `Reject` to verify nothing changes, or `Confirm` to apply it.
6. If you click `Confirm`, rename the column back with:
   `rename_column Issue to Backlog`.
7. To test card creation, send:
   `create_card in Backlog with title "Follow up AI test" and details "Created from manual AI test"`.
8. To test profile answers, send: `Siapa nama profile ini dan apa skillnya?`
