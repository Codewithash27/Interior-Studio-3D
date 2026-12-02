// Small fetch wrapper: adds the token, turns errors into readable messages.
import { clearSession, getSession } from "./auth";

export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function authHeader() {
  const s = getSession();
  return s?.token ? { Authorization: `Bearer ${s.token}` } : {};
}

async function handle(res) {
  if (res.status === 401) {
    clearSession();
    if (typeof window !== "undefined" && !location.pathname.startsWith("/login")) {
      location.href = "/login";
    }
  }
  if (!res.ok) {
    let message = "Something went wrong. Please try again.";
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {}
    throw new Error(message);
  }
  return res;
}

export async function api(path, { method = "GET", body, form } = {}) {
  const headers = authHeader();
  let payload;
  if (form) payload = form;
  else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(`${API}${path}`, { method, headers, body: payload });
  } catch {
    throw new Error("Cannot reach the server. Check your connection.");
  }
  await handle(res);
  return res.status === 204 ? null : res.json();
}

// Upload a form with progress (0-100) reported to onProgress. Used for large files.
export function uploadWithProgress(path, form, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API}${path}`);
    const { Authorization } = authHeader();
    if (Authorization) xhr.setRequestHeader("Authorization", Authorization);
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress?.(Math.round((e.loaded / e.total) * 100));
    xhr.onerror = () => reject(new Error("Cannot reach the server. Check your connection."));
    xhr.onload = () => {
      let body = null;
      try { body = JSON.parse(xhr.responseText); } catch {}
      if (xhr.status === 401) {
        clearSession();
        location.href = "/login";
      }
      if (xhr.status >= 200 && xhr.status < 300) resolve(body);
      else reject(new Error(typeof body?.detail === "string" ? body.detail : "Upload failed. Please try again."));
    };
    xhr.send(form);
  });
}

// Fetch a file as a Blob (used for previews and downloads).
export async function apiBlob(path) {
  const res = await fetch(`${API}${path}`, { headers: authHeader() });
  await handle(res);
  return res.blob();
}

// Download a file through the API and save it with the given name.
export async function download(path, filename) {
  const blob = await apiBlob(path);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
