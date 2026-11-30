import { useState } from "react";
import { ArrowLeftRight, BedDouble, CalendarDays, KeyRound, PackageSearch, UserPlus, Users, Wrench } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, ROLE_LABEL, timeAgo, useLoad, type Person, type Role, type Room } from "../api";
import { useAuth } from "../auth";
import { Avatar, Field, Modal, PageLoader, StatusBadge, cx, useToast } from "../ui";

interface Overview {
  students: number; staff: number; rooms: number; beds: number; occupied_beds: number;
  occupancy_by_bloc: { bloc: string; occupied: number; beds: number }[];
  maintenance: { open: number; in_progress: number; resolved: number; new_this_week: number; avg_resolution_hours: number | null; by_category: { category: string; count: number }[] };
  pending_swaps: number; upcoming_events: number; open_lost_items: number;
}
interface UserRow extends Person { active: boolean; room: string | null }
interface Swap { id: string; status: string; created_at: string; requester: Person; requested: Person; requester_room: Room; requested_room: Room }

function Stat({ icon: Icon, label, value, hint }: { icon: typeof Users; label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="card p-4">
      <div className="flex items-center gap-2 text-sm text-slate-500"><Icon className="h-4 w-4 text-brand-600" />{label}</div>
      <div className="mt-1 text-2xl font-semibold">{value}</div>
      {hint && <div className="text-xs text-slate-500">{hint}</div>}
    </div>
  );
}

function Accounts() {
  const toast = useToast();
  const { data, reload } = useLoad<{ users: UserRow[] }>("/auth/get-all-users");
  const [filter, setFilter] = useState<"staff" | "students">("staff");
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ first_name: "", last_name: "", role: "maintenance" as Role });
  const [secret, setSecret] = useState<{ id: string; password: string } | null>(null);

  const create = async () => {
    try {
      const r = await api<{ user: { id: string }; initial_password: string }>("/auth/add-worker", { body: form });
      setSecret({ id: r.user.id, password: r.initial_password }); setOpen(false); setForm({ first_name: "", last_name: "", role: "maintenance" }); reload();
    } catch (e) { toast((e as Error).message, "error"); }
  };
  const reset = async (u: UserRow) => {
    if (!confirm(`Generate a new password for ${u.first_name} ${u.last_name}?`)) return;
    try { const r = await api<{ user_id: string; new_password: string }>(`/auth/reset-password/${u.id}`, { method: "POST" }); setSecret({ id: r.user_id, password: r.new_password }); }
    catch (e) { toast((e as Error).message, "error"); }
  };
  const toggle = async (u: UserRow) => {
    try { await api(`/auth/set-active/${u.id}`, { body: { active: !u.active } }); reload(); } catch (e) { toast((e as Error).message, "error"); }
  };

  const rows = (data?.users ?? []).filter((u) => (filter === "staff" ? u.role !== "student" : u.role === "student"))
    .filter((u) => `${u.first_name} ${u.last_name} ${u.id}`.toLowerCase().includes(q.toLowerCase()));
  return (
    <section className="card p-5">
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <h2 className="mr-auto font-semibold">Accounts</h2>
        <div className="inline-flex rounded-xl bg-slate-200/70 p-1 dark:bg-slate-800">
          {(["staff", "students"] as const).map((f) => <button key={f} onClick={() => setFilter(f)} className={cx("rounded-lg px-3 py-1 text-sm capitalize", filter === f && "bg-white shadow-sm dark:bg-slate-700")}>{f}</button>)}
        </div>
        <input className="input w-40 py-1.5" placeholder="Search…" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn-primary" onClick={() => setOpen(true)}><UserPlus className="h-4 w-4" />Add</button>
      </div>
      {!data ? <PageLoader /> : (
        <ul className="max-h-96 divide-y divide-slate-100 overflow-y-auto dark:divide-slate-800">
          {rows.map((u) => (
            <li key={u.id} className={cx("flex items-center gap-3 py-2.5", !u.active && "opacity-50")}>
              <Avatar name={`${u.first_name} ${u.last_name}`} src={u.profile_picture} size={32} />
              <div className="min-w-0 flex-1"><div className="truncate text-sm font-medium">{u.first_name} {u.last_name}</div><div className="truncate text-xs text-slate-500">{u.id} · {ROLE_LABEL[u.role]}{u.room ? ` · ${u.room}` : ""}</div></div>
              <button className="btn-ghost px-2 py-1 text-xs" onClick={() => reset(u)}><KeyRound className="h-3.5 w-3.5" />Reset</button>
              <button className="btn-ghost px-2 py-1 text-xs" onClick={() => toggle(u)}>{u.active ? "Disable" : "Enable"}</button>
            </li>
          ))}
        </ul>
      )}
      <Modal open={open} onClose={() => setOpen(false)} title="New account">
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <Field label="First name"><input className="input" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} /></Field>
            <Field label="Last name"><input className="input" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} /></Field>
          </div>
          <Field label="Role"><select className="input" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as Role })}>{(Object.keys(ROLE_LABEL) as Role[]).map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}</select></Field>
          <p className="text-xs text-slate-500">A temporary password is generated; the person must change it at first sign-in.</p>
          <button className="btn-primary w-full" disabled={!form.first_name || !form.last_name} onClick={create}>Create account</button>
        </div>
      </Modal>
      <Modal open={!!secret} onClose={() => setSecret(null)} title="Temporary password">
        <p className="text-sm text-slate-500">Give these credentials to the person. The password is shown only once and is not stored in readable form.</p>
        <div className="mt-3 rounded-xl bg-slate-100 p-4 font-mono text-sm dark:bg-slate-800"><div>ID: {secret?.id}</div><div>Password: {secret?.password}</div></div>
        <button className="btn-primary mt-4 w-full" onClick={() => setSecret(null)}>Done</button>
      </Modal>
    </section>
  );
}

