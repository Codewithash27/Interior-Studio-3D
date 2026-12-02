"use client";
// Admin job detail: input files (preview, zip), automatic 3D build (log, rebuild), manual results, status.
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import DropZone from "@/components/DropZone";
import FileList from "@/components/FileList";
import FilePreview from "@/components/FilePreview";
import Header from "@/components/Header";
import StatusPill, { ADMIN_LABEL } from "@/components/StatusPill";
import { api, download, uploadWithProgress } from "@/lib/api";
import { dateTime } from "@/lib/format";
import { useUser } from "@/lib/useUser";

// Output files the admin uploads (see docs/worker_contract.md)
const OUTPUT_ZONES = [
  { type: "render", title: "Renders", tag: "PNG", accept: ".png", acceptLabel: "PNG images",
    hint: "front.png, bed_wall.png, top.png … (same name replaces)", multiple: true },
  { type: "model", title: "3D view model", tag: "GLB", accept: ".glb", acceptLabel: "a .glb file",
    hint: "Saved as model.glb, shown in the 3D viewer", multiple: false },
  { type: "project", title: "Editable project", tag: "PRJ", accept: ".blend", acceptLabel: "a .blend file",
    hint: "Saved as project.blend", multiple: false },
  { type: "fbx", title: "FBX model (optional)", tag: "FBX", accept: ".fbx", acceptLabel: "a .fbx file",
    hint: "Saved as model.fbx", multiple: false },
];
const MANUAL_STATUSES = ["received", "building", "review", "failed"];

