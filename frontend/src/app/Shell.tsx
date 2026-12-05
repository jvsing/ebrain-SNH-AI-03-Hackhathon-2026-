import { lazy, Suspense, useState } from "react";
import { Link, Navigate, NavLink, Route, Routes, useLocation } from "react-router";
import { Box, House, ListTree, Plug } from "lucide-react";
import Modal from "../components/Modal";
import { RequestPending } from "../components/RequestState";
import type { Schema } from "../lib/api/types";
import { recordTarget } from "../lib/links";
import { useSession } from "./SessionProvider";

const Home = lazy(() => import("../features/home/Home"));
const Connect = lazy(() => import("../features/connect/Connect"));
const ComingSoon = lazy(() => import("../features/coming-soon/ComingSoon"));
const Compatibility = lazy(() => import("../features/compatibility/Compatibility"));

export function DesktopNotice() {
  return <p className="desktop-notice">E-BRAIN is designed for desktop. Phones and tablets are not supported.</p>;
}

export default function Shell({ me }: { me: Schema<"Me"> }) {
  const { check, signOut } = useSession();
  const location = useLocation();
  const [confirm, setConfirm] = useState(false);
  const target = location.pathname === "/" ? recordTarget(location.pathname, location.search) : undefined;
  return <div className="application">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <aside className="sidebar">
      <Link className="brand" to="/">◈ E-BRAIN</Link>
      <nav aria-label="Main navigation">
        <NavLink to="/" end><House size={18} aria-hidden="true" /> Home</NavLink>
        <NavLink to="/mesh"><Box size={18} aria-hidden="true" /> Mesh</NavLink>
        <details open={location.pathname.startsWith("/activity")}>
          <summary><ListTree size={18} aria-hidden="true" /> Activity</summary>
          <div className="subnav">
            <NavLink to="/activity/sessions">Sources</NavLink>
            <NavLink to="/activity/conflicts">Conflicts</NavLink>
            <NavLink to="/activity/history">History</NavLink>
          </div>
        </details>
        <NavLink to="/connect"><Plug size={18} aria-hidden="true" /> Connect</NavLink>
      </nav>
      <footer>
        <NavLink to="/coming-soon">Coming soon</NavLink>
        <NavLink to="/compatibility">Compatibility</NavLink>
        <details className="account">
          <summary>Account</summary>
          <p>Signed in as {me.github_login}</p>
          <button onClick={() => void check()}>Check session again</button>
          <button onClick={() => void signOut(false)}>Sign out</button>
          <button onClick={() => setConfirm(true)}>Sign out everywhere</button>
        </details>
      </footer>
    </aside>
    <main className="page" id="main-content" tabIndex={-1}>
      <Suspense fallback={<RequestPending label="Loading page" />}>
        <Routes>
          <Route index element={target ? <Navigate replace to={`/records/${target.kind}/${target.id}`} /> : <Home me={me} />} />
          <Route path="sign-in" element={<Navigate replace to="/" />} />
          <Route path="connect" element={<Connect />} />
          <Route path="coming-soon" element={<ComingSoon />} />
          <Route path="compatibility" element={<Compatibility />} />
          <Route path="*" element={<><h1>Page not found</h1><p><Link to="/">Return home</Link></p></>} />
        </Routes>
      </Suspense>
    </main>
    {confirm && <Modal title="Sign out everywhere?" onClose={() => setConfirm(false)}>
      <p>This signs out every browser <strong>and every connected agent</strong>.</p>
      <div className="actions">
        <button autoFocus onClick={() => setConfirm(false)}>Cancel</button>
        <button className="primary" onClick={() => { setConfirm(false); void signOut(true); }}>Sign out everywhere</button>
      </div>
    </Modal>}
  </div>;
}
