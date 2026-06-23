function vibeLabel({ avgEnergy, avgValence, avgTempo }) {
  const energyWord =
    avgEnergy > 0.8 ? "Peak"
    : avgEnergy > 0.6 ? "Driving"
    : avgEnergy > 0.4 ? "Melodic"
    : "Deep";

  const moodWord =
    avgValence > 0.6 ? "Euphoric"
    : avgValence > 0.4 ? "Warm"
    : avgValence > 0.25 ? "Moody"
    : "Hypnotic";

  const tempoWord =
    avgTempo > 132 ? "Drive"
    : avgTempo > 122 ? "Journey"
    : avgTempo > 110 ? "Groove"
    : "Slow Burn";

  return `${moodWord} ${energyWord} ${tempoWord}`;
}

function describe({ avgEnergy, avgTempo, length }) {
  const minutes = Math.round(length * 4.5);
  const dyn =
    avgEnergy > 0.75 ? "ride a sustained peak with controlled releases"
    : avgEnergy > 0.55 ? "build steadily into a confident peak before easing out"
    : "lean into texture and atmosphere, letting tension grow slowly";
  return `${length} tracks · ~${minutes} min · ${Math.round(avgTempo)} BPM avg. The set will ${dyn}.`;
}

export default function VibeHeader({ tracks }) {
  if (!tracks?.length) return null;
  const avg = (k) => tracks.reduce((s, t) => s + (t[k] ?? 0), 0) / tracks.length;
  const avgEnergy = avg("energy");
  const avgValence = avg("valence");
  const avgTempo = avg("tempo");

  const label = vibeLabel({ avgEnergy, avgValence, avgTempo });
  const blurb = describe({ avgEnergy, avgTempo, length: tracks.length });

  return (
    <header className="animate-fade-up">
      <p className="font-mono text-xs uppercase tracking-[0.2em] text-text-muted">
        Your set
      </p>
      <h2 className="font-display text-3xl sm:text-4xl mt-2 bg-gradient-to-r from-accent-light to-accent bg-clip-text text-transparent">
        {label}
      </h2>
      <p className="mt-2 text-sm text-text-muted max-w-xl">{blurb}</p>
    </header>
  );
}
