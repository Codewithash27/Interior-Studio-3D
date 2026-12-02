"use client";
// A click-or-drop area for one kind of file.
import { useRef, useState } from "react";

export default function DropZone({ zone, busy, onFiles, onReject }) {
  const input = useRef(null);
  const [over, setOver] = useState(false);
  const exts = zone.accept.split(",");

  function take(list) {
    const files = Array.from(list || []);
    const good = files.filter((f) => exts.some((x) => f.name.toLowerCase().endsWith(x)));
    const bad = files.filter((f) => !good.includes(f));
    if (bad.length) onReject(`${bad.map((f) => f.name).join(", ")}: please use ${zone.acceptLabel} here.`);
    if (good.length) onFiles(good);
  }

  return (
    <div
      className={`dropzone${over ? " over" : ""}${busy ? " busy" : ""}`}
      role="button"
      tabIndex={0}
      aria-label={`Add ${zone.title}`}
      onClick={() => input.current?.click()}
      onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), input.current?.click())}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); take(e.dataTransfer.files); }}
    >
      <div className="dz-icon" aria-hidden="true">{zone.tag}</div>
      <div>
        <div className="dz-title">{zone.title}{zone.required && <span className="muted"> · required</span>}</div>
        <div className="muted small">{busy ? "Uploading…" : `${zone.hint}. Drop here or click to choose.`}</div>
      </div>
      <input
        ref={input}
        type="file"
        hidden
        multiple={zone.multiple}
        accept={zone.accept}
        onChange={(e) => { take(e.target.files); e.target.value = ""; }}
      />
    </div>
  );
}
