import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CalendarDays, MapPin, Megaphone, Pin, Plus, Trash2, Users } from "lucide-react";
import { api, fmtDateTime, timeAgo, useLoad, type Person, ROLE_LABEL } from "../api";
import { useAuth } from "../auth";
import { Avatar, Empty, Field, ImagePicker, Modal, PageLoader, Segmented, cx, useToast } from "../ui";

export interface Announcement { id: string; text: string; image: string | null; pinned: boolean; created_at: string; user: Person | null }
export interface EventItem {
  id: string; name: string; description: string; category: string; location: string | null; starts_at: string;
  image: string | null; user: Person | null; going: number; me_going: boolean;
}

function Announcements() {
  const { user } = useAuth();
  const toast = useToast();
  const { data, reload } = useLoad<{ data: Announcement[]; total: number; can_publish: boolean }>("/announcements/getAll?limit=30");
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [pinned, setPinned] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);

  const publish = async () => {
    setBusy(true);
    const body = new FormData();
    body.set("text", text); body.set("pinned", String(pinned));
    if (file) body.set("image", file);
    try { await api("/announcements/add", { body }); setOpen(false); setText(""); setFile(null); setPinned(false); reload(); toast("Announcement published"); }
    catch (e) { toast((e as Error).message, "error"); } finally { setBusy(false); }
  };
  const remove = async (id: string) => {
    if (!confirm("Delete this announcement?")) return;
    try { await api("/announcements/delete", { method: "DELETE", body: { id } }); reload(); } catch (e) { toast((e as Error).message, "error"); }
  };

  if (!data) return <PageLoader />;
  return (
    <div className="space-y-4">
      {data.can_publish && <button className="btn-primary" onClick={() => setOpen(true)}><Plus className="h-4 w-4" />New announcement</button>}
      {data.data.length === 0 && <Empty icon={<Megaphone className="h-8 w-8" />} title="No announcements yet" />}
      {data.data.map((a) => (
        <article key={a.id} className={cx("card p-5", a.pinned && "ring-2 ring-brand-500/30")}>
          <header className="flex items-center gap-3">
            <Avatar name={`${a.user?.first_name} ${a.user?.last_name}`} src={a.user?.profile_picture} />
            <div className="min-w-0 flex-1"><div className="text-sm font-medium">{a.user?.first_name} {a.user?.last_name}</div><div className="text-xs text-slate-500">{a.user && ROLE_LABEL[a.user.role]} · {timeAgo(a.created_at)}</div></div>
            {a.pinned && <span className="chip border-brand-500 text-brand-700"><Pin className="h-3 w-3" />Pinned</span>}
            {(a.user?.id === user!.id || user!.role === "director") && data.can_publish && <button onClick={() => remove(a.id)} className="btn-ghost p-2 text-rose-600" aria-label="Delete"><Trash2 className="h-4 w-4" /></button>}
          </header>
          <p className="mt-3 whitespace-pre-line text-sm leading-relaxed">{a.text}</p>
          {a.image && <img src={a.image} alt="" className="mt-3 max-h-96 w-full rounded-xl object-cover" />}
        </article>
      ))}
      <Modal open={open} onClose={() => setOpen(false)} title="New announcement">
        <div className="space-y-4">
          <textarea rows={5} className="input" value={text} onChange={(e) => setText(e.target.value)} placeholder="What should residents know?" />
          <ImagePicker file={file} onChange={setFile} />
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={pinned} onChange={(e) => setPinned(e.target.checked)} className="accent-brand-600" />Pin to the top</label>
          <button className="btn-primary w-full" disabled={busy || (!text.trim() && !file)} onClick={publish}>Publish</button>
        </div>
      </Modal>
    </div>
  );
}

const CAT_STYLE: Record<string, string> = {
  sport: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200",
  cultural: "bg-violet-100 text-violet-800 dark:bg-violet-900/40 dark:text-violet-200",
  academic: "bg-sky-100 text-sky-800 dark:bg-sky-900/40 dark:text-sky-200",
  social: "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200",
  religious: "bg-teal-100 text-teal-800 dark:bg-teal-900/40 dark:text-teal-200",
};

