# Phase 8 plan: automatic 3D build (no admin approval)

Status: **approved** (decisions in §10). **Done: 8a-8g.** The 3D design is built automatically after Start.

## 1. Goal

The designer uploads files and presses **Start**. The server builds the 3D model by itself
and shows it on the result page, usually within about a minute. No admin step, no approval.

Look: solid-colour 3D with real furniture shapes (sofa with arms and cushions, cabinets with
doors and handles, bed with headboard and pillows). No realistic lighting or themes.

## 2. New flow

```
Designer: upload (drawing + optional furniture list + PDFs + images) -> Start
Server:   status "Building"
          1. read the DXF            -> room outline, doors, windows, furniture (name, place, size)
          2. read the furniture list -> add / correct furniture (if uploaded)
          3. write room.json         (one simple description of the room)
          4. Blender (in background) -> builds the room + furniture from room.json
                                     -> model.glb, project.blend, model.fbx, renders/*.png
          status "Ready" (or "Failed" with a short reason)
Designer: result page shows the 3D model, renders, downloads + "Download all (zip)" (screen built in Phase 5)
Admin:    can watch jobs, see the build log, press Rebuild, or upload files by hand as a fallback
```

Status steps the designer sees: **Received -> Building -> Ready** (same three as today).

## 3. Rules that change (need your OK)

| File | Today | After Phase 8 |
|---|---|---|
| `CLAUDE.md` | "3D build is MANUAL. Do NOT install or run Blender in this project." | "The server builds the 3D model with Blender in the background (path in `.env`)." |
| `CLAUDE.md`, `PRD.md` §5, §10 | "Result shown only after admin approval." | "Result shown as soon as the build finishes. Admin can rebuild or replace files." |
| `PRD.md` §4 | Automatic build is out of scope | Automatic build in scope; still no agent, themes or payment |

UI text still never mentions the tools behind it ("3D design" only).

## 4. Where furniture comes from

### 4.1 From the DXF (main way)
The reader looks for, in this order:
1. **Blocks with a furniture name**, e.g. `6FT BY 6FT 3IN BED`, `SOFA_3SEATER`, `WARDROBE`.
2. **Closed shapes on a furniture layer** (layer name contains `FURNITURE`/`FURN`) with a
   **text label inside or pointing to it** (label text or leader), e.g. `SIDE TABLE`.
3. Size comes from the shape in the drawing; height from a default per furniture type
   (table in §6), or from the elevation if one is found.

Rooms: the largest closed outline on a walls layer, or wall lines; doors and windows from layers
or blocks named `DOOR`/`WINDOW`. Room size texts like `4.23 X 3.03` are used to check the scale.

### 4.2 Furniture list (backup, new upload zone)
A small Excel (`.xlsx`) or `.csv` file. A template is downloadable from the upload screen.

| item | width_mm | depth_mm | height_mm | x_mm | y_mm | rotation | colour |
|---|---|---|---|---|---|---|---|
| sofa 3 seater | 2300 | 950 | 850 | 300 | 900 | 90 | taupe |
| tv unit | 1900 | 450 | 500 | 4500 | 1100 | 270 | oak |

- `x_mm`, `y_mm`: corner position from the room's bottom-left inside corner (simple to measure on the plan).
- Empty `height_mm` or `colour`: defaults are used.
- If the list is uploaded, it **wins** over furniture read from the DXF (the DXF still gives the walls).

### 4.3 Ready-made 3D furniture (later, not in Phase 8)
Uploading GLB/OBJ models of real products to place in the room. Planned for a later phase.

### 4.4 Honest limits
- Works well when furniture has **names** (blocks or labels), like the kitchen and hall test files.
- Drawings where furniture is only lines without names: the room (walls, doors, windows) is built,
  furniture is not; the designer can add a furniture list.
- Drawings with plan + elevations + ceiling in one file (like the master bedroom sample): the plan
  area has to be found first. Phase 8 targets the kitchen and hall files fully, and the bedroom
  sample as far as its labels allow; the build log says what was found and what was skipped.
- Unknown furniture names become a simple neutral block of the right size, so nothing is lost.

## 5. room.json (the one format between the steps)

```json
{
  "name": "Kitchen",
  "units": "mm",
  "height": 2700,
  "outline": [[0, 0], [3600, 0], [3600, 3000], [0, 3000]],
  "wall_thickness": 150,
  "openings": [
    {"type": "door", "wall": 0, "from": 1200, "to": 2100, "height": 2100},
    {"type": "window", "wall": 2, "from": 1200, "to": 2400, "sill": 900, "height": 1200}
  ],
  "furniture": [
    {"type": "fridge", "label": "FRIDGE", "x": 0, "y": 0, "w": 700, "d": 650, "h": 1900,
     "z": 0, "rotation": 0, "colour": "#d9d9d6", "source": "dxf"}
  ],
  "palette": {"walls": "#efe9df", "floor": "#d8c7a8"},
  "notes": ["2 labels not matched: 'PACK', 'GDFG'"]
}
```

