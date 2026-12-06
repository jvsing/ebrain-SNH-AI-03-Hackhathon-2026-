import { Pause, Play } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import GraphArt from "./GraphArt";

function autoplayAllowed() {
  const connection = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection;
  return !window.matchMedia("(prefers-reduced-motion: reduce)").matches && !connection?.saveData;
}

export default function SignInMedia({ video, poster }: { video?: string; poster?: string }) {
  return <div className="signin-media">
    <GraphArt />
    {video && <Video key={video} source={video} poster={poster} />}
  </div>;
}

function Video({ source, poster }: { source: string; poster?: string }) {
  const media = useRef<HTMLVideoElement>(null);
  const deadline = useRef<number | undefined>(undefined);
  const canPlay = useRef(false);
  const attemptedAutoplay = useRef(false);
  const [failed, setFailed] = useState(false);
  const [ready, setReady] = useState(false);
  const [playing, setPlaying] = useState(false);

  useEffect(() => () => window.clearTimeout(deadline.current), []);
  if (failed) return null;

  function fail() {
    window.clearTimeout(deadline.current);
    setFailed(true);
  }

  function waitForMedia() {
    if (canPlay.current || deadline.current !== undefined) return;
    deadline.current = window.setTimeout(fail, 8000);
  }

  function play() {
    void media.current?.play().catch(() => setPlaying(false));
  }

  return <>
    {poster && <img className="signin-poster" src={poster} alt="" />}
    <video ref={media} className={ready ? "media-ready" : undefined} muted loop playsInline preload="metadata"
      poster={poster} aria-hidden="true" tabIndex={-1}
      onError={fail} onLoadStart={waitForMedia} onStalled={waitForMedia}
      onCanPlay={() => {
        window.clearTimeout(deadline.current);
        canPlay.current = true;
        setReady(true);
        if (!attemptedAutoplay.current) {
          attemptedAutoplay.current = true;
          if (autoplayAllowed()) play();
        }
      }}
      onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)}>
      <source src={source} type="video/mp4" onError={fail} />
    </video>
    <button type="button" className="signin-media-control" aria-pressed={playing}
      onClick={() => { if (playing) media.current?.pause(); else { attemptedAutoplay.current = true; play(); } }}>
      {playing ? <Pause size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
      {playing ? "Pause video" : "Play video"}
    </button>
  </>;
}
