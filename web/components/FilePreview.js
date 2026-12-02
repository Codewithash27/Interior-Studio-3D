"use client";
// Preview panel for one file: images and PDFs as they are, DXF drawings as a server-made PNG,
// furniture lists as a table.
import { useEffect, useState } from "react";
import { api, apiBlob } from "@/lib/api";

function previewPath(file) {
  if (file.type === "drawing") return `/files/${file.id}/preview`;
  return `/files/${file.id}`;
}

export default function FilePreview({ file, title = "Preview" }) {
  const [url, setUrl] = useState(null);
  const [table, setTable] = useState(null);
  const [state, setState] = useState("idle"); // idle | loading | ready | error
  const [error, setError] = useState("");

  useEffect(() => {
    if (!file) return;
    let objectUrl = null;
    let cancelled = false;
    setUrl(null);
    setTable(null);
    setState("loading");
    const fail = (e) => {
      if (cancelled) return;
      setError(e.message);
      setState("error");
    };

    if (file.type === "furniture") {
      api(`/files/${file.id}/table`)
        .then((t) => !cancelled && (setTable(t), setState("ready")))
        .catch(fail);
    } else {
      apiBlob(previewPath(file))
        .then((blob) => {
          if (cancelled) return;
          // force the right type so the browser shows PDFs inline
          const type = file.type === "pdf" ? "application/pdf" : blob.type;
          objectUrl = URL.createObjectURL(new Blob([blob], { type }));
          setUrl(objectUrl);
          setState("ready");
        })
        .catch(fail);
    }
    return () => {
      cancelled = true;
      // free the old file a bit later: the PDF viewer may still be reading it
      if (objectUrl) setTimeout(() => URL.revokeObjectURL(objectUrl), 5000);
    };
  }, [file]);

  const ready = file && state === "ready";

  return (
    <div className="preview">
      <div className="section-title">
        <h3>{title}</h3>
        {file && url && (
          <a className="small" href={url} target="_blank" rel="noopener noreferrer">Open full size</a>
        )}
      </div>
      {file && <p className="muted small file-name" title={file.name}>{file.name}</p>}
      <div className="preview-body">
        {!file && <Note>Select a file to preview it here.</Note>}
        {file && state === "loading" && (
          <Note>{file.type === "drawing" ? "Preparing the drawing preview…" : "Loading preview…"}</Note>
        )}
        {file && state === "error" && <Note>{error || "No preview available for this file."}</Note>}
        {ready && table && <FurnitureTable table={table} />}
        {ready && url && file.type === "pdf" && <iframe src={url} title={file.name} />}
        {ready && url && file.type !== "pdf" && <img src={url} alt={`Preview of ${file.name}`} />}
      </div>
    </div>
  );
}

function FurnitureTable({ table }) {
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>{table.columns.map((c, i) => <th key={i}>{c}</th>)}</tr>
        </thead>
        <tbody>
          {table.rows.map((r, i) => (
            <tr key={i}>{r.map((v, j) => <td key={j}>{v}</td>)}</tr>
          ))}
        </tbody>
      </table>
      <p className="muted small" style={{ padding: "8px 4px" }}>
        {table.rows.length} item{table.rows.length === 1 ? "" : "s"}{table.truncated ? " (first 500 shown)" : ""}
      </p>
    </div>
  );
}

function Note({ children }) {
  return <p className="muted small" style={{ padding: 20, textAlign: "center" }}>{children}</p>;
}
