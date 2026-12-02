import Link from "next/link";

// Small navigation bar above a project page: back button + "All projects / <project name>".
export default function Crumbs({ current }) {
  return (
    <nav className="crumbs" aria-label="Breadcrumb">
      <Link href="/" className="crumbs-back" aria-label="Back to all projects">
        <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
          <path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </Link>
      <ol>
        <li><Link href="/">All projects</Link></li>
        {current && <li aria-current="page">{current}</li>}
      </ol>
    </nav>
  );
}
