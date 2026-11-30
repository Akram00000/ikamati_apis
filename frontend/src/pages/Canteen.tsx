import { useEffect, useState } from "react";
import { Coffee, Moon, Pencil, Sun } from "lucide-react";
import { api, todayKey, useLoad } from "../api";
import { Empty, Field, Modal, PageLoader, cx, useToast } from "../ui";

type Meal = Record<string, string | null>;
export interface DayMenu { day: string; updated_at?: string; breakfast?: Meal; lunch?: Meal; dinner?: Meal }
const DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
const MEALS = [
  { key: "breakfast", label: "Breakfast", time: "7:00 – 9:30", icon: Coffee, fields: [["main_meal", "Main"], ["cakes", "Pastry / drink"]] },
  { key: "lunch", label: "Lunch", time: "12:00 – 14:00", icon: Sun, fields: [["protein", "Protein"], ["salad", "Salad"], ["main_meal", "Main dish"], ["dessert", "Dessert"]] },
  { key: "dinner", label: "Dinner", time: "18:30 – 20:30", icon: Moon, fields: [["protein", "Protein"], ["salad", "Salad"], ["main_meal", "Main dish"], ["dessert", "Dessert"]] },
] as const;

export default function Canteen() {
  const toast = useToast();
  const { data, reload } = useLoad<{ data: DayMenu[]; can_edit: boolean }>("/canteen/getMenu");
  const [day, setDay] = useState(todayKey());
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({});
  const menu = data?.data.find((d) => d.day === day);
  const hasMenu = !!menu?.lunch;

  useEffect(() => {
    if (!editing || !menu) return;
    const f: Record<string, string> = {};
    MEALS.forEach((m) => m.fields.forEach(([k]) => { f[`${m.key}_${k}`] = (menu[m.key as keyof DayMenu] as Meal | undefined)?.[k] ?? ""; }));
    setForm(f);
  }, [editing, menu]);

  const save = async () => {
    try { await api("/canteen/editMenu", { body: { day, ...form } }); setEditing(false); reload(); toast("Menu saved"); }
    catch (e) { toast((e as Error).message, "error"); }
  };

  if (!data) return <PageLoader />;
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-bold tracking-tight">Canteen menu</h1>
        {data.can_edit && <button className="btn-primary" onClick={() => setEditing(true)}><Pencil className="h-4 w-4" />Edit {day}</button>}
      </div>
      <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
        {DAYS.map((d) => (
          <button key={d} onClick={() => setDay(d)} className={cx("shrink-0 rounded-xl px-4 py-2 text-sm font-medium capitalize transition",
            day === d ? "bg-brand-600 text-white shadow" : "bg-white text-slate-600 hover:bg-slate-50 dark:bg-slate-900 dark:text-slate-300")}>
            {d.slice(0, 3)}{d === todayKey() && <span className="ml-1 text-xs opacity-75">today</span>}
          </button>
        ))}
      </div>
      {!hasMenu ? <Empty title="No menu published for this day">The canteen team publishes the week's menu every weekend.</Empty> : (
        <div className="grid gap-4 md:grid-cols-3">
          {MEALS.map((m) => {
            const meal = menu![m.key as keyof DayMenu] as Meal;
            return (
              <section key={m.key} className="card p-5">
                <div className="flex items-center gap-3">
                  <div className="grid h-10 w-10 place-items-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-900/30"><m.icon className="h-5 w-5" /></div>
                  <div><h2 className="font-semibold">{m.label}</h2><div className="text-xs text-slate-500">{m.time}</div></div>
                </div>
                <dl className="mt-4 space-y-2">
                  {m.fields.map(([k, label]) => meal?.[k] && (
                    <div key={k}><dt className="text-xs uppercase tracking-wide text-slate-400">{label}</dt><dd className="text-sm font-medium">{meal[k]}</dd></div>
                  ))}
                </dl>
              </section>
            );
          })}
        </div>
      )}
      <Modal open={editing} onClose={() => setEditing(false)} title={`Menu for ${day}`}>
        <div className="space-y-5">
          {MEALS.map((m) => (
            <fieldset key={m.key} className="space-y-2">
              <legend className="mb-1 text-sm font-semibold">{m.label}</legend>
              {m.fields.map(([k, label]) => (
                <Field key={k} label={label}><input className="input" value={form[`${m.key}_${k}`] ?? ""} onChange={(e) => setForm({ ...form, [`${m.key}_${k}`]: e.target.value })} /></Field>
              ))}
            </fieldset>
          ))}
          <button className="btn-primary w-full" onClick={save}>Save menu</button>
        </div>
      </Modal>
    </div>
  );
}
