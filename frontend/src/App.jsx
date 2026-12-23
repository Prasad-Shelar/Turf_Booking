import { useCallback, useEffect, useState } from "react";
import { api, saveTokens, clearTokens, hasTokens } from "./api.js";

const icons = { football: "⚽", cricket: "🏏", badminton: "🏸", tennis: "🎾", basketball: "🏀" };
const icon = (sport) => icons[sport.toLowerCase()] || "🏟️";
const time = (t) => t.slice(0, 5);
const day = (d) => new Date(d + "T00:00").toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });
const values = (e) => Object.fromEntries(new FormData(e.currentTarget));

export default function App() {
  const [user, setUser] = useState(null);
  const [page, setPage] = useState("turfs");
  const [toast, setToast] = useState(null);

  // Runs an action and shows its success or error message.
  const run = useCallback(async (action, message) => {
    try {
      await action();
      if (message) setToast({ text: message });
    } catch (e) {
      setToast({ text: e.message, bad: true });
    }
  }, []);

  const loadUser = () => api("me/").then(setUser);
  useEffect(() => { if (hasTokens()) loadUser().catch(clearTokens); }, []);
  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => setToast(null), 3500);
    return () => clearTimeout(id);
  }, [toast]);

  const logout = () => { clearTokens(); setUser(null); setPage("turfs"); };
  const second = user?.role === "owner" ? ["dashboard", "Dashboard"] : ["bookings", "My bookings"];

  return (
    <>
      <nav>
        <b className="logo">⚡ TurfZone</b>
        {user && (
          <div>
            {[["turfs", "Turfs"], second].map(([key, label]) => (
              <button key={key} className={page === key ? "tab on" : "tab"} onClick={() => setPage(key)}>{label}</button>
            ))}
            <button className="tab" onClick={logout}>Log out ({user.username})</button>
          </div>
        )}
      </nav>
      <main>
        {!user ? <Auth run={run} loadUser={loadUser} />
          : page === "turfs" ? <Turfs user={user} run={run} />
          : page === "bookings" ? <Bookings run={run} />
          : <Dashboard run={run} />}
      </main>
      {toast && <div className={toast.bad ? "toast bad" : "toast"} role="status">{toast.text}</div>}
    </>
  );
}

function Auth({ run, loadUser }) {
  const [signup, setSignup] = useState(false);
  const submit = (e) => {
    e.preventDefault();
    const data = values(e);
    run(async () => {
      if (signup) await api("register/", data);
      saveTokens(await api("login/", data));
      await loadUser();
    });
  };
  return (
    <section className="hero">
      <div>
        <h1>Book your turf.<br /><span>Play your game.</span></h1>
        <p>Find a free slot and confirm it in seconds. No double bookings.</p>
      </div>
      <form className="card" onSubmit={submit}>
        <h2>{signup ? "Create account" : "Welcome back"}</h2>
        <input name="username" placeholder="Username" required />
        {signup && <input name="email" type="email" placeholder="Email" />}
        <input name="password" type="password" placeholder="Password" required />
        {signup && (
          <select name="role">
            <option value="customer">I want to play</option>
            <option value="owner">I own a turf</option>
          </select>
        )}
        <button className="btn">{signup ? "Sign up" : "Log in"}</button>
        <button type="button" className="link" onClick={() => setSignup(!signup)}>
          {signup ? "Already registered? Log in" : "New here? Create an account"}
        </button>
      </form>
    </section>
  );
}

