import { useEffect, useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { BedDouble, Home, LayoutDashboard, LogOut, Megaphone, Moon, Search, Sun, Utensils, Wrench } from "lucide-react";
import { ROLE_LABEL } from "./api";
import { useAuth } from "./auth";
import { Avatar, cx } from "./ui";

export function Logo({ light }: { light?: boolean }) {
  return (
    <Link to="/" className={cx("flex items-center gap-2 font-semibold tracking-tight", light && "text-white")}>
      <span className="grid h-8 w-8 place-items-center rounded-lg bg-brand-600 text-white shadow-sm">
        <svg viewBox="0 0 32 32" className="h-5 w-5"><path d="M8 16l8-7 8 7v8h-5v-5h-6v5H8z" fill="currentColor" /></svg>
      </span>
      <span className="text-lg">Ikamati</span>
    </Link>
  );
}

function useDark() {
  const [dark, setDark] = useState(() => {
    try { const v = localStorage.getItem("ikamati.theme"); if (v) return v === "dark"; } catch { /* ignore */ }
    return window.matchMedia("(prefers-color-scheme: dark)").matches;
  });
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    try { localStorage.setItem("ikamati.theme", dark ? "dark" : "light"); } catch { /* ignore */ }
  }, [dark]);
  return [dark, setDark] as const;
}

export default function Layout() {
  const { user, logout } = useAuth();
  const [dark, setDark] = useDark();
  const u = user!;
  const staffTool = u.role === "maintenance" ? { to: "/maintenance", label: "Work orders", icon: Wrench }
    : u.role === "canteen" ? { to: "/canteen", label: "Menu", icon: Utensils }
    : (u.role === "director" || u.role === "administration") ? { to: "/manage", label: "Manage", icon: LayoutDashboard } : null;
  const nav = [
    { to: "/", label: "Home", icon: Home },
    { to: "/news", label: "News", icon: Megaphone },
    { to: "/canteen", label: "Canteen", icon: Utensils },
    ...(u.role === "student" ? [{ to: "/room", label: "My room", icon: BedDouble }] : []),
    { to: "/maintenance", label: u.role === "maintenance" ? "Work orders" : "Repairs", icon: Wrench },
    { to: "/lost-found", label: "Lost & found", icon: Search },
    ...(staffTool && staffTool.to === "/manage" ? [staffTool] : []),
  ];
  const mobile = nav.filter((n) => ["/", "/news", "/canteen", u.role === "student" ? "/room" : "/maintenance", staffTool?.to === "/manage" ? "/manage" : "/lost-found"].includes(n.to)).slice(0, 5);

  return (
    <div className="min-h-screen md:grid md:grid-cols-[240px_1fr]">
      <aside className="sticky top-0 hidden h-screen flex-col border-r border-slate-200 bg-white p-4 md:flex dark:border-slate-800 dark:bg-slate-900">
        <Logo />
        <nav className="mt-8 flex flex-1 flex-col gap-1">
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.to === "/"} className={({ isActive }) => cx("btn-ghost justify-start", isActive && "bg-brand-50 text-brand-700 dark:bg-brand-900/30 dark:text-brand-100")}>
              <n.icon className="h-4 w-4" />{n.label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-slate-200 pt-3 dark:border-slate-800">
          <NavLink to="/profile" className="flex items-center gap-3 rounded-xl p-2 hover:bg-slate-100 dark:hover:bg-slate-800">
            <Avatar name={`${u.first_name} ${u.last_name}`} src={u.profilepic} />
            <div className="min-w-0"><div className="truncate text-sm font-medium">{u.first_name} {u.last_name}</div><div className="text-xs text-slate-500">{ROLE_LABEL[u.role]}</div></div>
          </NavLink>
          <div className="mt-2 flex gap-1">
            <button className="btn-ghost flex-1" onClick={() => setDark(!dark)} aria-label="Toggle theme">{dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}</button>
            <button className="btn-ghost flex-1" onClick={logout} aria-label="Sign out"><LogOut className="h-4 w-4" /></button>
          </div>
        </div>
      </aside>

      <div className="flex min-h-screen flex-col pb-20 md:pb-0">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white/85 px-4 py-3 backdrop-blur md:hidden dark:border-slate-800 dark:bg-slate-900/85">
          <Logo />
          <div className="flex items-center gap-1">
            <button className="btn-ghost px-2" onClick={() => setDark(!dark)} aria-label="Toggle theme">{dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}</button>
            <Link to="/profile" aria-label="Profile"><Avatar name={`${u.first_name} ${u.last_name}`} src={u.profilepic} size={32} /></Link>
          </div>
        </header>
        <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-6 md:py-10"><Outlet /></main>
      </div>

      <nav className="fixed inset-x-0 bottom-0 z-40 grid border-t border-slate-200 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden dark:border-slate-800 dark:bg-slate-900/95"
        style={{ gridTemplateColumns: `repeat(${mobile.length}, 1fr)` }}>
        {mobile.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.to === "/"} className={({ isActive }) => cx("flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium", isActive ? "text-brand-600" : "text-slate-500")}>
            <n.icon className="h-5 w-5" />{n.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
