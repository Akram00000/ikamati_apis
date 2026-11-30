import { Link } from "react-router-dom";
import { ArrowRight, BedDouble, CalendarDays, Megaphone, Pin, Utensils, Wrench } from "lucide-react";
import { fmtDateTime, timeAgo, todayKey, useLoad } from "../api";
import { useAuth } from "../auth";
import { Avatar, StatusBadge } from "../ui";
import type { Announcement, EventItem } from "./News";
import type { DayMenu } from "./Canteen";
import type { Ticket } from "./Maintenance";

export default function Home() {
  const { user } = useAuth();
  const u = user!;
  const menu = useLoad<{ data: DayMenu | null }>(`/canteen/getMenu?day=${todayKey()}`);
  const news = useLoad<{ data: Announcement[] }>("/announcements/getAll?limit=3");
  const events = useLoad<{ data: EventItem[] }>("/events/getAll?limit=3");
  const tickets = useLoad<{ data: Ticket[] }>(u.role === "student" ? "/maintenance/mine" : null);
  const hour = new Date().getHours();
  const meal = hour < 10 ? "breakfast" : hour < 15 ? "lunch" : "dinner";
  const m = menu.data?.data;
  const mealText = m && (meal === "breakfast" ? [m.breakfast?.main_meal, m.breakfast?.cakes] : [m[meal]?.main_meal, m[meal]?.protein, m[meal]?.dessert]).filter(Boolean).join(" · ");

  return (
    <div className="space-y-6">
      <section className="rounded-3xl bg-gradient-to-br from-brand-700 via-brand-600 to-violet-500 p-6 text-white shadow-lg">
        <p className="text-sm text-indigo-100">{new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</p>
        <h1 className="mt-1 text-2xl font-bold">Hello, {u.first_name} 👋</h1>
        <p className="text-indigo-100">{u.residence?.name}</p>
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          {u.room && (
            <Link to="/room" className="flex items-center gap-3 rounded-2xl bg-white/15 p-4 backdrop-blur transition hover:bg-white/20">
              <BedDouble className="h-6 w-6" /><div><div className="text-xs text-indigo-100">Your room</div><div className="font-semibold">{u.room.label}</div></div>
            </Link>
          )}
          <Link to="/canteen" className="flex items-center gap-3 rounded-2xl bg-white/15 p-4 backdrop-blur transition hover:bg-white/20">
            <Utensils className="h-6 w-6 shrink-0" /><div className="min-w-0"><div className="text-xs capitalize text-indigo-100">Today's {meal}</div><div className="truncate font-semibold">{mealText || "Menu not published yet"}</div></div>
          </Link>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card p-5">
          <div className="mb-3 flex items-center justify-between"><h2 className="flex items-center gap-2 font-semibold"><Megaphone className="h-4 w-4 text-brand-600" />Announcements</h2><Link to="/news" className="text-sm text-brand-600">All<ArrowRight className="ml-1 inline h-3 w-3" /></Link></div>
          <ul className="divide-y divide-slate-100 dark:divide-slate-800">
            {(news.data?.data ?? []).map((a) => (
              <li key={a.id} className="flex gap-3 py-3">
                <Avatar name={`${a.user?.first_name} ${a.user?.last_name}`} src={a.user?.profile_picture} size={32} />
                <div className="min-w-0"><p className="line-clamp-2 text-sm">{a.pinned && <Pin className="mr-1 inline h-3 w-3 text-brand-600" />}{a.text}</p><p className="mt-0.5 text-xs text-slate-500">{timeAgo(a.created_at)}</p></div>
              </li>
            ))}
          </ul>
        </section>
        <section className="card p-5">
          <div className="mb-3 flex items-center justify-between"><h2 className="flex items-center gap-2 font-semibold"><CalendarDays className="h-4 w-4 text-brand-600" />Upcoming events</h2><Link to="/news?tab=events" className="text-sm text-brand-600">All<ArrowRight className="ml-1 inline h-3 w-3" /></Link></div>
          <ul className="space-y-3">
            {(events.data?.data ?? []).map((e) => (
              <li key={e.id} className="flex items-center gap-3">
                <div className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-brand-50 text-center leading-tight text-brand-700 dark:bg-brand-900/30 dark:text-brand-100">
                  <div><div className="text-lg font-bold">{new Date(e.starts_at + "Z").getDate()}</div><div className="text-[10px] uppercase">{new Date(e.starts_at + "Z").toLocaleDateString(undefined, { month: "short" })}</div></div>
                </div>
                <div className="min-w-0"><div className="truncate text-sm font-medium">{e.name}</div><div className="truncate text-xs text-slate-500">{fmtDateTime(e.starts_at)} · {e.going} going</div></div>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {u.role === "student" && (
        <section className="card p-5">
          <div className="mb-3 flex items-center justify-between"><h2 className="flex items-center gap-2 font-semibold"><Wrench className="h-4 w-4 text-brand-600" />My repair requests</h2><Link to="/maintenance" className="text-sm text-brand-600">New request<ArrowRight className="ml-1 inline h-3 w-3" /></Link></div>
          {(tickets.data?.data ?? []).length === 0 ? <p className="text-sm text-slate-500">Nothing to repair. Report a problem from the Repairs tab.</p> : (
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {tickets.data!.data.slice(0, 3).map((t) => <li key={t.id} className="flex items-center justify-between gap-3 py-2 text-sm"><span className="truncate">{t.issue_title}</span><StatusBadge status={t.status} /></li>)}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}
