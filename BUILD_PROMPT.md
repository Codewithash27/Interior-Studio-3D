Build Interior 3D Studio V1 in this folder. First read CLAUDE.md, PRD.md and docs/worker_contract.md.
Stack: Next.js (frontend, folder web/), FastAPI (backend, folder api/), SQLite for now, local file storage in ./storage.
Work in phases. After each phase run and test it, tell me in 5 lines what works, then wait for my OK.

Phase 1: Project setup. Folders web/ and api/, README with run commands, .env handling. Show a health check.
Phase 2: Backend. Users (admin from .env), login with hashed passwords and a token, projects, jobs, file upload with type and size checks,
         status changes, admin routes from PRD section 9. A user can only see their own jobs. Add basic tests.
Phase 3: Frontend screens: Login, Home, Upload (drop zones for drawing, PDFs, reference images, file list, remove button),
         Status (progress steps), Result (split view). Warm ivory and brass look, clean, mobile friendly.
         Never write AI, Claude or Blender in any text.
Phase 4: Previews. PDFs and images show in the upload preview panel. For a DXF, the server makes a PNG preview using ezdxf and matplotlib
         (crop to the drawing area). Test with samples/MASTER_BEDROOM_PLAN__ELEVATION__FALSE_CEILING.dxf.
Phase 5: Result screen. Left: the uploaded documents with previews. Right: renders gallery with a click-to-enlarge view
         and a 3D viewer for a GLB file (model-viewer). Download buttons for each output file.
Phase 6: Admin page. Jobs table, job detail, download all input files as a zip, upload outputs (renders, model.glb, project.blend, model.fbx),
         change status, Approve. The user sees the result only after Approve.
Phase 7: End-to-end test with the sample files: login, upload, start, admin uploads dummy outputs, approve, user sees the result.
         Write a short README for how to run it and how to deploy it later.

Do not add an agent, themes, payment, or any real 3D processing. Do not install or run Blender.
