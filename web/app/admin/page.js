"use client";
// Admin: all started jobs with a status filter, and adding designer accounts.
import Link from "next/link";
import { useEffect, useState } from "react";
import Header from "@/components/Header";
import StatusPill, { ADMIN_LABEL } from "@/components/StatusPill";
import { api } from "@/lib/api";
import { dateTime } from "@/lib/format";
import { useUser } from "@/lib/useUser";

const FILTERS = ["", "received", "building", "review", "ready", "failed"];

export default function AdminPage() {
  const user = useUser({ admin: true });
  const [filter, setFilter] = useState("");
  const [jobs, setJobs] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) return;
    setJobs(null);
    api(`/admin/jobs${filter ? `?status=${filter}` : ""}`)
      .then(setJobs)
      .catch((e) => setError(e.message));
  }, [user, filter]);

  if (!user) return null;

  return (
    <>
      <Header user={user} />
      <main className="page stack">
        <div className="page-head" style={{ marginBottom: 0 }}>
          <div>
            <h1>Admin</h1>
            <p className="muted">3D designs are built automatically after Start. Here you can follow every job, rebuild, or replace results by hand.</p>
          </div>
        </div>

        {error && <div className="alert alert-bad" role="alert">{error}</div>}

        <section className="card">
          <div className="section-title">
            <h2>Jobs</h2>
            <div className="tabs" role="tablist" aria-label="Filter by status">
              {FILTERS.map((f) => (
                <button
                  key={f || "all"}
                  role="tab"
                  aria-selected={filter === f}
                  className={`tab${filter === f ? " active" : ""}`}
                  onClick={() => setFilter(f)}
                >
                  {f ? ADMIN_LABEL[f] : "All"}
                </button>
              ))}
            </div>
          </div>
          {jobs === null && !error && <p className="muted">Loading…</p>}
          {jobs?.length === 0 && <div className="empty">No jobs here.</div>}
          {jobs?.length > 0 && (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Job</th>
                    <th>Project</th>
                    <th>Designer</th>
                    <th>Status</th>
                    <th>Files in / out</th>
                    <th>Started</th>
                  </tr>
                </thead>
                <tbody>
                  {jobs.map((j) => (
                    <tr key={j.id}>
                      <td><Link href={`/admin/jobs/${j.id}`}>#{j.id}</Link></td>
                      <td><Link href={`/admin/jobs/${j.id}`} className="plain-link">{j.project_name}</Link></td>
                      <td className="muted">{j.email}</td>
                      <td><StatusPill status={j.status} admin /></td>
                      <td>{j.inputs} / {j.outputs}</td>
                      <td className="muted small">{dateTime(j.started)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <AddDesigner />
      </main>
    </>
  );
}

function AddDesigner() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState(null); // { ok, text }
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      const u = await api("/admin/users", { method: "POST", body: { email, password } });
      setMessage({ ok: true, text: `Account created for ${u.email}. Share the password with them safely.` });
      setEmail("");
      setPassword("");
    } catch (err) {
      setMessage({ ok: false, text: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card">
      <h2>Add a designer</h2>
      <p className="muted small">Designers cannot sign up themselves. Create their account here.</p>
      <form className="new-form" onSubmit={submit}>
        <input type="email" placeholder="Email" aria-label="Designer email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <input type="password" placeholder="Password (8+ characters)" aria-label="Designer password" required minLength={8} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <button className="btn" disabled={busy}>{busy ? "Adding…" : "Add designer"}</button>
      </form>
      {message && <div className={`alert ${message.ok ? "alert-ok" : "alert-bad"}`} style={{ marginTop: 12 }}>{message.text}</div>}
    </section>
  );
}
