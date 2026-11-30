import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { BedDouble, ChefHat, ShieldCheck, Wrench, ClipboardList } from "lucide-react";
import { useAuth } from "../auth";
import { Logo } from "../Layout";
import { Field } from "../ui";

const DEMO = [
  { id: "20260001", label: "Student", hint: "Yasmine, Bloc A room 12: has a swap request", icon: BedDouble },
  { id: "S0004", label: "Maintenance", hint: "work orders queue", icon: Wrench },
  { id: "S0003", label: "Canteen", hint: "edits the weekly menu", icon: ChefHat },
  { id: "S0002", label: "Administration", hint: "announcements, events, swaps", icon: ClipboardList },
  { id: "S0001", label: "Director", hint: "occupancy, accounts and overview", icon: ShieldCheck },
];

export default function Login() {
  const { user, login } = useAuth();
  const nav = useNavigate();
  const [id, setId] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/" replace />;

  const go = async (uid: string, pw: string) => {
    setBusy(true); setError("");
    try { await login(uid, pw); nav("/"); } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden overflow-hidden bg-gradient-to-br from-brand-700 via-brand-600 to-violet-500 p-12 text-white lg:flex lg:flex-col lg:justify-between">
        <Logo light />
        <div className="relative max-w-md">
          <h1 className="text-4xl font-bold tracking-tight">Your residence, in one place.</h1>
          <p className="mt-4 text-lg text-indigo-100">Today's menu, announcements and events, repair requests, room swaps and lost & found, for students and residence staff.</p>
        </div>
        <div className="absolute -bottom-24 -right-24 h-80 w-80 rounded-full bg-white/10 blur-2xl" />
        <p className="relative text-sm text-indigo-200">Demo residence with fictional people and data.</p>
      </div>
      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <div className="lg:hidden"><Logo /></div>
          <h2 className="mt-8 text-2xl font-bold tracking-tight lg:mt-0">Sign in</h2>
          <p className="mt-1 text-sm text-slate-500">Use the ID on your residence card.</p>
          <form className="mt-6 space-y-4" onSubmit={(e) => { e.preventDefault(); go(id, password); }}>
            <Field label="Residence ID"><input className="input" value={id} onChange={(e) => setId(e.target.value)} autoComplete="username" required placeholder="e.g. 20260001" /></Field>
            <Field label="Password"><input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required /></Field>
            {error && <p className="text-sm text-rose-600">{error}</p>}
            <button className="btn-primary w-full" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          </form>
          <div className="mt-8">
            <div className="mb-3 text-sm font-semibold">Or try a demo account <span className="font-normal text-slate-500">(password Demo1234)</span></div>
            <div className="grid gap-2">
              {DEMO.map((d) => (
                <button key={d.id} disabled={busy} onClick={() => go(d.id, "Demo1234")} className="card flex items-center gap-3 p-3 text-left transition hover:border-brand-500">
                  <d.icon className="h-5 w-5 shrink-0 text-brand-600" />
                  <span className="min-w-0"><span className="block text-sm font-medium">{d.label} <span className="font-normal text-slate-400">· {d.id}</span></span><span className="block truncate text-xs text-slate-500">{d.hint}</span></span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
