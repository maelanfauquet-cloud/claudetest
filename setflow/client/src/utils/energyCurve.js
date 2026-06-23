import { isCompatible, toCamelot } from "./camelot.js";

// Target energy per position for a set of N tracks (N between 8 and 12).
// Shape: gentle opening → build → peak → respite → descent → close.
export function targetCurve(n) {
  const anchors = [
    { p: 0.0, e: 0.4 }, // opening
    { p: 0.2, e: 0.65 }, // build
    { p: 0.4, e: 0.9 }, // peak
    { p: 0.55, e: 0.95 }, // sustained peak
    { p: 0.7, e: 0.7 }, // respite
    { p: 0.85, e: 0.55 }, // descent
    { p: 1.0, e: 0.35 }, // close
  ];
  const out = [];
  for (let i = 0; i < n; i++) {
    const t = n === 1 ? 0 : i / (n - 1);
    let lo = anchors[0];
    let hi = anchors[anchors.length - 1];
    for (let k = 0; k < anchors.length - 1; k++) {
      if (t >= anchors[k].p && t <= anchors[k + 1].p) {
        lo = anchors[k];
        hi = anchors[k + 1];
        break;
      }
    }
    const span = hi.p - lo.p || 1;
    const frac = (t - lo.p) / span;
    out.push(lo.e + (hi.e - lo.e) * frac);
  }
  return out;
}

export function phaseForPosition(i, n) {
  const t = n === 1 ? 0 : i / (n - 1);
  if (t < 0.15) return "Opening";
  if (t < 0.35) return "Build";
  if (t < 0.6) return "Peak";
  if (t < 0.78) return "Journey";
  if (t < 0.92) return "Descent";
  return "Close";
}

function normaliseTrack(t) {
  const f = t.features || {};
  return {
    ...t,
    energy: typeof f.energy === "number" ? f.energy : 0.5,
    tempo: typeof f.tempo === "number" ? f.tempo : 120,
    valence: typeof f.valence === "number" ? f.valence : 0.5,
    danceability: typeof f.danceability === "number" ? f.danceability : 0.5,
    camelot: toCamelot(f.key, f.mode),
  };
}

// Greedy assignment: for each target energy slot, take the closest unused track,
// breaking ties by BPM smoothness and Camelot compatibility with the previous slot.
function greedyOrder(tracks, targets) {
  const pool = tracks.map(normaliseTrack);
  const ordered = [];
  let prev = null;

  for (let i = 0; i < targets.length && pool.length; i++) {
    const targetE = targets[i];

    let bestIdx = 0;
    let bestScore = Infinity;
    for (let j = 0; j < pool.length; j++) {
      const t = pool[j];
      let score = Math.abs(t.energy - targetE) * 2;
      if (prev) {
        const bpmDelta = Math.abs(t.tempo - prev.tempo);
        score += bpmDelta > 4 ? (bpmDelta - 4) * 0.05 : 0;
        if (prev.camelot && t.camelot && !isCompatible(prev.camelot, t.camelot)) {
          score += 0.15;
        }
        if (prev.artist_ids && t.artist_ids?.some((a) => prev.artist_ids.includes(a))) {
          score += 0.25;
        }
      }
      if (score < bestScore) {
        bestScore = score;
        bestIdx = j;
      }
    }
    const chosen = pool.splice(bestIdx, 1)[0];
    ordered.push(chosen);
    prev = chosen;
  }
  return ordered;
}

// Build the final setlist. Seeds are pinned into the pool (they cannot be dropped).
// Returns at most `maxLen` tracks ordered by the target energy curve.
export function buildSetlist({ seeds = [], candidates = [], minLen = 8, maxLen = 12 }) {
  const seedIds = new Set(seeds.map((s) => s.id));
  const uniqCandidates = candidates.filter((c) => !seedIds.has(c.id));

  const desired = Math.min(maxLen, Math.max(minLen, seeds.length + uniqCandidates.length));
  const targets = targetCurve(desired);

  const pool = [...seeds, ...uniqCandidates].slice(0, Math.max(desired, seeds.length));
  if (pool.length < seeds.length) return seeds.map(normaliseTrack);

  const ordered = greedyOrder(pool, targets);

  // annotate transitions for UI warnings
  return ordered.map((t, i) => {
    const prev = ordered[i - 1];
    let transition = null;
    if (prev) {
      const bpmDelta = Math.abs(t.tempo - prev.tempo);
      const harmonyOk = !prev.camelot || !t.camelot || isCompatible(prev.camelot, t.camelot);
      transition = {
        bpm_delta: bpmDelta,
        bpm_warning: bpmDelta > 4,
        harmony_warning: !harmonyOk,
      };
    }
    return {
      ...t,
      position: i + 1,
      is_seed: seedIds.has(t.id),
      phase: phaseForPosition(i, ordered.length),
      transition,
    };
  });
}

// Quick target features derived from seeds, used to bias /recommendations.
export function targetsFromSeeds(seeds) {
  if (!seeds.length) return {};
  const avg = (k) =>
    seeds.reduce((s, t) => s + (t.features?.[k] ?? 0), 0) / seeds.length;
  return {
    target_energy: clamp01(avg("energy")),
    target_tempo: Math.round(avg("tempo")) || undefined,
    target_valence: clamp01(avg("valence")),
    target_danceability: clamp01(avg("danceability")),
  };
}

function clamp01(n) {
  if (!Number.isFinite(n)) return undefined;
  return Math.max(0, Math.min(1, n));
}
