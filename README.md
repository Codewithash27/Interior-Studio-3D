# Interior 3D Studio

**Upload a room drawing, press Start, and get a 3D model of the room in about a minute.**
Turn it in the browser, look from above, switch colours or furniture off, and download the GLB, FBX,
.blend and pictures.

<p align="center">
  <img src="docs/images/turning-3d.gif" alt="A living and dining room built in 3D from a drawing, turning in the web viewer" width="640">
</p>

## Screenshots

| | |
|---|---|
| ![Login page with a turning 3D house](docs/images/login.png) | ![Projects page with a picture of each 3D design](docs/images/projects.png) |
| **Login**: a small 3D house turns next to the form | **Projects**: every design with its picture and status |
| ![Upload page with drawing, PDFs and furniture list](docs/images/upload.png) | ![Result page with the 3D view and renders](docs/images/result.png) |
| **Upload**: drawing (DXF), design PDFs, reference pictures, furniture list | **Result**: 3D view, renders, documents, download all |
| ![Kitchen with wood grain, steel and tiles](docs/images/result-kitchen.png) | ![The same room in plain grey](docs/images/result-grey.png) |
| **Real materials**: wood grain, fabric, tiles, steel, glass | **Colours off**: a plain grey model, like a clay render |
| ![3D view in full screen](docs/images/fullscreen.png) | <img src="docs/images/phone.png" alt="Result page on a phone" width="260"> |
| **Full screen** 3D view (Esc to leave) | **Works on phones** too |

## What it does

- **Automatic 3D build**: the drawing (DXF) and an optional furniture list (Excel/CSV) are read into a room
  description, and the 3D model is built in the background. Builds run one at a time with a time limit.
- **Reads real drawings**: rooms drawn as closed outlines or as wall lines, L-shaped rooms, doors (arcs or
  blocks), windows, and furniture from labels or blocks. Chairs and stools turn towards their table.
- **Furniture library**: about 30 types (sofa, bed, wardrobe, kitchen counter, island, fridge, hob, WC,
  shower, bathtub, desk, bookshelf, TV unit, rug, plants, lamps and more).
- **Real materials**: values from physicallybased.info and textures from ambientCG (both CC0).
- **3D viewer**: 3D, top and drawing views; colours and furniture on/off; full screen.
- **Downloads**: GLB, FBX, .blend, 7 renders, or everything as one zip.
- **Admin**: watch every job, see the build log, rebuild, or replace results by hand.
- **Safe by design**: hashed passwords, upload checks (type and size), each designer sees only their own
  projects, and the 3D build only ever reads the generated room description, never a user file.

See `PRD.md` for scope.
After **Start**, the server builds the 3D design by itself (drawing + optional furniture list ->
`room.json` -> 3D build in the background) and shows it on the result page. Plan: `docs/PHASE8_PLAN.md`.

**How to use it (designer and admin, step by step): [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md)**

```
api/      FastAPI backend (SQLite, local file storage, DXF previews)
          app/builder/       drawing + furniture list -> room.json, build queue
          builder_blender/   the 3D build script (room, furniture library, renders, GLB/FBX/.blend)
web/      Next.js frontend
docs/     walkthrough and worker contract
samples/  sample drawing, PDFs, master bedroom furniture list
storage/  uploaded and result files (created on first run, not committed)
```

## Run it on your computer

Needs Python 3.12+, Node 20+, and Blender 4.2+ (tested with 5.3) for the automatic 3D build.

### Setup (once)

1. Copy `.env.example` to `.env` (project root). Set `APP_SECRET` (a long random text),
   `ADMIN_EMAIL`, `ADMIN_PASSWORD`. Never commit `.env`.
2. Copy `web/.env.example` to `web/.env.local`.
3. Backend:
   ```powershell
   cd api
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
4. Frontend:
   ```powershell
   cd web
   npm install
   ```

### Start (two terminals)

Backend, http://localhost:8000:
```powershell
cd api
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

Frontend, http://localhost:3000:
```powershell
cd web
npm run dev
```

Check http://localhost:8000/health: it should say `"status": "ok"`.
Log in at http://localhost:3000 with the admin login from `.env`, then add designers on the Admin page.

### Test

```powershell
cd api
.venv\Scripts\python -m pytest -q
```

68 tests: login, access rules (a designer only sees their own jobs), upload checks, DXF previews,
furniture lists, the drawing reader (kitchen, hall, master bedroom), the automatic build and its failures,
admin routes, and one end-to-end run with the sample files (`tests/test_e2e.py`).

Dummy result files for trying the admin upload and the result screen:
```powershell
cd api
.venv\Scripts\python scripts\make_dummy_outputs.py ..\samples\dummy_outputs
```

### Start fresh

Stop the backend, delete `app.db` and `storage/`, start again. The admin is created again from `.env`.

## Settings (`.env`)

| Name | What | Example |
|---|---|---|
| `APP_SECRET` | signs login tokens; the server refuses to start without it | 32+ random characters |
| `DATABASE_URL` | SQLite file | `sqlite:///./app.db` |
| `STORAGE_DIR` | where files are kept | `./storage` |
| `MAX_UPLOAD_MB` | largest file allowed | `100` |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | admin login (updated on every start) | |
| `CORS_ORIGINS` | website address(es) allowed to call the API | `http://localhost:3000` |
| `BLENDER_PATH` | full path of the 3D build program; empty = automatic build off | `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` |
| `BUILD_TIMEOUT_S` | time limit for one 3D build, seconds | `300` |

