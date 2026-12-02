"use client";
// Home: the designer's projects as cards (with a picture once ready) and the "3D Design" button.
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import Header from "@/components/Header";
import StatusPill from "@/components/StatusPill";
import { api, apiBlob } from "@/lib/api";
import { dateTime, jobLink } from "@/lib/format";
import { useUser } from "@/lib/useUser";

export default function HomePage() {
  return (
    <Suspense fallback={null}>
      <Home />
    </Suspense>
  );
}

function Home() {
  const user = useUser();
  const router = useRouter();
  const params = useSearchParams();
  const [projects, setProjects] = useState(null);
  const [showNew, setShowNew] = useState(false);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (params.get("new")) setShowNew(true); // "New 3D design" in the menu
  }, [params]);

  useEffect(() => {
    if (!user) return;
    api("/projects").then(setProjects).catch((e) => setError(e.message));
  }, [user]);

  async function create(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const p = await api("/projects", { method: "POST", body: { name } });
      router.push(`/jobs/${p.job_id}/upload`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  if (!user) return null;
  const ready = projects?.filter((p) => p.status === "ready").length || 0;
  const filter = params.get("filter") || "";
  const FILTERS = { "": "All projects", active: "In progress", ready: "Ready designs" };
  const shown = (projects || []).filter((p) =>
    filter === "ready" ? p.status === "ready" : filter === "active" ? p.status !== "ready" : true
  );

  return (
    <>
      <Header user={user} />
      <main className="page stack">
        <section className="card hero">
          <div>
            <h1>Your 3D designs</h1>
            <p>Upload your drawings and your room is built in 3D for you.</p>
          </div>
          {!showNew && (
            <button className="btn btn-gold btn-big" onClick={() => setShowNew(true)}>3D Design</button>
          )}
          {showNew && (
            <form className="new-form" onSubmit={create}>
              <input
                type="text"
                placeholder="Project name, e.g. Master bedroom"
                aria-label="Project name"
                required
                autoFocus
                maxLength={120}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
              <button className="btn btn-gold" disabled={busy}>{busy ? "Creating…" : "Continue"}</button>
              <button type="button" className="btn btn-ghost" onClick={() => { setShowNew(false); router.replace("/"); }}>
                Cancel
              </button>
            </form>
          )}
        </section>

        {error && <div className="alert alert-bad" role="alert">{error}</div>}

        <section>
          <div className="section-title">
            <h2>{FILTERS[filter] || "Projects"}</h2>
            <div className="tabs" role="tablist" aria-label="Show">
              {Object.entries(FILTERS).map(([key, label]) => (
                <Link key={key || "all"} href={key ? `/?filter=${key}` : "/"} role="tab" aria-selected={filter === key}
                      className={`tab${filter === key ? " active" : ""}`} style={{ textDecoration: "none" }}>
                  {label}
                  {key === "ready" && projects ? ` (${ready})` : ""}
                  {key === "active" && projects ? ` (${projects.length - ready})` : ""}
                  {!key && projects ? ` (${projects.length})` : ""}
                </Link>
              ))}
            </div>
          </div>
          {projects === null && !error && <p className="muted">Loading…</p>}
          {projects?.length === 0 && (
            <div className="card empty">No projects yet. Press “3D Design” to start your first one.</div>
          )}
          {projects?.length > 0 && shown.length === 0 && (
            <div className="card empty">Nothing here yet.</div>
          )}
          {shown.length > 0 && (
            <div className="project-grid">
              {shown.map((p, i) => (
                <Link key={p.id} className="project-card" href={jobLink(p.job_id, p.status)} style={{ animationDelay: `${i * 0.04}s` }}>
                  <Cover fileId={p.cover_file_id} />
                  <div className="project-body">
                    <span style={{ minWidth: 0 }}>
                      <span className="project-name" style={{ display: "block" }}>{p.name}</span>
                      <span className="muted small">{dateTime(p.created)}</span>
                    </span>
                    <StatusPill status={p.status} />
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      </main>
    </>
  );
}

function Cover({ fileId }) {
  const [url, setUrl] = useState(null);
  useEffect(() => {
    if (!fileId) return;
    let made = null;
    apiBlob(`/files/${fileId}`).then((b) => setUrl((made = URL.createObjectURL(b)))).catch(() => {});
    return () => made && URL.revokeObjectURL(made);
  }, [fileId]);
  return (
    <div className="project-cover">
      {url ? (
        <img src={url} alt="" />
      ) : (
        <div className="placeholder">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
            <path d="M3 9l9-6 9 6v11H3z M9 20v-6h6v6" />
          </svg>
        </div>
      )}
    </div>
  );
}