export default function Manage() {
  const { user } = useAuth();
  const { data } = useLoad<Overview>("/dashboard/overview");
  const swaps = useLoad<{ data: Swap[] }>("/room_swap/get_workers_requests");
  if (!data) return <PageLoader />;
  const pct = Math.round((data.occupied_beds / Math.max(1, data.beds)) * 100);
  return (
    <div className="space-y-6">
      <div><div className="text-sm text-slate-500">{user!.residence?.name}</div><h1 className="text-2xl font-bold tracking-tight">Residence overview</h1></div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat icon={BedDouble} label="Occupancy" value={`${pct}%`} hint={`${data.occupied_beds} of ${data.beds} beds`} />
        <Stat icon={Users} label="Students" value={data.students} hint={`${data.staff} staff`} />
        <Stat icon={Wrench} label="Open repairs" value={data.maintenance.open + data.maintenance.in_progress} hint={data.maintenance.avg_resolution_hours ? `~${Math.round(data.maintenance.avg_resolution_hours)} h to resolve` : undefined} />
        <Stat icon={ArrowLeftRight} label="Pending swaps" value={data.pending_swaps} hint={`${data.upcoming_events} upcoming events`} />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card p-5">
          <h2 className="mb-4 font-semibold">Beds by bloc</h2>
          <div className="h-56">
            <ResponsiveContainer>
              <BarChart data={data.occupancy_by_bloc.map((b) => ({ ...b, free: b.beds - b.occupied, bloc: `Bloc ${b.bloc}` }))}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" /><XAxis dataKey="bloc" fontSize={12} /><YAxis fontSize={12} allowDecimals={false} /><Tooltip />
                <Bar dataKey="occupied" stackId="a" fill="#4f46e5" name="Occupied" radius={[0, 0, 0, 0]} />
                <Bar dataKey="free" stackId="a" fill="#c7d2fe" name="Free" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
        <section className="card p-5">
          <h2 className="mb-4 font-semibold">Repair requests by category</h2>
          <div className="h-56">
            <ResponsiveContainer>
              <BarChart data={data.maintenance.by_category} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" /><XAxis type="number" fontSize={12} allowDecimals={false} /><YAxis type="category" dataKey="category" fontSize={12} width={80} /><Tooltip />
                <Bar dataKey="count" fill="#8b5cf6" name="Requests" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>
      <section className="card p-5">
        <h2 className="mb-3 flex items-center gap-2 font-semibold"><ArrowLeftRight className="h-4 w-4 text-brand-600" />Room swap activity</h2>
        <ul className="divide-y divide-slate-100 dark:divide-slate-800">
          {(swaps.data?.data ?? []).slice(0, 8).map((s) => (
            <li key={s.id} className="flex items-center justify-between gap-3 py-2 text-sm">
              <span className="min-w-0 truncate">{s.requester.first_name} ({s.requester_room.label}) ↔ {s.requested.first_name} ({s.requested_room.label})</span>
              <span className="flex shrink-0 items-center gap-2 text-xs text-slate-500">{timeAgo(s.created_at)}<StatusBadge status={s.status} /></span>
            </li>
          ))}
        </ul>
      </section>
      <div className="grid grid-cols-2 gap-3">
        <Stat icon={CalendarDays} label="Upcoming events" value={data.upcoming_events} />
        <Stat icon={PackageSearch} label="Open lost & found posts" value={data.open_lost_items} />
      </div>
      {user!.role === "director" && <Accounts />}
    </div>
  );
}
