"use client";
// Returns the logged-in user, or sends the visitor to /login.
// With { admin: true } non-admins are sent to the home page.
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { getSession } from "./auth";

export function useUser({ admin = false } = {}) {
  const router = useRouter();
  const [user, setUser] = useState(null);

  useEffect(() => {
    const s = getSession();
    if (!s?.token) router.replace("/login");
    else if (admin && s.user?.role !== "admin") router.replace("/");
    else setUser(s.user);
  }, [router, admin]);

  return user;
}