export default function AdminJobPage() {
  const user = useUser({ admin: true });
  const { id } = useParams();
  const [job, setJob] = useState(null);
  const [selected, setSelected] = useState(null);
  const [upload, setUpload] = useState(null); // { zone, percent }
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(() => api(`/admin/jobs/${id}`).then(setJob).catch((e) => setError(e.message)), [id]);

  useEffect(() => {
    if (user) load();
  }, [user, load]);

  // while the 3D design is being built, refresh every few seconds
  const waiting = job && ["received", "building"].includes(job.status);
  useEffect(() => {
    if (!waiting) return;
    const timer = setInterval(load, 4000);
    return () => clearInterval(timer);
  }, [waiting, load]);

  // run an action, show its error, reload the job
  async function run(action, done) {
    setError("");
    setNotice("");
    setBusy(true);
    try {
      await action();
      await load();
      if (done) setNotice(done);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  function addOutputs(zone, files) {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    setUpload({ zone: zone.type, percent: 0 });
    run(
      () => uploadWithProgress(`/admin/jobs/${id}/outputs`, form, (percent) => setUpload({ zone: zone.type, percent })),
      `${files.length} file${files.length === 1 ? "" : "s"} uploaded.`
    ).finally(() => setUpload(null));
  }

  function removeOutput(file) {
    if (!confirm(`Remove ${file.name}?`)) return;
    run(() => api(`/jobs/${id}/files/${file.id}`, { method: "DELETE" }), `${file.name} removed.`);
  }

  function setStatus(status) {
    if (job.status === "ready" && !confirm("This job is ready. Changing the status hides the result from the designer again. Continue?")) return;
    run(() => api(`/admin/jobs/${id}/status`, { method: "POST", body: { status } }), `Status set to ${ADMIN_LABEL[status]}.`);
  }

  function rebuild() {
    if (job.status === "ready" && !confirm("Build the 3D design again? The current result is replaced when the new one is ready.")) return;
    run(() => api(`/admin/jobs/${id}/rebuild`, { method: "POST" }), "Rebuild started.");
  }

  function markReady() {
    if (!confirm("Mark this job as ready? The designer will see the uploaded results right away.")) return;
    run(() => api(`/admin/jobs/${id}/approve`, { method: "POST" }), "Marked as ready. The designer can now see the result.");
  }

  async function save(path, name) {
    setError("");
    try {
      await download(path, name);
    } catch (e) {
      setError(e.message);
    }
  }

  if (!user) return null;
  const renders = job?.outputs.filter((f) => f.type === "render") || [];
  const hasModel = job?.outputs.some((f) => f.type === "model");
  const canMarkReady = job && job.status !== "ready" && job.outputs.length > 0;

  return (
    <>
      <Header user={user} />
      <main className="page">
        <Link href="/admin" className="back-link">← All jobs</Link>
        <div className="page-head">
          <div>
            <h1>{job ? `#${job.id} · ${job.project_name}` : "Job"}</h1>
            {job && <p className="muted">{job.user_email} · <StatusPill status={job.status} admin /></p>}
          </div>
        </div>

        {error && <div className="alert alert-bad" role="alert" style={{ marginBottom: 16 }}>{error}</div>}
        {notice && <div className="alert alert-ok" role="status" style={{ marginBottom: 16 }}>{notice}</div>}

        {job && (
          <div className="split">
            {/* Left: what the designer sent */}
            <div className="stack">
              <section className="card">
                <div className="section-title">
                  <h2>Input files</h2>
                  <button
                    className="btn btn-small"
                    disabled={!job.inputs.length}
                    onClick={() => save(`/admin/jobs/${id}/inputs.zip`, `job_${id}_inputs.zip`)}
                  >
                    ↓ Download all (zip)
                  </button>
                </div>
                <FileList
                  files={job.inputs}
                  selectedId={selected?.id}
                  onSelect={setSelected}
                  onDownload={(f) => save(`/files/${f.id}`, f.name)}
                />
              </section>
              <section className="card">
                <FilePreview file={selected} />
              </section>
            </div>

            {/* Right: status, results, approve */}
            <div className="stack">
              <section className="card">
                <h2>Status</h2>
                <dl className="facts">
                  <dt>Created</dt><dd>{dateTime(job.created)}</dd>
                  <dt>Started</dt><dd>{dateTime(job.started) || "—"}</dd>
                  <dt>Finished</dt><dd>{dateTime(job.finished) || "—"}</dd>
                </dl>
                {job.status === "draft" ? (
                  <p className="muted small" style={{ marginTop: 12 }}>The designer has not pressed Start yet.</p>
                ) : (
                  <div className="status-buttons" style={{ marginTop: 14 }}>
                    {MANUAL_STATUSES.map((s) => (
                      <button
                        key={s}
                        className={`tab${job.status === s ? " active" : ""}`}
                        disabled={busy || job.status === s}
                        onClick={() => setStatus(s)}
                      >
                        {ADMIN_LABEL[s]}
                      </button>
                    ))}
                  </div>
                )}
              </section>

              {job.status !== "draft" && (
                <section className="card approve-box">
                  <div className="section-title">
                    <h2>3D build</h2>
                    <StatusPill status={job.status} admin />
                  </div>
                  {["received", "building"].includes(job.status) && (
                    <p>The 3D design is being built automatically. This page refreshes by itself.</p>
                  )}
                  {job.status === "ready" && (
                    <p>
                      Ready since {dateTime(job.finished)}. The designer can see the result.{" "}
                      <Link href={`/jobs/${id}/result`}>Open the result page</Link>
                    </p>
                  )}
                  {job.status === "failed" && (
                    <div className="alert alert-bad" role="alert">Build failed: {job.error || "no reason recorded"}</div>
                  )}
                  {job.notes?.length > 0 && (
                    <>
                      <h3 style={{ marginTop: 12 }}>Notes about the drawing</h3>
                      <ul className="notes">{job.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
                    </>
                  )}
                  {job.build_log?.length > 0 && (
                    <details style={{ marginTop: 12 }}>
                      <summary className="small">Build log ({job.build_log.length} lines)</summary>
                      <pre className="log">{job.build_log.join("\n")}</pre>
                    </details>
                  )}
                  <div className="actions" style={{ justifyContent: "flex-start", marginTop: 14 }}>
                    <button
                      className="btn btn-small"
                      disabled={busy || !job.builder_ready || ["received", "building"].includes(job.status)}
                      onClick={rebuild}
                      title={job.builder_ready ? "" : "The automatic 3D build is not set up on the server"}
                    >
                      Rebuild
                    </button>
                    {!job.builder_ready && <span className="muted small">Automatic 3D build is not set up on the server.</span>}
                  </div>
                </section>
              )}

              {job.status !== "draft" && (
                <section className="card">
                  <h2>Replace results by hand</h2>
                  <p className="muted small">
                    Only needed if the automatic build is not good enough. Upload files with the same name to replace them,
                    then press “Mark as ready”.
                  </p>
                  <div className="zones">
                    {OUTPUT_ZONES.map((z) => (
                      <div key={z.type}>
                        <DropZone
                          zone={z}
                          busy={upload?.zone === z.type}
                          onFiles={(files) => addOutputs(z, files)}
                          onReject={setError}
                        />
                        {upload?.zone === z.type && (
                          <div className="progress" aria-label="Upload progress"><span style={{ width: `${upload.percent}%` }} /></div>
                        )}
                      </div>
                    ))}
                  </div>
                  <h3 style={{ marginTop: 20 }}>Uploaded ({job.outputs.length})</h3>
                  <FileList
                    files={job.outputs}
                    selectedId={selected?.id}
                    onSelect={(f) => f.type === "render" && setSelected(f)}
                    onDownload={(f) => save(`/files/${f.id}`, f.name)}
                    onRemove={removeOutput}
                  />
                  {job.status !== "ready" && (
                    <div className="actions" style={{ justifyContent: "flex-start", marginTop: 14 }}>
                      <button className="btn btn-small" disabled={!canMarkReady || busy} onClick={markReady}>
                        Mark as ready
                      </button>
                      <span className="muted small">
                        {renders.length} render{renders.length === 1 ? "" : "s"} · {hasModel ? "3D model uploaded" : "no 3D model yet"}
                      </span>
                    </div>
                  )}
                </section>
              )}
            </div>
          </div>
        )}
      </main>
    </>
  );
}