## 6. Furniture library (built in Blender from code, no downloads)

| Type | Matches names like | Default height | Shape |
|---|---|---|---|
| sofa / armchair | SOFA, COUCH, SEATER, ARMCHAIR, CHAIR | 850 | base, back, arms, seat cushions, legs |
| bed | BED, KING, QUEEN | 450 (+ headboard 1100) | frame, mattress, pillows, headboard |
| wardrobe / tall unit | WARDROBE, ALMIRAH, CLOSET, OVEN TOWER | 2100 | body with door panels, handles |
| base cabinet / counter / island | COUNTER, BASE, ISLAND, VANITY | 900 | body, worktop, door panels, plinth |
| wall cabinet | WALL CABINET, OVERHEAD | 700 at 1500 up | body with doors |
| fridge | FRIDGE, REFRIGERATOR | 1900 | body, two doors, handle |
| sink / hob | SINK, HOB, COOKTOP | on the counter | inset basin / black top with burners |
| table (coffee, side, dining, study, dressing) | TABLE, DESK, DRESSING | 420-750 by type | top + legs |
| stool | STOOL | 650 | seat + legs |
| TV unit / TV | TV UNIT, TV | 500 / panel at 900 | low unit / thin screen |
| bookshelf | SHELF, BOOKSHELF, RACK | 2000 | frame with shelves |
| rug | RUG, CARPET | 15 | thin slab |
| plant / lamp / light | PLANT, LAMP, LIGHT | 1300 / 1600 | pot + leaves / pole + shade |
| curtain | CURTAIN | full height | folded panel |
| anything else | - | 750 | neutral block, logged |

Doors get a frame and leaf; windows a frame, glass and (if named) blinds or shutters.

## 7. Work steps (each one run, tested and shown to you before the next)

| Step | What | Done when |
|---|---|---|
| **8a** Rules + settings | Update `CLAUDE.md` and `PRD.md`; add `BLENDER_PATH`, `BUILD_TIMEOUT_S` to `.env.example`; add the furniture-list upload type (`.xlsx`, `.csv`) with checks; downloadable template | Tests pass; furniture list uploads and previews as a table |
| **8b** DXF reader | `api/app/builder/dxf_reader.py`: DXF -> room.json (outline, openings, furniture, notes) | Kitchen and hall give the right room and all furniture; bedroom sample gives the room and the labelled items it can find; tests |
| **8c** Furniture list reader | `furniture_list.py`: xlsx/csv -> furniture entries, merged into room.json | Template file round-trips; bad rows give clear messages; tests |
| **8d** Blender builder | `api/builder_blender/build_room.py` (runs inside Blender, reads only room.json): room + furniture library + `model.glb` + `project.blend` + `model.fbx` + 6 renders (front, 4 walls, top) | Kitchen and hall build in about a minute; renders look like the reference style; GLB opens in the website viewer |
| **8e** Automatic jobs | On Start: status Building, a background runner (one job at a time, time limit) runs 8b -> 8c -> 8d, registers the outputs, sets Ready or Failed with a reason; build log saved | Upload + Start -> Ready with no admin action; a broken drawing ends as Failed, not stuck |
| **8f** Screens | Designer: no approval wait; clear "Building your 3D design" and "Failed" messages; "Download all (zip)" on the result page. Admin: build log, Rebuild button, manual upload kept as a fallback; Approve removed | Browser test of both screens, desktop and phone |
| **8g** End-to-end + docs | Kitchen and hall from the test pack, the bedroom sample, a furniture list; update README, WALKTHROUGH, STEPS | All three run from upload to result in the browser; docs updated |

## 8. Safety and limits

- Blender only ever gets the generated room.json, never a user file or user code.
- Builds run one at a time, with a time limit (`BUILD_TIMEOUT_S`, default 300 s) and their own folder.
- Upload checks stay (type, size, content); furniture lists are read as data only (no formulas run).
- A user still sees only their own jobs and files.

## 9. Deploy later

The server needs Blender installed (Linux, background mode, no screen needed) and its path in `.env`.
On a small server, builds queue one after another; a bigger server or a separate build machine can be added later.

## 10. Decisions (agreed)

1. `CLAUDE.md` and `PRD.md` rules changed as in §3.
2. The admin page keeps a manual upload to replace a result by hand (fallback).
3. Furniture list: Excel (`.xlsx`) and CSV both.
4. Added: `model.fbx` export and a "Download all (zip)" button on the result page.
