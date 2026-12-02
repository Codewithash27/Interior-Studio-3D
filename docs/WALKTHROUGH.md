# Interior 3D Studio: walkthrough

How the service works, step by step. The designer uploads and presses Start; the server builds the
3D design by itself (usually in under a minute) and shows it on the website. No admin step is needed.

```
Designer                                   Server (automatic)                       Designer
--------                                   ------------------                       --------
1. Log in                                  4. Reads the drawing (+ furniture list)   6. Status turns Ready
2. "3D Design" -> project name             5. Builds the room and furniture in 3D,   7. See result: 3D model,
3. Upload drawing, PDFs, images,              makes renders, 3D files                   renders, downloads
   optional furniture list -> Start ─────►                                    ─────►
```

---

## 0. Start the app

Two terminals: one for the server, one for the website.

Server (port 8000):
```powershell
cd "D:\New folder\Interior Studio\api"
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

Website (port 3000):
```powershell
cd "D:\New folder\Interior Studio\web"
npm run dev
```

Open http://localhost:3000. Check http://localhost:8000/health: it should say `"status": "ok"` and
`"builder": true` (true = the automatic 3D build is set up; see `BLENDER_PATH` in `.env`).

If port 8000 is taken by another program on your computer, use 8010 for the server and tell the website:
put `NEXT_PUBLIC_API_URL=http://localhost:8010` in `web\.env.local` and restart `npm run dev`.

## 1. Logins

| Who | Email / password | Where it comes from |
|---|---|---|
| Admin | `ADMIN_EMAIL` / `ADMIN_PASSWORD` | the `.env` file (also in `TEST_ACCOUNTS.local.md`) |
| Designer | made by the admin | Admin page -> "Add a designer" |

---

## Part A: the designer

### Step 1: Log in and start a project
Log in at http://localhost:3000. Press **3D Design**, type a name (for example `Kitchen`), press **Continue**.

### Step 2: Upload the files
| Zone | File types | Needed? |
|---|---|---|
| **Drawing** | `.dxf` | yes |
| **Design PDFs** | `.pdf` | optional |
| **Reference images** | `.jpg`, `.jpeg`, `.png` | optional |
| **Furniture list** | `.xlsx` or `.csv` | optional (template: "Template: Excel / CSV" under the zone) |

Click a file to preview it: images and PDFs as they are, the DXF as a drawing picture, the furniture list
as a table. **×** removes a file.

**How furniture is found** (in this order):
1. If a furniture list is uploaded, its rows are used (name, own size, place on the plan, facing, colour).
2. Otherwise the drawing: shapes on a furniture layer with the name written inside (SOFA, BED, WARDROBE,
   COUNTER, TV UNIT, ...), and blocks with a furniture name (e.g. `6FT BY 6FT 3IN BED`).
Walls, doors and windows always come from the drawing.

### Step 3: Press Start
The status screen shows **Received -> Building -> Ready** and refreshes by itself. Usually under a minute.
If it ends in **Needs attention**, the screen says why (for example "No room outline found ...").

### Step 4: See the result
Home shows the project as **Ready** -> open it -> **See result**:
- **Left:** your documents with previews, and "Notes about your drawing" (what was found or skipped).
- **Right:** the 3D model (drag to turn, scroll or pinch to zoom), 7 renders (click to enlarge),
  and **Downloads**: each file, or **Download all (zip)**.
- Above the 3D model: **3D view / Top view / Drawing** (your uploaded plan), and switches for
  **Colours** (off = plain model) and **Furniture** (off = only the room: floor, walls, doors, windows).

| File | Opens in |
|---|---|
| `model.glb` | Windows 3D Viewer, most 3D apps and websites |
| `project.blend` | the editable 3D project |
| `model.fbx` | other design software (SketchUp, 3ds Max, ...) |
| `renders/*.png` | any image viewer |

---

## Part B: the admin (optional)

Log in with the admin login -> **Admin** page.
- **Jobs table:** every started job with its status. Filters: All, Received, Building, In review, Ready, Failed.
- **Add a designer:** email + password (8+ characters).
- **Job page:**
  - input files with previews, **Download all (zip)**;
  - **3D build** box: status, the reason if it failed, notes about the drawing, the build log, **Rebuild**;
  - **Replace results by hand** (only if the automatic result is not good enough): upload renders,
    `model.glb`, `project.blend`, `model.fbx` (same name replaces) and press **Mark as ready**.

---

## Try it with the test pack

`Kitchen_Hall_Test_Pack.zip` (project folder) has a kitchen and a hall: drawing, PDF, reference images,
and `STEPS.txt`. For the master bedroom sample, use `samples\MASTER_BEDROOM_PLAN__ELEVATION__FALSE_CEILING.dxf`
with `samples\MASTER_BEDROOM_FURNITURE_LIST.xlsx`.

## Where things are kept

| What | Where |
|---|---|
| Settings and admin login | `.env` (never commit it) |
| Database | `app.db` |
| Uploads | `storage/jobs/<job>/input/` |
| Results | `storage/jobs/<job>/output/` |
| Build files (room.json, build.log) | `storage/jobs/<job>/build/` |

To start completely fresh: stop the server, delete `app.db` and the `storage` folder, start again.
