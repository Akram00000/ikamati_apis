import { useState } from "react";
import { ArrowLeftRight, BedDouble, Check, DoorOpen, X } from "lucide-react";
import { api, timeAgo, useLoad, type Person, type Room } from "../api";
import { useAuth } from "../auth";
import { Avatar, Empty, Field, Modal, PageLoader, StatusBadge, cx, useToast } from "../ui";

interface Swap { id: string; status: string; message: string | null; created_at: string; requester: Person; requested: Person; requester_room: Room; requested_room: Room }

export default function MyRoom() {
  const { user, refresh } = useAuth();
  const toast = useToast();
  const swaps = useLoad<{ incoming: Swap[]; outgoing: Swap[] }>("/room_swap/get-room-swap-requests");
  const [bloc, setBloc] = useState("");
  const [onlyFree, setOnlyFree] = useState(false);
  const rooms = useLoad<{ data: Room[]; blocs: string[] }>(`/rooms/getRooms?${bloc ? `bloc=${bloc}&` : ""}${onlyFree ? "available=1" : ""}`);
  const mates = useLoad<{ data: Person[] }>(user!.room ? `/rooms/${user!.room.id}/occupants` : null);
  const [target, setTarget] = useState<Room | null>(null);
  const [occupants, setOccupants] = useState<Person[]>([]);
  const [who, setWho] = useState("");
  const [message, setMessage] = useState("");

  const pick = async (r: Room) => {
    setTarget(r); setMessage("");
    if (!r.available) {
      const o = await api<{ data: Person[] }>(`/rooms/${r.id}/occupants`);
      setOccupants(o.data); setWho(o.data[0]?.id ?? "");
    }
  };
  const send = async () => {
    try {
      const r = await api<{ message: string; moved: boolean }>("/room_swap/request-room-swap", { body: { room_id: target!.id, requested_user_id: who || undefined, message } });
      toast(r.message); setTarget(null);
      if (r.moved) { await refresh(); rooms.reload(); mates.reload(); }
      swaps.reload();
    } catch (e) { toast((e as Error).message, "error"); }
  };
  const act = async (s: Swap, action: "accept" | "refuse") => {
    try {
      await api(`/room_swap/${action}-room-swap/${s.id}`, { method: "POST" });
      toast(action === "accept" ? "Rooms swapped" : "Request closed");
      swaps.reload();
      if (action === "accept") { await refresh(); rooms.reload(); mates.reload(); }
    } catch (e) { toast((e as Error).message, "error"); }
  };

  const room = user!.room;
  const incoming = swaps.data?.incoming.filter((s) => s.status === "pending") ?? [];
  const history = [...(swaps.data?.outgoing ?? []), ...(swaps.data?.incoming.filter((s) => s.status !== "pending") ?? [])]
    .sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 6);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">My room</h1>
      <section className="card flex flex-wrap items-center gap-5 p-6">
        <div className="grid h-16 w-16 place-items-center rounded-2xl bg-brand-50 text-brand-600 dark:bg-brand-900/30"><BedDouble className="h-8 w-8" /></div>
        <div className="flex-1">
          <div className="text-sm text-slate-500">{user!.residence?.name}</div>
          <div className="text-xl font-semibold">{room ? room.label : "No room assigned"}</div>
          {room && <div className="text-sm text-slate-500">{room.capacity === 1 ? "Single room" : `Shared room · ${room.capacity} beds`}</div>}
        </div>
        {(mates.data?.data ?? []).filter((m) => m.id !== user!.id).map((m) => (
          <div key={m.id} className="flex items-center gap-2 text-sm"><Avatar name={`${m.first_name} ${m.last_name}`} src={m.profile_picture} size={28} />Roommate: {m.first_name}</div>
        ))}
      </section>

      {incoming.length > 0 && (
        <section className="space-y-3">
          <h2 className="font-semibold">Swap requests for you</h2>
          {incoming.map((s) => (
            <div key={s.id} className="card flex flex-wrap items-center gap-4 p-5 ring-2 ring-amber-400/40">
              <Avatar name={`${s.requester.first_name} ${s.requester.last_name}`} src={s.requester.profile_picture} />
              <div className="min-w-0 flex-1">
                <div className="text-sm"><b>{s.requester.first_name} {s.requester.last_name}</b> wants to swap: you would move to <b>{s.requester_room.label}</b></div>
                {s.message && <p className="mt-1 text-sm italic text-slate-500">“{s.message}”</p>}
                <div className="mt-1 text-xs text-slate-400">{timeAgo(s.created_at)}</div>
              </div>
              <div className="flex gap-2">
                <button className="btn-outline" onClick={() => act(s, "refuse")}><X className="h-4 w-4" />Decline</button>
                <button className="btn-primary" onClick={() => act(s, "accept")}><Check className="h-4 w-4" />Accept swap</button>
              </div>
            </div>
          ))}
        </section>
      )}

      <section className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="mr-auto font-semibold">Find another room</h2>
          <select className="input w-auto py-1.5" value={bloc} onChange={(e) => setBloc(e.target.value)} aria-label="Bloc">
            <option value="">All blocs</option>{rooms.data?.blocs.map((b) => <option key={b} value={b}>Bloc {b}</option>)}
          </select>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={onlyFree} onChange={(e) => setOnlyFree(e.target.checked)} className="accent-brand-600" />Free beds only</label>
        </div>
        {!rooms.data ? <PageLoader /> : (
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-5">
            {rooms.data.data.map((r) => (
              <button key={r.id} onClick={() => pick(r)} className={cx("card p-3 text-left transition hover:border-brand-500", r.available && "border-emerald-300 dark:border-emerald-800")}>
                <div className="text-xs text-slate-500">Bloc {r.bloc} · L{r.level}</div>
                <div className="font-semibold">Room {r.room_number}</div>
                <div className={cx("mt-1 text-xs", r.available ? "text-emerald-600" : "text-slate-400")}>{r.available ? `${r.capacity - (r.occupants ?? 0)} free bed${r.capacity - (r.occupants ?? 0) > 1 ? "s" : ""}` : "Full · ask to swap"}</div>
              </button>
            ))}
          </div>
        )}
      </section>

      {history.length > 0 && (
        <section className="card p-5">
          <h2 className="mb-3 font-semibold">Recent requests</h2>
          <ul className="divide-y divide-slate-100 dark:divide-slate-800">
            {history.map((s) => {
              const mine = s.requester.id === user!.id;
              return (
                <li key={s.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <span className="flex min-w-0 items-center gap-2"><ArrowLeftRight className="h-4 w-4 shrink-0 text-slate-400" /><span className="truncate">{mine ? `You → ${s.requested.first_name} (${s.requested_room.label})` : `${s.requester.first_name} → you`}</span></span>
                  <span className="flex items-center gap-2">
                    <StatusBadge status={s.status} />
                    {mine && s.status === "pending" && <button className="text-xs text-rose-600" onClick={() => act(s, "refuse")}>Cancel</button>}
                  </span>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <Modal open={!!target} onClose={() => setTarget(null)} title={target ? target.label : ""}>
        {target?.available ? (
          <div className="space-y-4">
            <p className="flex items-start gap-2 text-sm"><DoorOpen className="mt-0.5 h-5 w-5 text-emerald-600" />This room has a free bed. You can move in now; your current room will be freed.</p>
            <button className="btn-primary w-full" onClick={send}>Move to this room</button>
          </div>
        ) : occupants.length === 0 ? <Empty title="Loading occupants…" /> : (
          <div className="space-y-4">
            <p className="text-sm text-slate-500">This room is full. Ask an occupant to swap rooms with you; they must accept.</p>
            <Field label="Swap with">
              <select className="input" value={who} onChange={(e) => setWho(e.target.value)}>{occupants.map((o) => <option key={o.id} value={o.id}>{o.first_name} {o.last_name}</option>)}</select>
            </Field>
            <Field label="Message (optional)"><textarea className="input" rows={3} maxLength={300} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Why would you like to swap?" /></Field>
            <button className="btn-primary w-full" onClick={send}><ArrowLeftRight className="h-4 w-4" />Send swap request</button>
          </div>
        )}
      </Modal>
    </div>
  );
}
