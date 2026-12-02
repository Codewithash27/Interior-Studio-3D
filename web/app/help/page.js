"use client";
// Help & templates: how it works, which files to upload, how to name furniture, the furniture list template.
import Link from "next/link";
import { useState } from "react";
import Header from "@/components/Header";
import { download } from "@/lib/api";
import { useUser } from "@/lib/useUser";

const STEPS = [
  ["Upload", "Press “3D Design”, give the project a name and drop your files into the zones."],
  ["Start", "Press Start. Your room is built in 3D, usually within a minute."],
  ["See and download", "Turn the 3D model, look from above, switch colours or furniture off, and download every file."],
];

const FILES = [
  ["Drawing", "DXF", "Required. Plan (and elevations) of one room."],
  ["Design PDFs", "PDF", "Optional. For your reference; shown next to the 3D design."],
  ["Reference images", "JPG, PNG", "Optional. Mood and style pictures."],
  ["Furniture list", "XLSX, CSV", "Optional. Sizes and places of the furniture; used instead of the furniture in the drawing."],
];

const TIPS = [
  "Draw the room's inside walls as a closed outline on a layer whose name contains WALL (with the outer wall line around it).",
  "Draw door swings as arcs next to the wall, and windows as lines on a layer whose name contains WINDOW.",
  "Draw each piece of furniture as a closed shape on a FURNITURE layer and write its name inside: SOFA, BED, WARDROBE, COUNTER, TV UNIT, WC, SHOWER…",
  "Furniture hung on the wall (wall cabinets, TV, mirror) can be drawn dashed.",
  "One drawing builds one room. For a bedroom with its toilet, make two projects for now.",
];

export default function HelpPage() {
  const user = useUser();
  const [error, setError] = useState("");

  async function template(ext) {
    setError("");
    try {
      await download(`/templates/furniture-list.${ext}`, `furniture-list.${ext}`);
    } catch (e) {
      setError(e.message);
    }
  }

  if (!user) return null;

  return (
    <>
      <Header user={user} />
      <main className="page stack">
        <div className="page-head" style={{ marginBottom: 0 }}>
          <div>
            <h1>Help & templates</h1>
            <p className="muted" style={{ margin: 0 }}>Everything you need to get a good 3D design from your drawing.</p>
          </div>
          <Link href="/?new=1" className="btn btn-gold">+ New 3D design</Link>
        </div>

        <section className="help-steps">
          {STEPS.map(([title, text], i) => (
            <div key={title} className="card help-step">
              <span className="help-num">{i + 1}</span>
              <h3>{title}</h3>
              <p className="muted small" style={{ margin: 0 }}>{text}</p>
            </div>
          ))}
        </section>

        <div className="split">
          <section className="card">
            <h2>Files you can upload</h2>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr><th>Zone</th><th>Type</th><th>What for</th></tr>
                </thead>
                <tbody>
                  {FILES.map(([zone, type, what]) => (
                    <tr key={zone}>
                      <td><b>{zone}</b></td>
                      <td className="muted">{type}</td>
                      <td style={{ whiteSpace: "normal" }}>{what}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="card">
            <h2>Furniture list template</h2>
            <p className="muted">
              One row per piece of furniture: name, its own width and depth, height (optional), where it stands on the plan
              (distance from the left and bottom inside walls), which way it faces, and a colour (optional).
              The Excel file has a “How to fill” sheet.
            </p>
            {error && <div className="alert alert-bad" role="alert" style={{ marginBottom: 12 }}>{error}</div>}
            <div className="actions" style={{ justifyContent: "flex-start" }}>
              <button className="btn" onClick={() => template("xlsx")}>↓ Excel template</button>
              <button className="btn btn-ghost" onClick={() => template("csv")}>↓ CSV template</button>
            </div>
          </section>
        </div>

        <section className="card">
          <h2>Tips for your drawing</h2>
          <ul className="notes" style={{ color: "var(--ink-2)" }}>
            {TIPS.map((t) => <li key={t}>{t}</li>)}
          </ul>
        </section>
      </main>
    </>
  );
}
