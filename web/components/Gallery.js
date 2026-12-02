"use client";
// Renders gallery: thumbnails, click to enlarge, arrows / Esc in the large view.
import { useCallback, useEffect, useState } from "react";
import { apiBlob } from "@/lib/api";

// "bed_wall.png" -> "Bed wall"
export function renderTitle(name) {
  const base = name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim();
  return base.charAt(0).toUpperCase() + base.slice(1);
}

export default function Gallery({ files, onDownload }) {
  const [urls, setUrls] = useState({}); // file id -> object URL
  const [open, setOpen] = useState(null); // index of the enlarged render

  useEffect(() => {
    let cancelled = false;
    const made = [];
    files.forEach((f) =>
      apiBlob(`/files/${f.id}`)
        .then((blob) => {
          if (cancelled) return;
          const url = URL.createObjectURL(blob);
          made.push(url);
          setUrls((u) => ({ ...u, [f.id]: url }));
        })
        .catch(() => {})
    );
    return () => {
      cancelled = true;
      made.forEach((u) => URL.revokeObjectURL(u));
    };
  }, [files]);

  const move = useCallback((step) => setOpen((i) => (i + step + files.length) % files.length), [files.length]);

  useEffect(() => {
    if (open === null) return;
    function onKey(e) {
      if (e.key === "Escape") setOpen(null);
      if (e.key === "ArrowRight") move(1);
      if (e.key === "ArrowLeft") move(-1);
    }
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [open, move]);

  if (!files.length) return <p className="muted small">No renders for this design.</p>;
  const current = open !== null ? files[open] : null;

  return (
    <>
      <div className="gallery">
        {files.map((f, i) => (
          <button key={f.id} className="thumb" onClick={() => setOpen(i)} aria-label={`Enlarge ${renderTitle(f.name)}`}>
            {urls[f.id] ? <img src={urls[f.id]} alt="" /> : <span>Loading…</span>}
            <span className="thumb-label">{renderTitle(f.name)}</span>
          </button>
        ))}
      </div>

      {current && (
        <div className="lightbox" role="dialog" aria-modal="true" aria-label={renderTitle(current.name)} onClick={() => setOpen(null)}>
          <div className="lightbox-in" onClick={(e) => e.stopPropagation()}>
            <img src={urls[current.id]} alt={renderTitle(current.name)} />
            <div className="lightbox-bar">
              <span>{renderTitle(current.name)} · {open + 1} of {files.length}</span>
              <span className="lightbox-btns">
                {files.length > 1 && (
                  <>
                    <button className="btn btn-ghost btn-small" onClick={() => move(-1)} aria-label="Previous render">←</button>
                    <button className="btn btn-ghost btn-small" onClick={() => move(1)} aria-label="Next render">→</button>
                  </>
                )}
                {onDownload && (
                  <button className="btn btn-ghost btn-small" onClick={() => onDownload(current)}>↓ Download</button>
                )}
                <button className="btn btn-small" onClick={() => setOpen(null)} autoFocus>Close</button>
              </span>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
