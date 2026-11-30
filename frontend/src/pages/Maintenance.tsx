import { useState } from "react";
import { CheckCircle2, Clock, Hammer, Plus, Wrench } from "lucide-react";
import { api, timeAgo, useLoad, type Person } from "../api";
import { useAuth } from "../auth";
import { Avatar, Empty, Field, Modal, PageLoader, Segmented, StatusBadge, useToast } from "../ui";

export interface Ticket {
  id: string; issue_title: string; category: string; location: string; description: string; contact_information: string | null;
  status: "open" | "in_progress" | "resolved"; resolution_note: string | null; created_at: string; updated_at: string;
  user: Person | null; assigned_to: Person | null;
}
const CATEGORIES = ["plumbing", "electricity", "heating", "furniture", "internet", "cleaning", "other"];

function TicketCard({ t, actions }: { t: Ticket; actions?: React.ReactNode }) {
  return (
    <article className="card p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div><h3 className="font-semibold">{t.issue_title}</h3><div className="text-xs text-slate-500 capitalize">{t.category} · {t.location}</div></div>
        <StatusBadge status={t.status} />
      </div>
      <p className="mt-2 text-sm text-slate-700 dark:text-slate-300">{t.description}</p>
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
        {t.user && <span className="flex items-center gap-1.5"><Avatar name={`${t.user.first_name} ${t.user.last_name}`} size={18} />{t.user.first_name} {t.user.last_name}</span>}
        <span className="flex items-center gap-1"><Clock className="h-3 w-3" />Reported {timeAgo(t.created_at)}</span>
        {t.assigned_to && <span className="flex items-center gap-1"><Hammer className="h-3 w-3" />{t.assigned_to.first_name}</span>}
        {t.contact_information && <span>Contact: {t.contact_information}</span>}
      </div>
      {t.resolution_note && <p className="mt-3 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-900 dark:bg-emerald-900/20 dark:text-emerald-200"><CheckCircle2 className="mr-1 inline h-4 w-4" />{t.resolution_note}</p>}
      {actions && <div className="mt-4 flex flex-wrap gap-2">{actions}</div>}
    </article>
  );
}

function StudentView() {
  const { user } = useAuth();
  const toast = useToast();
  const { data, reload } = useLoad<{ data: Ticket[] }>("/maintenance/mine");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ issue_title: "", category: "plumbing", location: user!.room?.label ?? "", description: "", contact_information: user!.phone ?? "" });
  const submit = async () => {
    try { await api("/maintenance/submit", { body: form }); setOpen(false); setForm({ ...form, issue_title: "", description: "" }); reload(); toast("Request sent to the maintenance team"); }
    catch (e) { toast((e as Error).message, "error"); }
  };
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3"><h1 className="text-2xl font-bold tracking-tight">Repairs</h1><button className="btn-primary" onClick={() => setOpen(true)}><Plus className="h-4 w-4" />Report a problem</button></div>
      {!data ? <PageLoader /> : data.data.length === 0 ? <Empty icon={<Wrench className="h-8 w-8" />} title="No repair request yet" /> : data.data.map((t) => <TicketCard key={t.id} t={t} />)}
      <Modal open={open} onClose={() => setOpen(false)} title="Report a problem">
        <div className="space-y-3">
          <Field label="What is wrong?"><input className="input" value={form.issue_title} onChange={(e) => setForm({ ...form, issue_title: e.target.value })} placeholder="e.g. Leaking sink" /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Category"><select className="input capitalize" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}</select></Field>
            <Field label="Location"><input className="input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></Field>
          </div>
          <Field label="Details"><textarea rows={4} className="input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Since when, how bad, anything the technician should know" /></Field>
          <Field label="Phone (optional)"><input className="input" value={form.contact_information} onChange={(e) => setForm({ ...form, contact_information: e.target.value })} /></Field>
          <button className="btn-primary w-full" disabled={!form.issue_title || !form.location || !form.description} onClick={submit}>Send request</button>
        </div>
      </Modal>
    </div>
  );
}

function StaffView() {
  const { user } = useAuth();
  const toast = useToast();
  const [status, setStatus] = useState<"active" | "resolved">("active");
  const { data, reload } = useLoad<{ data: Ticket[] }>(`/maintenance/getAll?status=${status}`);
  const [closing, setClosing] = useState<Ticket | null>(null);
  const [note, setNote] = useState("");
  const canWork = user!.role === "maintenance" || user!.role === "director";
  const update = async (t: Ticket, s: string, n?: string) => {
    try { await api(`/maintenance/${t.id}/status`, { body: { status: s, ...(n !== undefined && { note: n }) } }); reload(); setClosing(null); setNote(""); toast(s === "resolved" ? "Marked as resolved" : "Status updated"); }
    catch (e) { toast((e as Error).message, "error"); }
  };
  const list = data?.data ?? [];
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold tracking-tight">Work orders</h1>
        <Segmented value={status} onChange={setStatus} options={[{ value: "active", label: "To do" }, { value: "resolved", label: "Resolved" }]} />
      </div>
      {status === "active" && data && (
        <div className="grid grid-cols-2 gap-3">
          <div className="card p-4"><div className="text-sm text-slate-500">Open</div><div className="text-2xl font-semibold">{list.filter((t) => t.status === "open").length}</div></div>
          <div className="card p-4"><div className="text-sm text-slate-500">In progress</div><div className="text-2xl font-semibold">{list.filter((t) => t.status === "in_progress").length}</div></div>
        </div>
      )}
      {!data ? <PageLoader /> : list.length === 0 ? <Empty icon={<CheckCircle2 className="h-8 w-8" />} title="Nothing here" /> : list.map((t) => (
        <TicketCard key={t.id} t={t} actions={canWork && t.status !== "resolved" ? <>
          {t.status === "open" && <button className="btn-outline" onClick={() => update(t, "in_progress")}><Hammer className="h-4 w-4" />Start</button>}
          <button className="btn-primary" onClick={() => setClosing(t)}><CheckCircle2 className="h-4 w-4" />Mark resolved</button>
        </> : undefined} />
      ))}
      <Modal open={!!closing} onClose={() => setClosing(null)} title="Close the request">
        <Field label="What was done? (shown to the student)"><textarea className="input" rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. Replaced the tap washer" /></Field>
        <button className="btn-primary mt-4 w-full" onClick={() => update(closing!, "resolved", note)}>Mark resolved</button>
      </Modal>
    </div>
  );
}

export default function Maintenance() {
  const { user } = useAuth();
  return user!.role === "student" ? <StudentView /> : ["maintenance", "director", "administration"].includes(user!.role) ? <StaffView /> : <StudentView />;
}

