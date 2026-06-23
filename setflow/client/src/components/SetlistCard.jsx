import PhaseTag from "./PhaseTag.jsx";

function EnergyBar({ value }) {
  const pct = Math.round((value ?? 0) * 100);
  return (
    <div className="w-full h-1 bg-bg-hover rounded-full overflow-hidden" aria-hidden>
      <div
        className="h-full bg-gradient-to-r from-phase-open via-accent to-accent-light"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

export default function SetlistCard({ track, onRemove, index }) {
  const { transition } = track;

  return (
    <li
      className="card p-4 flex items-center gap-4 animate-fade-up"
      style={{ animationDelay: `${index * 60}ms` }}
    >
      <div className="font-mono text-text-muted w-7 text-right text-sm">
        {String(track.position).padStart(2, "0")}
      </div>

      {track.cover_url ? (
        <img
          src={track.cover_url}
          alt=""
          width={48}
          height={48}
          className="rounded-md flex-shrink-0"
        />
      ) : (
        <div className="w-12 h-12 bg-bg-hover rounded-md flex-shrink-0" />
      )}

      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2 flex-wrap">
          <PhaseTag phase={track.phase} />
          {track.is_seed && (
            <span className="chip border border-accent/40 text-accent bg-accent/10 font-mono text-[10px] uppercase tracking-wider">
              Seed
            </span>
          )}
          {transition?.bpm_warning && (
            <span
              className="chip bg-accent/15 text-accent border border-accent/30 font-mono text-[10px]"
              title={`BPM jump of ${transition.bpm_delta.toFixed(0)}`}
            >
              Δ BPM
            </span>
          )}
          {transition?.harmony_warning && (
            <span
              className="chip bg-phase-build/15 text-phase-build border border-phase-build/30 font-mono text-[10px]"
              title="Harmonic mismatch with previous track"
            >
              Off-key
            </span>
          )}
        </div>
        <div className="mt-1 truncate font-medium text-text-primary">{track.title}</div>
        <div className="truncate text-sm text-text-muted">{track.artist}</div>
        <div className="mt-2">
          <EnergyBar value={track.energy} />
        </div>
      </div>

      <div className="hidden sm:flex flex-col items-end gap-1 font-mono text-xs text-text-muted">
        <span className="text-text-primary">{Math.round(track.tempo)} BPM</span>
        {track.camelot && <span>{track.camelot}</span>}
        <span>E {Math.round((track.energy ?? 0) * 100)}</span>
      </div>

      <div className="flex flex-col gap-2 items-end">
        {track.external_url && (
          <a
            href={track.external_url}
            target="_blank"
            rel="noreferrer"
            className="text-xs text-text-muted hover:text-accent transition"
            aria-label={`Open ${track.title} on Spotify`}
          >
            Spotify ↗
          </a>
        )}
        {onRemove && !track.is_seed && (
          <button
            type="button"
            onClick={() => onRemove(track.id)}
            className="text-xs text-text-muted hover:text-accent transition"
            aria-label={`Remove ${track.title}`}
          >
            Remove
          </button>
        )}
      </div>
    </li>
  );
}
