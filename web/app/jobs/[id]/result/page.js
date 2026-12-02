"use client";
// Result: the 3D design large on the left; a side panel with tabs (Renders, Documents, Files) on the right.
// Everything fits in about one screen on a laptop; on phones it stacks.
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import FileList from "@/components/FileList";
import FilePreview from "@/components/FilePreview";
import Gallery, { renderTitle } from "@/components/Gallery";
import Header from "@/components/Header";
import Crumbs from "@/components/Crumbs";
import ModelViewer from "@/components/ModelViewer";
import { api, download } from "@/lib/api";
import { dateTime, fileSize } from "@/lib/format";
import { useUser } from "@/lib/useUser";

// Friendly names for the 3D files
const OUTPUTS = [
  { type: "model", label: "3D view model", note: "GLB · opens in most 3D apps" },
  { type: "project", label: "Editable 3D project", note: "Full scene for further design work" },
  { type: "fbx", label: "3D model (FBX)", note: "For other design software" },
];

// Usual render order (see docs/worker_contract.md); other names come last
const RENDER_ORDER = [
  "front", "corner_left", "corner_right", "left_side", "right_side", "back", "top", // automatic build
  "bed_wall", "wardrobe_wall", "window_wall", "wall_d", "ceiling", // hand-made results
];
function renderRank(name) {
  const i = RENDER_ORDER.indexOf(name.replace(/\.png$/i, "").toLowerCase());
  return i === -1 ? RENDER_ORDER.length : i;
}

export default function ResultPage() {
  const user = useUser();
  const router = useRouter();
  const { id } = useParams();
  const [job, setJob] = useState(null);
  const [doc, setDoc] = useState(null);
  const [tab, setTab] = useState("renders");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) return;
    api(`/jobs/${id}`)
      .then((j) => {
        if (j.status !== "ready") return router.replace(`/jobs/${id}`);
        setJob(j);
        setDoc(j.inputs.find((f) => f.type === "drawing") || j.inputs[0] || null);
      })
      .catch((e) => setError(e.message));
  }, [user, id, router]);

  const renders = useMemo(() => {
    const list = job?.outputs.filter((f) => f.type === "render") || [];
    return list.sort((a, b) => renderRank(a.name) - renderRank(b.name) || a.name.localeCompare(b.name));
  }, [job]);
  const model = job?.outputs.find((f) => f.type === "model");
  const files3d = useMemo(
    () => (job ? OUTPUTS.flatMap((o) => job.outputs.filter((f) => f.type === o.type).map((f) => ({ ...o, file: f }))) : []),
    [job]
  );

  async function run(action) {
    setError("");
    try {
      await action();
    } catch (e) {
      setError(e.message);
    }
  }
  const saveAll = () =>
    run(() => {
      const name = (job.project_name || "design").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "");
      return download(`/jobs/${id}/outputs.zip`, `${name || "design"}_3D_design.zip`);
    });
  const save = (file) => run(() => download(`/files/${file.id}`, file.name));

  if (!user) return null;
  const tabs = [
    ["renders", `Renders (${renders.length})`],
    ["documents", `Documents (${job?.inputs.length || 0})`],
    ["files", "Files"],
  ];

  return (
    <>
      <Header user={user} />
      <main className="page">
        <Crumbs current={job?.project_name} />
        <div className="page-head result-head">
          <div>
            <h1>{job?.project_name || "Result"}</h1>
            {job && (
              <p className="muted" style={{ margin: 0 }}>
                <span className="pill pill-ready">Ready</span> · {dateTime(job.finished)}
              </p>
            )}
          </div>
          {job && (
            <button className="btn btn-gold" onClick={saveAll}>↓ Download all (zip)</button>
          )}
        </div>
        {error && <div className="alert alert-bad" role="alert" style={{ marginBottom: 16 }}>{error}</div>}

        {job && (
          <div className="result-grid">
            <section className="card viewer-card">
              {model ? (
                <ModelViewer file={model} drawing={job.inputs.find((f) => f.type === "drawing")} />
              ) : (
                <p className="muted small">No 3D view for this design.</p>
              )}
            </section>

            <aside className="card side-panel">
              <div className="side-tabs" role="tablist" aria-label="Result details">
                {tabs.map(([key, label]) => (
                  <button key={key} role="tab" aria-selected={tab === key} className={tab === key ? "on" : ""} onClick={() => setTab(key)}>
                    {label}
                  </button>
                ))}
              </div>

              <div className="side-body" role="tabpanel">
                {tab === "renders" && (
                  <>
                    <p className="muted small">Click a picture to see it large.</p>
                    <Gallery files={renders} onDownload={save} />
                  </>
                )}

                {tab === "documents" && (
                  <>
                    <FileList files={job.inputs} selectedId={doc?.id} onSelect={setDoc} onDownload={save} />
                    <div className="side-preview">
                      <FilePreview file={doc} title="Preview" />
                    </div>
                    {job.notes?.length > 0 && (
                      <div className="side-notes">
                        <h3>Notes about your drawing</h3>
                        <ul className="notes">{job.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
                      </div>
                    )}
                  </>
                )}

                {tab === "files" && (
                  <>
                    <h3>3D files</h3>
                    <ul className="download-list">
                      {files3d.map(({ label, note, file }) => (
                        <li key={file.id} className="download-row">
                          <span className="file-name">
                            <b>{label}</b>
                            <span className="muted small" style={{ display: "block" }}>{note} · {fileSize(file.size)}</span>
                          </span>
                          <button className="btn btn-ghost btn-small" onClick={() => save(file)} aria-label={`Download ${label}`}>
                            Download
                          </button>
                        </li>
                      ))}
                    </ul>
                    <h3 style={{ marginTop: 18 }}>Renders</h3>
                    <ul className="download-list compact">
                      {renders.map((f) => (
                        <li key={f.id} className="download-row">
                          <span className="file-name">{renderTitle(f.name)} <span className="muted small">· {fileSize(f.size)}</span></span>
                          <button className="icon-btn icon-btn-plain" onClick={() => save(f)} aria-label={`Download ${renderTitle(f.name)}`} title="Download">↓</button>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </div>
            </aside>
          </div>
        )}
      </main>
    </>
  );
}
