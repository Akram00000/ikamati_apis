import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Camera, KeyRound, LogOut } from "lucide-react";
import { api, ApiError, ROLE_LABEL } from "../api";
import { useAuth } from "../auth";
import { Avatar, Field, useToast } from "../ui";

export default function ProfilePage() {
  const { user, refresh, logout } = useAuth();
  const toast = useToast();
  const [params] = useSearchParams();
  const u = user!;
  const [info, setInfo] = useState({ phone: u.phone ?? "", university: u.university ?? "" });
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [errors, setErrors] = useState<Record<string, string[]>>({});

  const upload = async (file: File | undefined) => {
    if (!file) return;
    const body = new FormData();
    body.set("file", file);
    try { await api("/profile/editProfilePicture", { body }); await refresh(); toast("Photo updated"); } catch (e) { toast((e as Error).message, "error"); }
  };
  const saveInfo = async () => {
    try { await api("/profile/editProfile", { body: info }); await refresh(); toast("Saved"); } catch (e) { toast((e as Error).message, "error"); }
  };
  const changePw = async () => {
    setErrors({});
    try { await api("/auth/change-password", { body: pw }); setPw({ current_password: "", new_password: "" }); await refresh(); toast("Password changed"); }
    catch (e) { if (e instanceof ApiError) { setErrors(e.details ?? {}); toast(e.message, "error"); } }
  };

  return (
    <div className="mx-auto max-w-xl space-y-6">
      {(u.must_change_password || params.get("first")) && u.must_change_password && (
        <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-900/20 dark:text-amber-100">
          Welcome! Your account was created with a temporary password. Choose your own password to continue.
        </div>
      )}
      <section className="card flex flex-col items-center p-6 text-center">
        <div className="relative">
          <Avatar name={`${u.first_name} ${u.last_name}`} src={u.profilepic} size={88} />
          <label className="absolute -bottom-1 -right-1 grid h-9 w-9 cursor-pointer place-items-center rounded-full bg-brand-600 text-white shadow" aria-label="Change photo">
            <Camera className="h-4 w-4" /><input type="file" accept="image/*" className="sr-only" onChange={(e) => upload(e.target.files?.[0])} />
          </label>
        </div>
        <h1 className="mt-3 text-xl font-semibold">{u.first_name} {u.last_name}</h1>
        <p className="text-sm text-slate-500">{ROLE_LABEL[u.role]} · ID {u.id}</p>
        <p className="text-sm text-slate-500">{u.residence?.name}{u.room ? ` · ${u.room.label}` : ""}</p>
      </section>

      {!u.must_change_password && (
        <section className="card space-y-3 p-6">
          <h2 className="font-semibold">Contact</h2>
          <Field label="Phone"><input className="input" value={info.phone} onChange={(e) => setInfo({ ...info, phone: e.target.value })} /></Field>
          {u.role === "student" && <Field label="University"><input className="input" value={info.university} onChange={(e) => setInfo({ ...info, university: e.target.value })} /></Field>}
          <button className="btn-primary" onClick={saveInfo}>Save</button>
        </section>
      )}

      <section className="card space-y-3 p-6">
        <h2 className="flex items-center gap-2 font-semibold"><KeyRound className="h-4 w-4" />Password</h2>
        <Field label={u.must_change_password ? "Temporary password" : "Current password"} error={errors.current_password?.[0]}>
          <input type="password" className="input" autoComplete="current-password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
        </Field>
        <Field label="New password" error={errors.new_password?.[0]}>
          <input type="password" className="input" autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} placeholder="8+ characters including a number" />
        </Field>
        <button className="btn-primary" disabled={!pw.current_password || !pw.new_password} onClick={changePw}>Change password</button>
      </section>

      <button className="btn-outline w-full md:hidden" onClick={logout}><LogOut className="h-4 w-4" />Sign out</button>
    </div>
  );
}
