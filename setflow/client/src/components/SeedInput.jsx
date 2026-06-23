import { useEffect, useRef, useState } from "react";
import { useSpotifySearch } from "../hooks/useSpotifySearch.js";

const MAX_SEEDS = 4;

export default function SeedInput({ seeds, onAdd, onRemove }) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const { results, loading, error } = useSpotifySearch(query);
  const wrapRef = useRef(null);

  useEffect(() => {
    function handler(e) {
      if (!wrapRef.current?.contains(e.target)) setOpen(false);
    }
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  const disabled = seeds.length >= MAX_SEEDS;

  return (
    <div className="space-y-4" ref={wrapRef}>
      <div className="relative">
        <label className="sr-only" htmlFor="seed-search">
          Search a track
        </label>
        <input
          id="seed-search"
          type="text"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          placeholder={
            disabled
              ? "Maximum 4 seeds reached"
              : "Search a track you love…"
          }
          disabled={disabled}
          aria-label="Search a track on Spotify"
          aria-autocomplete="list"
          className="w-full rounded-input bg-bg-card border border-border
                     px-4 py-3 text-text-primary placeholder:text-text-muted
                     focus:outline-none focus:border-accent/60 transition
                     disabled:opacity-50 disabled:cursor-not-allowed"
        />

        {open && query.trim() && (
          <div
            role="listbox"
            className="absolute z-20 left-0 right-0 mt-2 card overflow-hidden shadow-2xl"
          >
            {loading && (
              <div className="px-4 py-3 text-sm text-text-muted">Searching…</div>
            )}
            {error && (
              <div className="px-4 py-3 text-sm text-accent">
                {error.status === 429
                  ? "Spotify rate limit — wait a few seconds"
                  : "Search failed"}
              </div>
            )}
            {!loading && !error && results.length === 0 && (
              <div className="px-4 py-3 text-sm text-text-muted">No matches</div>
            )}
            {results.map((r) => {
              const already = seeds.some((s) => s.id === r.id);
              return (
                <button
                  key={r.id}
                  type="button"
                  role="option"
                  aria-selected={already}
                  disabled={already || disabled}
                  onClick={() => {
                    onAdd(r);
                    setQuery("");
                    setOpen(false);
                  }}
                  className="w-full flex items-center gap-3 px-3 py-2 text-left
                             hover:bg-bg-hover transition disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  {r.cover_url ? (
                    <img
                      src={r.cover_url}
                      alt=""
                      width={36}
                      height={36}
                      className="rounded-md"
                    />
                  ) : (
                    <div className="w-9 h-9 bg-bg-hover rounded-md" />
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm text-text-primary">{r.title}</div>
                    <div className="truncate text-xs text-text-muted">{r.artist}</div>
                  </div>
                  {already && (
                    <span className="text-xs text-text-muted">added</span>
                  )}
                </button>
              );
            })}
          </div>
        )}
      </div>

      <div className="flex flex-wrap gap-2 min-h-[2.5rem]">
        {seeds.length === 0 && (
          <p className="text-sm text-text-muted">
            Add 1 to 4 tracks. Setflow builds the rest of the journey around them.
          </p>
        )}
        {seeds.map((s) => (
          <div
            key={s.id}
            className="chip bg-bg-card border border-border text-text-primary"
          >
            {s.cover_url && (
              <img src={s.cover_url} alt="" width={20} height={20} className="rounded-sm" />
            )}
            <span className="max-w-[14ch] truncate">{s.title}</span>
            <span className="text-text-muted max-w-[12ch] truncate">— {s.artist}</span>
            <button
              type="button"
              aria-label={`Remove ${s.title}`}
              onClick={() => onRemove(s.id)}
              className="ml-1 text-text-muted hover:text-accent transition"
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
