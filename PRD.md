# PRD: Interior 3D Studio (V1 + Phase 8 automatic build)

## 1. Goal
A designer uploads drawings and gets a 3D design back automatically. The product does Upload and 3D Result.

## 2. Users
- Designer: upload files, see progress, view and download the 3D result.
- Admin: see all jobs and build logs, rebuild a job, or replace result files by hand (fallback).

## 3. In scope (V1)
- Login
- Home with a "3D Design" button
- Upload screen with file preview
- Status screen
- Result screen: uploaded documents on the left, 3D design on the right, with download
- Admin page: job list, files, build log, rebuild, manual upload of outputs (fallback)
- Automatic 3D build after Start (Phase 8, docs/PHASE8_PLAN.md)
- Optional furniture list upload (Excel .xlsx or .csv) with a downloadable template

## 4. Out of scope (V2 and later)
- Requirement agent, missing-measurement questions, checks for wrong values
- Theme and colour variants
- Payment, many room types, team accounts

The user uploads correct and complete files. Furniture is read from named blocks/labels in the DXF or from the furniture list. UI text must not mention the tools used behind it.

## 5. User flow
1. Login. 2. Click "3D Design". 3. Upload files (preview beside them). 4. Click "Start": a job is created.
5. Status: Received, Building, Ready (the server builds the 3D model by itself). 6. Click "See result".
7. Left: uploaded documents. Right: 3D design (renders and a 3D viewer). Download buttons and "Download all (zip)".

## 6. Screens
- Login: email, password
- Home: project list, "3D Design" button
- Upload: drop zones, file list, preview panel, Start button
- Status: progress bar, current step, time
- Result: split view, renders gallery, 3D viewer, downloads
- Admin: jobs table, job detail, build log, Rebuild, upload outputs (fallback)

## 7. Files
Input: drawing (DXF; DWG converted to DXF), design PDFs, reference images (JPG, PNG), furniture list (XLSX, CSV; optional).
Output: renders (PNG), 3D viewer model (GLB), editable project (.blend), other (FBX).
Previews: PDF and images show directly. DXF is converted to an image on the server (ezdxf + matplotlib).
The furniture list shows as a table.

## 8. Data
- users: id, email, password hash, role
- projects: id, user id, name, created
- jobs: id, project id, status, started, finished, approved by (manual fallback only)
- files: id, job id, kind (input or output), name, path, size
Job status: received, building, review, ready, failed.

## 9. API
- POST /auth/login
- POST /projects, GET /projects
- POST /jobs/{id}/files (upload)
- POST /jobs/{id}/start
- GET /jobs/{id} (status and files)
- Admin: GET /admin/jobs, POST /admin/jobs/{id}/outputs, POST /admin/jobs/{id}/rebuild

## 10. Build flow behind the screen
- Automatic (Phase 8): after Start the server reads the DXF and the furniture list, writes room.json, and runs
  the 3D build in the background (one job at a time, time limit). Outputs go to storage/jobs/<id>/output/
  (see docs/worker_contract.md), then status = ready and the user sees the result. No approval step.
- Fallback: the admin can rebuild a job, or upload result files by hand.

## 11. Tech
Frontend Next.js; backend FastAPI; database SQLite for development, PostgreSQL later; file storage local folder first, cloud storage later;
3D viewer model-viewer or Three.js. Secrets stay in .env on the server.

## 12. Risks
- Scripts are proven on one drawing only: test 2 to 3 more drawings first.
- Confidential client files: private storage, terms, delete after a set time.
- Reference renders belong to others: get permission before using them as samples.

## 13. Milestones
1. Frontend screens with dummy data. 2. Backend: login, upload, jobs, admin. 3. Manual flow end to end with the sample bedroom.
4. Test with 2 to 3 more drawings. 5. Automatic build (Phase 8: kitchen, hall, bedroom sample, furniture list).
