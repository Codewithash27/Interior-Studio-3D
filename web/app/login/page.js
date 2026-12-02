"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { setSession } from "@/lib/auth";
import LoginShowcase from "@/components/LoginShowcase";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const session = await api("/auth/login", { method: "POST", body: { email, password } });
      setSession(session);
      router.replace(session.user.role === "admin" ? "/admin" : "/");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <main className="login-wrap">
      <section className="login-art">
        <div className="brand" style={{ padding: 0 }}>
          <span className="brand-mark" />
          <span>
            Interior 3D Studio
            <span className="brand-sub">3D design</span>
          </span>
        </div>
        <LoginShowcase />
        <div>
          <h1>
            Turn your drawings into a <em>3D design</em>.
          </h1>
          <ul className="login-points">
            <li>Upload your plan, PDFs and reference pictures</li>
            <li>Your room is built in 3D within about a minute</li>
            <li>Turn it, look from above, download every file</li>
          </ul>
        </div>
        <p className="small login-credit">
          © {new Date().getFullYear()} Interior 3D Studio · Designed &amp; developed by <b>Aman</b>
        </p>
      </section>

      <section className="login-side">
        <form className="card login-card stack" onSubmit={submit}>
          <div>
            <h2>Welcome back</h2>
            <p className="muted small" style={{ margin: 0 }}>Log in to see your projects.</p>
          </div>
          <div>
            <label htmlFor="email">Email</label>
            <input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div>
            <label htmlFor="password">Password</label>
            <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
          </div>
          {error && <div className="alert alert-bad" role="alert">{error}</div>}
          <button className="btn btn-big" style={{ width: "100%" }} disabled={busy}>
            {busy ? "Logging in…" : "Log in"}
          </button>
        </form>
      </section>
    </main>
  );
}
