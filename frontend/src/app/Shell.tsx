import { lazy, Suspense, useEffect, useState } from "react";
import { Link, Navigate, NavLink, Route, Routes, useLocation, useNavigate } from "react-router";
import { Box, House, ListTree, Plug, Upload } from "lucide-react";
import { ForgetResult } from "../components/ForgetDialog";
import Logo from "../components/Logo";
import Modal from "../components/Modal";
import { RequestPending } from "../components/RequestState";
import type { Schema } from "../lib/api/types";
import { AddContext, type Prefill } from "../lib/add-context";
import { useFeatures } from "../features/import/use-imports";
import { recordTarget } from "../lib/links";
import { currentTheme, setTheme } from "../lib/theme";
import { useSession } from "./SessionProvider";

const Home = lazy(() => import("../features/home/Home"));
const Import = lazy(() => import("../features/import/Import"));
const Connect = lazy(() => import("../features/connect/Connect"));
const ComingSoon = lazy(() => import("../features/coming-soon/ComingSoon"));
const Compatibility = lazy(() => import("../features/compatibility/Compatibility"));
const Sources = lazy(() => import("../features/activity/Sources"));
const Conflicts = lazy(() => import("../features/activity/Conflicts"));
const History = lazy(() => import("../features/activity/History"));
const Records = lazy(() => import("../features/records/Records"));
const AddMemory = lazy(() => import("../features/add/AddMemory"));
const MeshPage = lazy(() => import("../features/mesh/MeshPage"));

export function DesktopNotice() {
  return <p className="desktop-notice">E-BRAIN is designed for desktop. Phones and tablets are not supported.</p>;
}

function NotFound() {
  return <><h1>Page not found</h1><p><Link to="/">Return home</Link></p></>;
}

export default function Shell({ me }: { me: Schema<"Me"> }) {
  const { check, signOut, csrfRejected, dismissCsrf } = useSession();
  const location = useLocation();
  const features = useFeatures();
  const importing = features.data?.features?.import === true;
  const navigate = useNavigate();
  const [confirm, setConfirm] = useState(false);
  const [theme, updateTheme] = useState(currentTheme);
  const [prefill, setPrefill] = useState<Prefill>();
  useEffect(() => {
    if (location.pathname !== "/add") setPrefill(undefined);
  }, [location.pathname]);
  const target = location.pathname === "/" ? recordTarget(location.pathname, location.search) : undefined;
  return <div className="application">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <aside className="sidebar">
      <Link className="brand" to="/"><Logo /></Link>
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
        {importing && <NavLink to="/import"><Upload size={18} aria-hidden="true" /> Import</NavLink>}
      </nav>
      <footer>
        <NavLink to="/coming-soon">Coming soon</NavLink>
        <NavLink to="/compatibility">Compatibility</NavLink>
        <details className="account">
          <summary>Account</summary>
          <p>Signed in as {me.github_login}</p>
          <fieldset className="theme-picker">
            <legend>Theme</legend>
            <div className="theme-options">
              {(["light", "dark"] as const).map((option) => <button key={option} type="button"
                aria-pressed={option === theme}
                onClick={() => { setTheme(option); updateTheme(option); }}>
                {option === "light" ? "Light" : "Dark"}
              </button>)}
            </div>
          </fieldset>
          <button onClick={() => void check()}>Check session again</button>
          <button onClick={() => void signOut(false)}>Sign out</button>
          <button onClick={() => setConfirm(true)}>Sign out everywhere</button>
        </details>
      </footer>
    </aside>
    <main className="page" id="main-content" tabIndex={-1}>
      <ForgetResult />
      {csrfRejected && <div className="notice notice-error" role="alert">
        <p>The request could not be confirmed. E-BRAIN checked your session again and did not repeat the request.</p>
        <button onClick={dismissCsrf}>Dismiss</button>
      </div>}
      <AddContext.Provider value={{ prefill, openAdd: (value) => { setPrefill(value); void navigate("/add"); } }}>
        <Suspense fallback={<RequestPending label="Loading page" />}>
          <Routes>
            <Route index element={target ? <Navigate replace to={`/records/${target.kind}/${target.id}`} /> : <Home me={me} />} />
            <Route path="sign-in" element={<Navigate replace to="/" />} />
            <Route path="connect" element={<Connect />} />
            <Route path="import" element={features.isSuccess && !importing ? <NotFound /> : <Import />} />
            <Route path="mesh" element={<MeshPage />} />
            <Route path="activity/sessions/:id?" element={<Sources />} />
            <Route path="activity/conflicts/:kind?" element={<Conflicts />} />
            <Route path="activity/history" element={<History />} />
            <Route path="records" element={<Records />} />
            <Route path="records/:kind/:id" element={<Records />} />
            <Route path="add" element={<AddMemory />} />
            <Route path="coming-soon" element={<ComingSoon />} />
            <Route path="compatibility" element={<Compatibility />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </AddContext.Provider>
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