function Turfs({ user, run }) {
  const [turfs, setTurfs] = useState(null);
  const [mine, setMine] = useState([]);
  const [open, setOpen] = useState(null);
  const [slots, setSlots] = useState([]);
  const owner = user.role === "owner";

  const load = () => run(async () => {
    setTurfs(await api("turfs/"));
    if (owner) setMine((await api("owner/dashboard/")).turfs.map((t) => t.id));
  });
  useEffect(() => { load(); }, []);

  const show = (id) => { setOpen(id); setSlots([]); run(async () => setSlots(await api(`turfs/${id}/slots/`))); };
  const add = (e, path, done, message) => {
    e.preventDefault();
    const form = e.currentTarget;
    const data = values(e);
    run(async () => { await api(path, data); form.reset(); done(); }, message);
  };

  if (!turfs) return <p>Loading turfs… the first visit can take a minute.</p>;
  return (
    <>
      <h2>{owner ? "Turfs" : "Choose your ground"}</h2>
      {owner && (
        <form className="card row" onSubmit={(e) => add(e, "turfs/", load, "Turf added")}>
          <input name="name" placeholder="Turf name" required />
          <input name="location" placeholder="Location" required />
          <input name="sport_type" placeholder="Sport" required />
          <input name="price_per_hour" type="number" min="1" placeholder="₹ per hour" required />
          <button className="btn">Add turf</button>
        </form>
      )}
      {turfs.length === 0 && <p>No turfs yet. An owner account can add the first one.</p>}
      <div className="grid">
        {turfs.map((t) => (
          <article className="card turf" key={t.id}>
            <div className="pitch">{icon(t.sport_type)}</div>
            <h3>{t.name}</h3>
            <p>📍 {t.location} · {t.sport_type}</p>
            <p className="price">₹{Number(t.price_per_hour)}<small> / hour</small></p>
            <button className="btn" onClick={() => (open === t.id ? setOpen(null) : show(t.id))}>
              {open === t.id ? "Hide slots" : "View slots"}
            </button>
            {open === t.id && (
              <div className="slots">
                {slots.length === 0 && <p>No free slots right now.</p>}
                {slots.map((s) => (
                  <button key={s.id} className="chip" disabled={owner}
                    onClick={() => run(async () => { await api("bookings/", { slot: s.id }); show(t.id); }, "Slot booked! 🎉")}>
                    {day(s.date)} · {time(s.start_time)}–{time(s.end_time)} · ₹{Number(s.price)}
                  </button>
                ))}
                {mine.includes(t.id) && (
                  <form onSubmit={(e) => add(e, `turfs/${t.id}/slots/`, () => show(t.id), "Slot added")}>
                    <input name="date" type="date" required />
                    <input name="start_time" type="time" required />
                    <input name="end_time" type="time" required />
                    <input name="price" type="number" min="1" defaultValue={Number(t.price_per_hour)} required />
                    <button className="btn">Add slot</button>
                  </form>
                )}
              </div>
            )}
          </article>
        ))}
      </div>
    </>
  );
}

function Bookings({ run }) {
  const [list, setList] = useState(null);
  const [turfs, setTurfs] = useState([]);
  const load = () => run(async () => { setTurfs(await api("turfs/")); setList(await api("bookings/")); });
  useEffect(() => { load(); }, []);
  if (!list) return <p>Loading…</p>;
  return (
    <>
      <h2>My bookings</h2>
      {list.length === 0 && <p>No bookings yet. Pick a turf and book a slot.</p>}
      {list.map((b) => {
        const s = b.slot_details;
        return (
          <article className="card line" key={b.id}>
            <div>
              <h3>{turfs.find((t) => t.id === s.turf)?.name}</h3>
              <p>{day(s.date)} · {time(s.start_time)}–{time(s.end_time)} · ₹{Number(s.price)}</p>
            </div>
            <span className={"badge " + b.status}>{b.status}</span>
            {b.status === "confirmed" && (
              <button className="tab" onClick={() => run(async () => { await api(`bookings/${b.id}/cancel/`, {}); load(); }, "Booking cancelled")}>Cancel</button>
            )}
          </article>
        );
      })}
    </>
  );
}

function Dashboard({ run }) {
  const [data, setData] = useState(null);
  useEffect(() => { run(async () => setData(await api("owner/dashboard/"))); }, []);
  if (!data) return <p>Loading…</p>;
  return (
    <>
      <h2>Owner dashboard</h2>
      <div className="grid">
        <article className="card stat"><p>Total earnings</p><strong>₹{Number(data.total_earnings)}</strong></article>
        {data.turfs.map((t) => (
          <article className="card stat" key={t.id}>
            <p>{t.name}</p><strong>₹{Number(t.earnings)}</strong>
            <p>{t.confirmed_bookings} confirmed · {t.cancelled_bookings} cancelled</p>
          </article>
        ))}
      </div>
      <h2>Upcoming bookings</h2>
      {data.upcoming_bookings.length === 0 && <p>Nothing booked yet.</p>}
      {data.upcoming_bookings.map((b) => (
        <article className="card line" key={b.id}>
          <h3>{b.turf}</h3><p>{b.customer} · {day(b.date)} · {time(b.start_time)}</p>
        </article>
      ))}
    </>
  );
}
