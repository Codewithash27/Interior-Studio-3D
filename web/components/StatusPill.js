import { STATUS_LABEL } from "@/lib/format";

// Admins see the real status, including the review step
export const ADMIN_LABEL = {
  draft: "Draft",
  received: "Received",
  building: "Building",
  review: "In review",
  ready: "Ready",
  failed: "Failed",
};

export default function StatusPill({ status, admin = false }) {
  const label = (admin ? ADMIN_LABEL : STATUS_LABEL)[status] || status;
  return <span className={`pill pill-${status}`}>{label}</span>;
}
