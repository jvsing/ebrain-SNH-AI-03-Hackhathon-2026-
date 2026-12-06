import { useSession } from "./SessionProvider";
import Shell, { DesktopNotice } from "./Shell";
import { RequestError, RequestPending } from "../components/RequestState";
import Logo from "../components/Logo";
import SignIn from "../features/auth/SignIn";
import PilotNotice from "../features/notice/PilotNotice";

export default function App() {
  return <><DesktopNotice /><Gates /></>;
}

function Gates() {
  const { view, check, signOut, privateVersion } = useSession();

  if (view.kind === "loading") return <main className="signin signin-gate" aria-label="E-BRAIN">
    <Logo /><div className="gate"><RequestPending label="Checking session" /></div>
  </main>;
  if (view.kind === "unconfirmed") return (
    <main className="signin signin-gate" aria-label="E-BRAIN">
      <Logo /><div className="gate">
        <RequestError error={view.error} retry={() => void check()}
          message="Your session could not be confirmed. Nothing is shown until it can be." />
      </div>
    </main>
  );
  if (view.kind === "signed-out") return <SignIn reason={view.reason} message={view.message} />;
  if (!view.session.me.notice_acknowledged) return <PilotNotice onAcknowledged={check} onSignOut={() => signOut(false)} />;
  return <Shell key={`${view.session.me.user_id}-${privateVersion}`} me={view.session.me} />;
}
