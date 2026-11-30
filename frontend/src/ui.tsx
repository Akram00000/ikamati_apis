import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { ImagePlus, Loader2, X } from "lucide-react";

export function cx(...c: (string | false | null | undefined)[]) { return c.filter(Boolean).join(" "); }

const PALETTE = ["bg-indigo-600", "bg-teal-600", "bg-amber-600", "bg-rose-600", "bg-sky-600", "bg-violet-600", "bg-emerald-600"];
const hash = (s: string) => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 0);

export function Avatar({ name, src, size = 36 }: { name: string; src?: string | null; size?: number }) {
  const initials = name.split(/\s+/).slice(0, 2).map((w) => w[0]?.toUpperCase()).join("");
  if (src) return <img src={src} alt="" className="shrink-0 rounded-full object-cover" style={{ width: size, height: size }} />;
  return <div className={cx("grid shrink-0 place-items-center rounded-full font-semibold text-white", PALETTE[hash(name) % PALETTE.length])}
    style={{ width: size, height: size, fontSize: size * 0.38 }} aria-hidden>{initials}</div>;
}

export function Spinner({ className }: { className?: string }) { return <Loader2 className={cx("h-5 w-5 animate-spin text-brand-600", className)} />; }
export function PageLoader() { return <div className="grid min-h-[40vh] place-items-center"><Spinner className="h-8 w-8" /></div>; }

export function Empty({ icon, title, children }: { icon?: ReactNode; title: string; children?: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-2 px-6 py-10 text-center">
      {icon && <div className="text-slate-400">{icon}</div>}
      <div className="font-medium">{title}</div>
      {children && <div className="text-sm text-slate-500">{children}</div>}
    </div>
  );
}

export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  useEffect(() => {
    if (!open) return;
    const k = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/50 backdrop-blur-sm sm:items-center sm:p-4" onClick={onClose}>
      <div role="dialog" aria-modal aria-label={title} onClick={(e) => e.stopPropagation()} className="card max-h-[92vh] w-full overflow-y-auto rounded-b-none p-6 sm:max-w-lg sm:rounded-2xl">
        <div className="mb-4 flex items-start justify-between gap-4">
          <h2 className="text-lg font-semibold">{title}</h2>
          <button onClick={onClose} className="btn-ghost -m-2 p-2" aria-label="Close"><X className="h-5 w-5" /></button>
        </div>
        {children}
      </div>
    </div>
  );
}

type Toast = { id: number; text: string; tone: "ok" | "error" };
const ToastCtx = createContext<(text: string, tone?: "ok" | "error") => void>(() => {});
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const push = useCallback((text: string, tone: "ok" | "error" = "ok") => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, text, tone }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3800);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="pointer-events-none fixed inset-x-0 bottom-20 z-[60] flex flex-col items-center gap-2 px-4 md:bottom-6">
        {toasts.map((t) => <div key={t.id} role="status" className={cx("rounded-xl px-4 py-2 text-sm font-medium text-white shadow-lg", t.tone === "ok" ? "bg-slate-900 dark:bg-slate-700" : "bg-rose-600")}>{t.text}</div>)}
      </div>
    </ToastCtx.Provider>
  );
}
export const useToast = () => useContext(ToastCtx);

export function Field({ label, error, children }: { label: string; error?: string; children: ReactNode }) {
  return <label className="block"><span className="label">{label}</span>{children}{error && <span className="mt-1 block text-xs text-rose-600">{error}</span>}</label>;
}

export function ImagePicker({ file, onChange }: { file: File | null; onChange: (f: File | null) => void }) {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!file) { setUrl(null); return; }
    const u = URL.createObjectURL(file);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);
  return (
    <div className="flex items-center gap-3">
      <label className="btn-outline cursor-pointer"><ImagePlus className="h-4 w-4" />{file ? "Change photo" : "Add a photo"}
        <input type="file" accept="image/*" className="sr-only" onChange={(e) => onChange(e.target.files?.[0] ?? null)} />
      </label>
      {url && <><img src={url} alt="" className="h-12 w-12 rounded-lg object-cover" /><button type="button" className="text-xs text-rose-600" onClick={() => onChange(null)}>Remove</button></>}
    </div>
  );
}

export function Segmented<T extends string>({ value, options, onChange }: { value: T; options: { value: T; label: string }[]; onChange: (v: T) => void }) {
  return (
    <div className="inline-flex rounded-xl bg-slate-200/70 p-1 dark:bg-slate-800">
      {options.map((o) => (
        <button key={o.value} onClick={() => onChange(o.value)} className={cx("rounded-lg px-3 py-1.5 text-sm font-medium transition", value === o.value ? "bg-white shadow-sm dark:bg-slate-700" : "text-slate-600 dark:text-slate-400")}>{o.label}</button>
      ))}
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const tone: Record<string, string> = {
    open: "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200",
    in_progress: "bg-sky-100 text-sky-800 dark:bg-sky-900/40 dark:text-sky-200",
    resolved: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200",
    pending: "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200",
    accepted: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200",
    rejected: "bg-rose-100 text-rose-800 dark:bg-rose-900/40 dark:text-rose-200",
  };
  return <span className={cx("rounded-full px-2.5 py-0.5 text-xs font-medium capitalize", tone[status] ?? "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300")}>{status.replace("_", " ")}</span>;
}
