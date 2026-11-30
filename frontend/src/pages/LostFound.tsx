import { useState } from "react";
import { CheckCircle2, MapPin, PackageSearch, Plus, Trash2 } from "lucide-react";
import { api, timeAgo, useLoad, type Person } from "../api";
import { useAuth } from "../auth";
import { Avatar, Empty, Field, ImagePicker, Modal, PageLoader, Segmented, cx, useToast } from "../ui";

interface Item { id: string; kind: "lost" | "found"; text: string; location: string | null; image: string | null; resolved: boolean; created_at: string; user: Person | null }

export default function LostFound() {
  const { user } = useAuth();
  const toast = useToast();
  const [kind, setKind] = useState<"all" | "lost" | "found">("all");
  const { data, reload } = useLoad<{ data: Item[] }>(`/lost_items/getAll?limit=50${kind !== "all" ? `&kind=${kind}` : ""}`);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState<{ kind: "lost" | "found"; text: string; location: string }>({ kind: "lost", text: "", location: "" });
  const [file, setFile] = useState<File | null>(null);

  const post = async () => {
    const body = new FormData();
    Object.entries(form).forEach(([k, v]) => body.set(k, v));
    if (file) body.set("image", file);
    try { await api("/lost_items/add", { body }); setOpen(false); setForm({ kind: "lost", text: "", location: "" }); setFile(null); reload(); toast("Posted"); }
    catch (e) { toast((e as Error).message, "error"); }
  };
  const resolve = async (i: Item) => {
    try { await api("/lost_items/edit", { body: { id: i.id, resolved: true } }); reload(); toast("Marked as returned"); } catch (e) { toast((e as Error).message, "error"); }
  };
  const remove = async (i: Item) => {
    if (!confirm("Delete this post?")) return;
    try { await api("/lost_items/delete", { method: "DELETE", body: { id: i.id } }); reload(); } catch (e) { toast((e as Error).message, "error"); }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold tracking-tight">Lost & found</h1>
        <button className="btn-primary" onClick={() => setOpen(true)}><Plus className="h-4 w-4" />Post an item</button>
      </div>
      <Segmented value={kind} onChange={setKind} options={[{ value: "all", label: "All" }, { value: "lost", label: "Lost" }, { value: "found", label: "Found" }]} />
      {!data ? <PageLoader /> : data.data.length === 0 ? <Empty icon={<PackageSearch className="h-8 w-8" />} title="Nothing reported" /> : (
        <div className="grid gap-4 sm:grid-cols-2">
          {data.data.map((i) => (
            <article key={i.id} className="card overflow-hidden">
              {i.image && <img src={i.image} alt="" className="h-40 w-full object-cover" />}
              <div className="p-5">
                <span className={cx("rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase", i.kind === "lost" ? "bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-200" : "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-200")}>{i.kind}</span>
                <p className="mt-2 text-sm font-medium">{i.text}</p>
                {i.location && <p className="mt-1 flex items-center gap-1 text-xs text-slate-500"><MapPin className="h-3 w-3" />{i.location}</p>}
                <div className="mt-3 flex items-center gap-2 text-xs text-slate-500">
                  <Avatar name={`${i.user?.first_name} ${i.user?.last_name}`} src={i.user?.profile_picture} size={20} />{i.user?.first_name} · {timeAgo(i.created_at)}
                </div>
                {i.user?.id === user!.id && (
                  <div className="mt-3 flex gap-2">
                    <button className="btn-outline px-3 py-1.5" onClick={() => resolve(i)}><CheckCircle2 className="h-4 w-4" />{i.kind === "lost" ? "Found it" : "Returned"}</button>
                    <button className="btn-ghost px-3 py-1.5 text-rose-600" onClick={() => remove(i)}><Trash2 className="h-4 w-4" /></button>
                  </div>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
      <Modal open={open} onClose={() => setOpen(false)} title="Post an item">
        <div className="space-y-3">
          <Segmented value={form.kind} onChange={(k) => setForm({ ...form, kind: k })} options={[{ value: "lost", label: "I lost something" }, { value: "found", label: "I found something" }]} />
          <Field label="Description"><textarea rows={3} className="input" value={form.text} onChange={(e) => setForm({ ...form, text: e.target.value })} placeholder="Colour, brand, anything distinctive" /></Field>
          <Field label="Where?"><input className="input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="e.g. Canteen, Bloc B stairs" /></Field>
          <ImagePicker file={file} onChange={setFile} />
          <button className="btn-primary w-full" disabled={form.text.trim().length < 3} onClick={post}>Post</button>
        </div>
      </Modal>
    </div>
  );
}
