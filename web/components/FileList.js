"use client";
// List of uploaded files. Click to preview, × to remove (when allowed).
import { fileSize } from "@/lib/format";

const TAG = { drawing: "DXF", pdf: "PDF", image: "IMG", furniture: "LIST", render: "PNG", model: "3D", project: "3D", fbx: "3D" };

export default function FileList({ files, selectedId, onSelect, onRemove, onDownload }) {
  if (!files.length) return <p className="muted small">No files yet.</p>;
  return (
    <ul className="file-list">
      {files.map((f) => (
        <li
          key={f.id}
          className={`file-row${f.id === selectedId ? " selected" : ""}`}
          onClick={() => onSelect?.(f)}
        >
          <span className="file-tag">{TAG[f.type] || f.type}</span>
          <button
            type="button"
            className="link-btn file-name"
            style={{ textDecoration: "none", color: "inherit", textAlign: "left" }}
            onClick={(e) => { e.stopPropagation(); onSelect?.(f); }}
            title={f.name}
          >
            {f.name}
          </button>
          <span className="file-size">{fileSize(f.size)}</span>
          {onDownload && (
            <button
              type="button"
              className="icon-btn icon-btn-plain"
              aria-label={`Download ${f.name}`}
              title="Download"
              onClick={(e) => { e.stopPropagation(); onDownload(f); }}
            >
              ↓
            </button>
          )}
          {onRemove && (
            <button
              type="button"
              className="icon-btn"
              aria-label={`Remove ${f.name}`}
              title="Remove"
              onClick={(e) => { e.stopPropagation(); onRemove(f); }}
            >
              ×
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}
