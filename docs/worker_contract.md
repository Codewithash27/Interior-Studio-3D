# Worker contract (for later, not built in V1)

Today the admin does this by hand. Later a worker does it automatically.

Input for a job: files in storage/jobs/<job_id>/input/ (DXF, PDFs, reference images).

Steps (later): DXF -> room.json -> build scripts -> renders + GLB + .blend -> storage/jobs/<job_id>/output/ -> status = review.

Expected outputs:
- renders/*.png (named front.png, bed_wall.png, wardrobe_wall.png, window_wall.png, wall_d.png, top.png, ceiling.png)
- model.glb (3D viewer)
- project.blend
- model.fbx (optional)

Status values: received, building, review, ready, failed.
The result is shown to the user only after the admin approves.
