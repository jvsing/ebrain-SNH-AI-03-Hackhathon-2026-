import { useSession } from "./SessionProvider";
import Shell, { DesktopNotice } from "./Shell";
import { RequestError, RequestPending } from "../components/RequestState";
import SignIn from "../features/auth/SignIn";
import PilotNotice from "../features/notice/PilotNotice";

export default function App() {
  return <><DesktopNotice /><Gates /></>;
}

function Gates() {
  const { view, check, signOut, privateVersion } = useSession();

  if (view.kind === "loading") return <main className="gate"><h1>E-BRAIN</h1><RequestPending label="Checking session" /></main>;
  if (view.kind === "unconfirmed") return (
    <main className="gate">
      <h1>E-BRAIN</h1>
      <RequestError error={view.error} retry={() => void check()}
        message="Your session could not be confirmed. Nothing is shown until it can be." />
    </main>
  );
  if (view.kind === "signed-out") return <SignIn reason={view.reason} message={view.message} />;
  if (!view.session.me.notice_acknowledged) return <PilotNotice onAcknowledged={check} onSignOut={() => signOut(false)} />;
  return <Shell key={`${view.session.me.user_id}-${privateVersion}`} me={view.session.me} />;
}
