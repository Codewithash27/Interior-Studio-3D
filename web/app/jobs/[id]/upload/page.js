"use client";
// Upload: drop zones, file list with remove, preview panel, Start.
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import DropZone from "@/components/DropZone";
import FileList from "@/components/FileList";
import FilePreview from "@/components/FilePreview";
import Header from "@/components/Header";
import Crumbs from "@/components/Crumbs";
import { api, download } from "@/lib/api";
import { useUser } from "@/lib/useUser";

const ZONES = [
  { type: "drawing", title: "Drawing", tag: "DXF", accept: ".dxf", acceptLabel: "a DXF file",
    hint: "Plan, elevations and ceiling in one DXF", required: true, multiple: false },
  { type: "pdf", title: "Design PDFs", tag: "PDF", accept: ".pdf", acceptLabel: "PDF files",
    hint: "Plans, elevations, ceiling drawings", multiple: true },
  { type: "image", title: "Reference images", tag: "IMG", accept: ".jpg,.jpeg,.png", acceptLabel: "JPG or PNG images",
    hint: "Mood and style pictures (JPG, PNG)", multiple: true },
  { type: "furniture", title: "Furniture list", tag: "LIST", accept: ".xlsx,.csv", acceptLabel: "an Excel (.xlsx) or CSV file",
    hint: "Optional: sizes and places of furniture (Excel or CSV)", multiple: false, templates: true },
];

export default function UploadPage() {
  const user = useUser();
  const router = useRouter();
  const { id } = useParams();
  const [job, setJob] = useState(null);
  const [files, setFiles] = useState([]);
  const [selected, setSelected] = useState(null);
  const [busyZone, setBusyZone] = useState(null);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) return;
    api(`/jobs/${id}`)
      .then((j) => {
        if (j.status !== "draft") return router.replace(`/jobs/${id}`);
        setJob(j);
        setFiles(j.inputs);
      })
      .catch((e) => setError(e.message));
  }, [user, id, router]);

  async function add(zone, list) {
    setError("");
    setBusyZone(zone.type);
    try {
      const form = new FormData();
      list.forEach((f) => form.append("files", f));
      const saved = await api(`/jobs/${id}/files`, { method: "POST", form });
      setFiles((prev) => [...prev, ...saved]);
      setSelected(saved[saved.length - 1]);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyZone(null);
    }
  }

  async function remove(file) {
    setError("");
    try {
      await api(`/jobs/${id}/files/${file.id}`, { method: "DELETE" });
      setFiles((prev) => prev.filter((f) => f.id !== file.id));
      if (selected?.id === file.id) setSelected(null);
    } catch (e) {
      setError(e.message);
    }
  }

  async function getTemplate(ext) {
    try {
      await download(`/templates/furniture-list.${ext}`, `furniture-list.${ext}`);
    } catch (e) {
      setError(e.message);
    }
  }

  async function start() {
    setError("");
    setStarting(true);
    try {
      await api(`/jobs/${id}/start`, { method: "POST" });
      router.push(`/jobs/${id}`);
    } catch (e) {
      setError(e.message);
      setStarting(false);
    }
  }

  if (!user) return null;
  const hasDrawing = files.some((f) => f.type === "drawing");

  return (
    <>
      <Header user={user} />
      <main className="page">
        <Crumbs current={job?.project_name} />
        <div className="page-head">
          <div>
            <h1>{job ? job.project_name : "Upload"}</h1>
            <p className="muted">Add your drawing, design PDFs, reference images and, if you like, a furniture list. Then press Start.</p>
          </div>
        </div>

        {error && <div className="alert alert-bad" role="alert" style={{ marginBottom: 16 }}>{error}</div>}

        <div className="split split-wide">
          <div className="stack">
            <div className="zones">
              {ZONES.map((z) => (
                <div key={z.type}>
                  <DropZone
                    zone={z}
                    busy={busyZone === z.type}
                    onFiles={(list) => add(z, list)}
                    onReject={setError}
                  />
                  {z.templates && (
                    <p className="small muted template-links">
                      Template:{" "}
                      <button type="button" className="link-btn" onClick={() => getTemplate("xlsx")}>Excel</button>
                      {" · "}
                      <button type="button" className="link-btn" onClick={() => getTemplate("csv")}>CSV</button>
                    </p>
                  )}
                </div>
              ))}
            </div>
            <section className="card">
              <div className="section-title">
                <h3>Files</h3>
                <span className="muted small">{files.length} added</span>
              </div>
              <FileList files={files} selectedId={selected?.id} onSelect={setSelected} onRemove={remove} />
            </section>
          </div>
          <section className="card">
            <FilePreview file={selected} />
          </section>
        </div>

        <div className="actions sticky-actions">
          {!hasDrawing && <span className="muted small">Add a drawing (DXF) to start.</span>}
          <button className="btn btn-big" disabled={!hasDrawing || starting || !!busyZone} onClick={start}>
            {starting ? "Starting…" : "Start"}
          </button>
        </div>
      </main>
    </>
  );
}
