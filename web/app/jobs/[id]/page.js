"use client";
// Status: progress steps, current step and time. Refreshes on its own.
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import Header from "@/components/Header";
import Crumbs from "@/components/Crumbs";
import Steps from "@/components/Steps";
import { api } from "@/lib/api";
import { dateTime, since } from "@/lib/format";
import { useUser } from "@/lib/useUser";

const POLL_MS = 4000; // the 3D design is usually ready in about a minute

const MESSAGE = {
  received: "We have your files. Your 3D design starts building in a moment.",
  building: "Your 3D design is being built. This usually takes about a minute; you can also close this page and come back later.",
  ready: "Your 3D design is ready.",
};

export default function StatusPage() {
  const user = useUser();
  const router = useRouter();
  const { id } = useParams();
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) return;
    let timer;
    async function load() {
      try {
        const j = await api(`/jobs/${id}`);
        if (j.status === "draft") return router.replace(`/jobs/${id}/upload`);
        setJob(j);
        setError("");
        if (j.status !== "ready" && j.status !== "failed") timer = setTimeout(load, POLL_MS);
      } catch (e) {
        setError(e.message);
        timer = setTimeout(load, POLL_MS);
      }
    }
    load();
    return () => clearTimeout(timer);
  }, [user, id, router]);

  if (!user) return null;

  return (
    <>
      <Header user={user} />
      <main className="page">
        <Crumbs current={job?.project_name} />
        <h1>{job?.project_name || "Status"}</h1>
        {error && <div className="alert alert-bad" role="alert">{error}</div>}
        {job && (
          <section className="card" style={{ maxWidth: 720 }}>
            {job.status === "failed" ? (
              <div className="alert alert-bad" role="alert">
                <b>We could not build this 3D design.</b>
                <br />
                {job.error || "Something went wrong."} Please check your drawing and start a new 3D design, or
                contact us for help.
              </div>
            ) : (
              <>
                <Steps status={job.status} />
                <p style={{ textAlign: "center" }}>{MESSAGE[job.status]}</p>
                {job.status === "building" && <div className="progress busy-bar" aria-hidden="true"><span /></div>}
              </>
            )}
            <p className="muted small" style={{ textAlign: "center" }}>
              Started {dateTime(job.started)} · {since(job.started)}
              {job.finished && <> · Finished {dateTime(job.finished)}</>}
            </p>
            {job.status === "ready" && (
              <div className="actions" style={{ justifyContent: "center", marginTop: 16 }}>
                <Link className="btn btn-big" href={`/jobs/${id}/result`}>See result</Link>
              </div>
            )}
            <p className="muted small" style={{ marginTop: 20 }}>
              {job.inputs.length} file{job.inputs.length === 1 ? "" : "s"} uploaded.
            </p>
          </section>
        )}
      </main>
    </>
  );
}
