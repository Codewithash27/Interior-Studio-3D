export function fileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function dateTime(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function since(iso) {
  if (!iso) return "";
  const mins = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins} min ago`;
  const h = Math.floor(mins / 60);
  if (h < 24) return `${h} h ${mins % 60} min ago`;
  return `${Math.floor(h / 24)} days ago`;
}

// What the designer sees for each job status
export const STATUS_LABEL = {
  draft: "Not started",
  received: "Received",
  building: "Building",
  review: "Building",
  ready: "Ready",
  failed: "Needs attention",
};

// Where a project row should take the user
export function jobLink(jobId, status) {
  if (status === "draft") return `/jobs/${jobId}/upload`;
  if (status === "ready") return `/jobs/${jobId}/result`;
  return `/jobs/${jobId}`;
}
