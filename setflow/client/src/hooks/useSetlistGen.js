import { useCallback, useState } from "react";
import { fetchAudioFeatures, fetchRecommendations } from "../utils/spotifyClient.js";
import { buildSetlist, targetsFromSeeds } from "../utils/energyCurve.js";

const TIMEOUT_MS = 8000;

function withTimeout(promise, ms) {
  return new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error("timeout")), ms);
    promise.then(
      (v) => {
        clearTimeout(t);
        resolve(v);
      },
      (e) => {
        clearTimeout(t);
        reject(e);
      }
    );
  });
}

export function useSetlistGen() {
  const [state, setState] = useState({
    loading: false,
    error: null,
    setlist: null,
    seeds: [],
  });

  const generate = useCallback(async (rawSeeds) => {
    if (!rawSeeds.length) return;
    setState((s) => ({ ...s, loading: true, error: null }));

    try {
      // 1. Hydrate seed audio features.
      const seedIds = rawSeeds.map((s) => s.id);
      const { audio_features } = await withTimeout(fetchAudioFeatures(seedIds), TIMEOUT_MS);
      const byId = new Map((audio_features || []).filter(Boolean).map((f) => [f.id, f]));
      const seeds = rawSeeds.map((s) => ({ ...s, features: byId.get(s.id) || null }));

      // 2. Derive target features from seeds for recommendations bias.
      const targets = targetsFromSeeds(seeds);

      // 3. Ask Spotify for ~20 candidate tracks.
      let { tracks: candidates } = await withTimeout(
        fetchRecommendations({
          seed_tracks: seedIds.slice(0, 5),
          ...targets,
          min_energy: targets.target_energy != null
            ? Math.max(0, targets.target_energy - 0.3)
            : undefined,
          max_energy: targets.target_energy != null
            ? Math.min(1, targets.target_energy + 0.3)
            : undefined,
          limit: 20,
        }),
        TIMEOUT_MS
      );

      // 4. If too few results, widen and retry once.
      if (candidates.length < 8) {
        const widened = await fetchRecommendations({
          seed_tracks: seedIds.slice(0, 5),
          ...targets,
          limit: 30,
        });
        candidates = widened.tracks || candidates;
      }

      // 5. Order them into a coherent energy curve.
      const setlist = buildSetlist({
        seeds,
        candidates,
        minLen: 8,
        maxLen: 12,
      });

      setState({ loading: false, error: null, setlist, seeds });
    } catch (err) {
      setState((s) => ({ ...s, loading: false, error: err }));
    }
  }, []);

  const reset = useCallback(() => {
    setState({ loading: false, error: null, setlist: null, seeds: [] });
  }, []);

  return { ...state, generate, reset };
}
