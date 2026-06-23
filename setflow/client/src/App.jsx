import { useState, useCallback } from "react";
import SeedInput from "./components/SeedInput.jsx";
import SetlistCard from "./components/SetlistCard.jsx";
import EnergyChart from "./components/EnergyChart.jsx";
import VibeHeader from "./components/VibeHeader.jsx";
import LoadingState from "./components/LoadingState.jsx";
import { useSetlistGen } from "./hooks/useSetlistGen.js";

const MAX_SEEDS = 4;

function ErrorPanel({ error, onRetry }) {
  const status = error?.status;
  const message =
    status === 429
      ? "Spotify rate limit reached. Wait a few seconds and try again."
      : status === 400
      ? "Spotify could not work with those seeds. Try different tracks."
      : error?.message === "timeout"
      ? "Generation took too long. Please retry."
      : "Something went wrong. Please retry.";
  return (
    <div className="card border-accent/30 bg-accent/5 p-5 flex items-center justify-between gap-4">
      <p className="text-sm text-text-primary">{message}</p>
      <button type="button" onClick={onRetry} className="btn-ghost">
        Retry
      </button>
    </div>
  );
}

function exportToPdf(setlist) {
  import("jspdf").then(({ jsPDF }) => {
    const doc = new jsPDF({ unit: "pt", format: "a4" });
    doc.setFont("helvetica", "bold");
    doc.setFontSize(20);
    doc.text("Setflow — Setlist", 48, 60);
    doc.setFontSize(10);
    doc.setFont("helvetica", "normal");
    doc.setTextColor(120);
    doc.text(new Date().toLocaleString(), 48, 78);

    let y = 110;
    setlist.forEach((t, i) => {
      if (y > 760) {
        doc.addPage();
        y = 60;
      }
      doc.setTextColor(30);
      doc.setFontSize(11);
      const pos = String(i + 1).padStart(2, "0");
      doc.text(`${pos}.  ${t.title}`, 48, y);
      doc.setTextColor(120);
      doc.setFontSize(9);
      doc.text(`${t.artist}`, 70, y + 14);
      doc.text(
        `${Math.round(t.tempo)} BPM   ${t.camelot ?? "—"}   E ${Math.round(
          (t.energy ?? 0) * 100
        )}   ${t.phase}${t.is_seed ? "   · seed" : ""}`,
        70,
        y + 28
      );
      y += 46;
    });

    doc.save("setflow-setlist.pdf");
  });
}

function copyText(setlist) {
  const lines = setlist.map(
    (t, i) =>
      `${String(i + 1).padStart(2, "0")}. ${t.title} — ${t.artist}  [${Math.round(
        t.tempo
      )} BPM · ${t.camelot ?? "—"}]`
  );
  navigator.clipboard?.writeText(lines.join("\n"));
}

export default function App() {
  const [seeds, setSeeds] = useState([]);
  const { loading, error, setlist, generate, reset } = useSetlistGen();

  const addSeed = useCallback(
    (track) => {
      setSeeds((prev) => {
        if (prev.some((s) => s.id === track.id) || prev.length >= MAX_SEEDS) return prev;
        return [...prev, track];
      });
    },
    []
  );
  const removeSeed = useCallback((id) => {
    setSeeds((prev) => prev.filter((s) => s.id !== id));
  }, []);

  const canGenerate = seeds.length >= 1 && !loading;

  const onGenerate = () => generate(seeds);
  const onShuffle = () => generate(seeds);

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-border-muted">
        <div className="max-w-5xl mx-auto px-5 py-5 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-gradient-to-br from-accent to-accent-light shadow-[0_0_18px_3px_rgba(255,107,53,0.45)]" />
            <span className="font-display font-bold text-lg tracking-tight">
              setflow
            </span>
          </div>
          <a
            href="https://developer.spotify.com/documentation/web-api"
            target="_blank"
            rel="noreferrer"
            className="text-xs text-text-muted hover:text-text-primary transition"
          >
            Powered by Spotify
          </a>
        </div>
      </header>

      <main className="flex-1 max-w-5xl w-full mx-auto px-5 py-10 space-y-10">
        <section className="space-y-4">
          <div>
            <h1 className="font-display text-4xl sm:text-5xl leading-tight tracking-tight">
              Build a set that <span className="text-accent">breathes</span>.
            </h1>
            <p className="mt-3 text-text-muted max-w-xl">
              Drop in 1–4 tracks you love. Setflow assembles a coherent 8–12 track
              journey around them — energy curve, BPM transitions, harmonic flow.
            </p>
          </div>

          <div className="card p-5 sm:p-6 space-y-5">
            <SeedInput seeds={seeds} onAdd={addSeed} onRemove={removeSeed} />

            <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-border-muted">
              <button
                type="button"
                onClick={onGenerate}
                disabled={!canGenerate}
                className="btn-primary"
                aria-label="Generate setlist"
              >
                {loading ? "Generating…" : "Generate Set"}
              </button>
              {setlist && (
                <button type="button" onClick={onShuffle} className="btn-ghost">
                  Shuffle
                </button>
              )}
              {(seeds.length > 0 || setlist) && (
                <button
                  type="button"
                  onClick={() => {
                    setSeeds([]);
                    reset();
                  }}
                  className="text-sm text-text-muted hover:text-text-primary transition ml-auto"
                >
                  Clear all
                </button>
              )}
            </div>
          </div>
        </section>

        <section className="space-y-6">
          {loading && <LoadingState />}
          {!loading && error && <ErrorPanel error={error} onRetry={onGenerate} />}
          {!loading && !error && setlist && (
            <>
              <VibeHeader tracks={setlist} />

              <div className="card p-5 sm:p-6">
                <EnergyChart tracks={setlist} />
              </div>

              <div className="flex flex-wrap gap-3">
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => exportToPdf(setlist)}
                  aria-label="Export setlist as PDF"
                >
                  Export PDF
                </button>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => copyText(setlist)}
                  aria-label="Copy tracklist as text"
                >
                  Copy tracklist
                </button>
              </div>

              <ul className="space-y-3">
                {setlist.map((t, i) => (
                  <SetlistCard key={t.id} track={t} index={i} />
                ))}
              </ul>
            </>
          )}
          {!loading && !error && !setlist && seeds.length === 0 && <EmptyState />}
        </section>
      </main>

      <footer className="border-t border-border-muted">
        <div className="max-w-5xl mx-auto px-5 py-6 flex items-center justify-between text-xs text-text-muted">
          <span>Setflow · made for crate diggers</span>
          <span className="font-mono">v0.1</span>
        </div>
      </footer>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="card p-8 text-center space-y-3">
      <p className="font-display text-xl">Nothing playing yet.</p>
      <p className="text-text-muted max-w-md mx-auto text-sm">
        Search a track above to begin — try a peak-time anthem, a slow burner, or
        the closer you can never let go of.
      </p>
    </div>
  );
}
