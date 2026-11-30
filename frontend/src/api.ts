import { useCallback, useEffect, useState } from "react";

export type Role = "student" | "director" | "administration" | "canteen" | "maintenance";
export const ROLE_LABEL: Record<Role, string> = {
  student: "Student", director: "Director", administration: "Administration", canteen: "Canteen", maintenance: "Maintenance",
};
export interface Person { id: string; first_name: string; last_name: string; role: Role; profile_picture: string | null }
export interface Room { id: string; bloc: string; level: number; room_number: number; capacity: number; label: string; occupants?: number; available?: boolean }
export interface Profile {
  id: string; first_name: string; last_name: string; role: Role; profilepic: string | null; phone: string | null; university: string | null;
  must_change_password: boolean; residence: { id: string; name: string; city: string | null } | null; room: Room | null;
}

export class ApiError extends Error {
  constructor(message: string, public status: number, public details?: Record<string, string[]>) { super(message); }
}

const KEY = "ikamati.session";
let memory: string | null = null;
export const session = {
  get(): { access: string; refresh: string } | null {
    try { const v = localStorage.getItem(KEY); return v ? JSON.parse(v) : null; } catch { return memory ? JSON.parse(memory) : null; }
  },
  set(v: { access: string; refresh: string } | null) {
    memory = v ? JSON.stringify(v) : null;
    try { if (v) localStorage.setItem(KEY, JSON.stringify(v)); else localStorage.removeItem(KEY); } catch { /* blocked */ }
  },
};

async function refreshAccess(): Promise<boolean> {
  const s = session.get();
  if (!s?.refresh) return false;
  const res = await fetch("/api/auth/refresh", { method: "POST", headers: { Authorization: `Bearer ${s.refresh}` } });
  if (!res.ok) return false;
  const data = await res.json();
  session.set({ ...s, access: data.access_token });
  return true;
}

/** JSON or multipart (pass a FormData body) request to the API, refreshing an expired access token once. */
export async function api<T>(path: string, options: { method?: string; body?: unknown } = {}, retry = true): Promise<T> {
  const headers: Record<string, string> = {};
  const s = session.get();
  if (s) headers.Authorization = `Bearer ${s.access}`;
  const isForm = options.body instanceof FormData;
  if (options.body && !isForm) headers["Content-Type"] = "application/json";
  const res = await fetch(`/api${path}`, {
    method: options.method ?? (options.body ? "POST" : "GET"), headers,
    body: options.body ? (isForm ? (options.body as FormData) : JSON.stringify(options.body)) : undefined,
  });
  if (res.status === 401 && retry && s && (await refreshAccess())) return api<T>(path, options, false);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(data.error ?? `Request failed (${res.status})`, res.status, data.details);
  return data as T;
}

/** Fetch on mount and whenever `path` changes; `reload` refetches. */
export function useLoad<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!path) return;
    let alive = true;
    api<T>(path).then((d) => alive && (setData(d), setError(null))).catch((e) => alive && setError(e));
    return () => { alive = false; };
  }, [path, tick]);
  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { data, error, reload, setData };
}

const z = (iso: string) => new Date(iso + (iso.endsWith("Z") ? "" : "Z"));
export const timeAgo = (iso: string) => {
  const s = (Date.now() - z(iso).getTime()) / 1000;
  if (s < 0) return z(iso).toLocaleString(undefined, { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  for (const [sec, n] of [[86400 * 30, "month"], [86400, "day"], [3600, "hour"], [60, "minute"]] as const) {
    if (s >= sec) { const k = Math.floor(s / sec); return `${k} ${n}${k > 1 ? "s" : ""} ago`; }
  }
  return "just now";
};
export const fmtDateTime = (iso: string) =>
  z(iso).toLocaleString(undefined, { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
export const todayKey = () => ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"][new Date().getDay()];
