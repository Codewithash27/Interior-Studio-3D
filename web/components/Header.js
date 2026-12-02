"use client";
// App navigation: a fixed sidebar on wide screens; a top bar with a slide-in menu on phones.
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { clearSession } from "@/lib/auth";

const icons = {
  projects: <path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z" />,
  plus: <path d="M12 5v14M5 12h14" />,
  admin: <path d="M12 3l8 3v6c0 4.5-3.4 8.4-8 9-4.6-.6-8-4.5-8-9V6l8-3z" />,
  clock: <path d="M12 7v5l3 2M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />,
  check: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  help: <path d="M9.5 9a2.5 2.5 0 115 .5c0 1.6-2.5 2-2.5 3.5M12 17h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />,
  logout: <path d="M15 4h4a1 1 0 011 1v14a1 1 0 01-1 1h-4M10 8l-4 4 4 4M6 12h10" />,
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
};

function Icon({ name }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {icons[name]}
    </svg>
  );
}

function Brand() {
  return (
    <Link href="/" className="brand">
      <span className="brand-mark" aria-hidden="true" />
      <span>
        Interior 3D Studio
        <span className="brand-sub">3D design</span>
      </span>
    </Link>
  );
}

export default function Header({ user }) {
  const router = useRouter();
  const path = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => setOpen(false), [path]); // close the phone menu after moving to another page

  function logout() {
    clearSession();
    router.replace("/login");
  }

  if (!user) return null;
  const isAdmin = user.role === "admin";
  return (
    <>
      <div className="mobilebar">
        <Brand />
        <button className="burger" onClick={() => setOpen(true)} aria-label="Open menu">
          <Icon name="menu" />
        </button>
      </div>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
      <aside className={`sidebar${open ? " open" : ""}`} aria-label="Main menu">
        <Brand />
        <div className="nav-label">Menu</div>
        <Suspense fallback={<nav className="nav" />}>
          <NavLinks isAdmin={isAdmin} />
        </Suspense>
        <div className="sidebar-cta">
          <Link href="/?new=1" className="btn btn-gold">
            <Icon name="plus" /> New 3D design
          </Link>
        </div>
        <div className="sidebar-user">
          <span className="avatar" aria-hidden="true">{user.email.slice(0, 2)}</span>
          <span className="who">
            <span className="email" title={user.email}>{user.email}</span>
            <span className="role">{isAdmin ? "Admin" : "Designer"}</span>
          </span>
          <button className="logout" onClick={logout} aria-label="Log out" title="Log out">
            <Icon name="logout" />
          </button>
        </div>
      </aside>
    </>
  );
}

// Menu links; the project filters live in the address (?filter=active / ?filter=ready)
function NavLinks({ isAdmin }) {
  const path = usePathname();
  const filter = useSearchParams().get("filter") || "";
  const onHome = path === "/";
  const links = [
    { href: "/", label: "All projects", icon: "projects", active: (onHome && !filter) || path.startsWith("/jobs") },
    { href: "/?filter=active", label: "In progress", icon: "clock", active: onHome && filter === "active" },
    { href: "/?filter=ready", label: "Ready designs", icon: "check", active: onHome && filter === "ready" },
    { href: "/help", label: "Help & templates", icon: "help", active: path === "/help" },
    ...(isAdmin ? [{ href: "/admin", label: "Admin", icon: "admin", active: path.startsWith("/admin") }] : []),
  ];
  return (
    <nav className="nav">
      {links.map((l) => (
        <Link key={l.href} href={l.href} className={l.active ? "active" : ""} aria-current={l.active ? "page" : undefined}>
          <Icon name={l.icon} />
          {l.label}
        </Link>
      ))}
    </nav>
  );
}