function Events() {
  const toast = useToast();
  const [category, setCategory] = useState("");
  const [when, setWhen] = useState<"upcoming" | "past">("upcoming");
  const { data, reload, setData } = useLoad<{ data: EventItem[]; categories: string[]; can_publish: boolean }>(`/events/getAll?limit=50&when=${when}${category ? `&category=${category}` : ""}`);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: "", category: "social", location: "", starts_at: "", description: "" });
  const [file, setFile] = useState<File | null>(null);

  const attend = async (e: EventItem) => {
    try {
      const r = await api<{ data: EventItem }>(`/events/${e.id}/attend`, { method: "POST" });
      setData((d) => d && { ...d, data: d.data.map((x) => (x.id === e.id ? r.data : x)) });
    } catch (err) { toast((err as Error).message, "error"); }
  };
  const create = async () => {
    const body = new FormData();
    Object.entries(form).forEach(([k, v]) => body.set(k, v));
    if (file) body.set("image", file);
    try { await api("/events/add", { body }); setOpen(false); setFile(null); reload(); toast("Event published"); }
    catch (err) { toast((err as Error).message, "error"); }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Segmented value={when} onChange={setWhen} options={[{ value: "upcoming", label: "Upcoming" }, { value: "past", label: "Past" }]} />
        <select className="input w-auto py-1.5" value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
          <option value="">All categories</option>{data?.categories.map((c) => <option key={c} value={c} className="capitalize">{c}</option>)}
        </select>
        {data?.can_publish && <button className="btn-primary ml-auto" onClick={() => setOpen(true)}><Plus className="h-4 w-4" />New event</button>}
      </div>
      {!data ? <PageLoader /> : data.data.length === 0 ? <Empty icon={<CalendarDays className="h-8 w-8" />} title="No events here" /> : (
        <div className="grid gap-4 sm:grid-cols-2">
          {data.data.map((e) => (
            <article key={e.id} className="card flex flex-col overflow-hidden">
              {e.image ? <img src={e.image} alt="" className="h-36 w-full object-cover" /> : <div className="h-2 bg-gradient-to-r from-brand-600 to-violet-500" />}
              <div className="flex flex-1 flex-col p-5">
                <span className={cx("w-fit rounded-full px-2.5 py-0.5 text-xs font-medium capitalize", CAT_STYLE[e.category])}>{e.category}</span>
                <h3 className="mt-2 font-semibold">{e.name}</h3>
                <p className="mt-1 line-clamp-3 text-sm text-slate-600 dark:text-slate-400">{e.description}</p>
                <div className="mt-3 space-y-1 text-xs text-slate-500">
                  <div className="flex items-center gap-1.5"><CalendarDays className="h-3.5 w-3.5" />{fmtDateTime(e.starts_at)}</div>
                  {e.location && <div className="flex items-center gap-1.5"><MapPin className="h-3.5 w-3.5" />{e.location}</div>}
                  <div className="flex items-center gap-1.5"><Users className="h-3.5 w-3.5" />{e.going} going</div>
                </div>
                {when === "upcoming" && <button onClick={() => attend(e)} className={cx("mt-4", e.me_going ? "btn-outline" : "btn-primary")}>{e.me_going ? "You're going ✓" : "I'm going"}</button>}
              </div>
            </article>
          ))}
        </div>
      )}
      <Modal open={open} onClose={() => setOpen(false)} title="New event">
        <div className="space-y-3">
          <Field label="Name"><input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Category"><select className="input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{data?.categories.map((c) => <option key={c} value={c}>{c}</option>)}</select></Field>
            <Field label="Date and time"><input type="datetime-local" className="input" value={form.starts_at} onChange={(e) => setForm({ ...form, starts_at: e.target.value })} /></Field>
          </div>
          <Field label="Location"><input className="input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></Field>
          <Field label="Description"><textarea rows={3} className="input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
          <ImagePicker file={file} onChange={setFile} />
          <button className="btn-primary w-full" disabled={!form.name || !form.starts_at} onClick={create}>Publish event</button>
        </div>
      </Modal>
    </div>
  );
}

export default function News() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") === "events" ? "events" : "announcements";
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold tracking-tight">News</h1>
        <Segmented value={tab} onChange={(v) => setParams(v === "events" ? { tab: "events" } : {})}
          options={[{ value: "announcements", label: "Announcements" }, { value: "events", label: "Events" }]} />
      </div>
      {tab === "events" ? <Events /> : <Announcements />}
    </div>
  );
}