Frontend (`web/.env.local`): `NEXT_PUBLIC_API_URL`, the API address the browser calls.
It is built into the website, so set it before `npm run build`.

## Deploy later (one server)

The simplest setup: one Linux server (for example Ubuntu, 2 GB RAM or more) with a domain,
two subdomains, and a web server in front for HTTPS.

```
https://studio.example.com  ──►  Next.js   (127.0.0.1:3000)
https://api.example.com     ──►  FastAPI   (127.0.0.1:8000)  ──►  app.db + storage/
```

1. **Install** Python 3.12, Node 20, Blender (Linux build, runs without a screen) and Caddy (or nginx).
   Copy the project to e.g. `/srv/studio`. Set `BLENDER_PATH` in `.env` to the `blender` program.
   Builds run one at a time; each takes a few seconds on a normal server.
2. **Settings:** create `/srv/studio/.env` with a new `APP_SECRET`, a strong `ADMIN_PASSWORD`,
   `CORS_ORIGINS=https://studio.example.com`, and `STORAGE_DIR` on a disk that is backed up.
3. **Backend:**
   ```bash
   cd /srv/studio/api
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
   ```
   Keep `--workers 1` while the database is SQLite. Run it as a service (systemd) so it restarts on reboot.
4. **Frontend:**
   ```bash
   cd /srv/studio/web
   echo "NEXT_PUBLIC_API_URL=https://api.example.com" > .env.local
   npm ci && npm run build
   npm start          # serves on port 3000; also run as a service
   ```
5. **HTTPS and upload size** (Caddy example, `/etc/caddy/Caddyfile`):
   ```
   studio.example.com {
       reverse_proxy 127.0.0.1:3000
   }
   api.example.com {
       request_body {
           max_size 110MB      # a bit above MAX_UPLOAD_MB
       }
       reverse_proxy 127.0.0.1:8000
   }
   ```
6. **Check:** open `https://api.example.com/health`, log in as admin, run one job with the sample files.
7. **Back up** `app.db` and `storage/` every day (they hold all client files).

### Before real clients use it

- Change the admin password and keep `APP_SECRET` secret; never reuse the development values.
- Move the login token from browser storage to a secure HTTP-only cookie.
- Limit login attempts (rate limit) on the server or proxy.
- Client drawings are confidential (PRD §12): keep storage private, add terms, and delete old jobs after a set time.
- Later, as in the PRD: PostgreSQL instead of SQLite (the database code in `api/app/` uses `sqlite3`
  directly, so it needs a small port), cloud storage instead of the local folder, and the automatic
  build worker from `docs/worker_contract.md`.

## API (http://localhost:8000/docs)

| Route | Who | What |
|---|---|---|
| `POST /auth/login`, `GET /auth/me` | all | log in (returns a token), current user |
| `POST /projects`, `GET /projects` | designer | new project (+ draft job), own projects |
| `POST /jobs/{id}/files`, `DELETE /jobs/{id}/files/{file_id}` | designer | add / remove inputs (DXF, PDF, JPG, PNG) before start |
| `POST /jobs/{id}/start`, `GET /jobs/{id}` | designer | start (needs a DXF), status and files |
| `GET /files/{id}` | owner, admin | download a file (outputs only after approval) |
| `GET /files/{id}/preview` | owner, admin | PNG preview of a DXF, cropped to the drawing (made after upload, then kept) |
| `GET /files/{id}/table` | owner, admin | furniture list (xlsx/csv) as a table |
| `GET /templates/furniture-list.xlsx` / `.csv` | logged in | furniture list template |
| `GET /jobs/{id}/outputs.zip` | owner (when ready), admin | all result files in one zip |
| `POST /admin/jobs/{id}/rebuild` | admin | run the automatic 3D build again |
| `GET /admin/jobs`, `GET /admin/jobs/{id}` | admin | all started jobs, detail |
| `POST /admin/jobs/{id}/outputs` | admin | upload PNG renders, GLB, .blend, FBX |
| `POST /admin/jobs/{id}/status`, `POST /admin/jobs/{id}/approve` | admin | set status; "Mark as ready" after a manual upload |
| `GET /admin/jobs/{id}/inputs.zip` | admin | all inputs as a zip |
| `POST /admin/users`, `GET /admin/users` | admin | add / list designers |

Job status: `draft` → `received` (queued) → `building` → `ready` (or `failed` with a reason). `review` is only used by hand.
Files are stored in `storage/jobs/<job_id>/input/`, `output/` and `previews/` (see `docs/worker_contract.md`).

## Credits

- Surface textures (wood, wood floor, fabric, tiles): [ambientCG](https://ambientcg.com), CC0. Details in
  `api/builder_blender/textures/CREDITS.txt`.
- Real-world material values (steel, chrome, brass, glass, porcelain, marble): [physicallybased.info](https://physicallybased.info), CC0.
- Designed and developed by Aman.
