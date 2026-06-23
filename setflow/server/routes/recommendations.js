import { Router } from "express";
import { spotifyFetch } from "../spotify/auth.js";

const router = Router();

function buildQuery(params) {
  const usp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v === undefined || v === null || v === "") continue;
    usp.set(k, String(v));
  }
  return usp.toString();
}

router.post("/", async (req, res) => {
  const {
    seed_tracks = [],
    seed_artists = [],
    seed_genres = [],
    target_energy,
    target_tempo,
    target_valence,
    target_danceability,
    min_energy,
    max_energy,
    limit = 20,
  } = req.body || {};

  if (!seed_tracks.length && !seed_artists.length && !seed_genres.length) {
    return res.status(400).json({ error: "missing_seeds" });
  }

  try {
    const query = buildQuery({
      seed_tracks: seed_tracks.slice(0, 5).join(","),
      seed_artists: seed_artists.slice(0, 5).join(","),
      seed_genres: seed_genres.slice(0, 5).join(","),
      target_energy,
      target_tempo,
      target_valence,
      target_danceability,
      min_energy,
      max_energy,
      limit: Math.min(Number(limit) || 20, 50),
    });

    const r = await spotifyFetch(`https://api.spotify.com/v1/recommendations?${query}`);
    if (r.status === 429) {
      const retryAfter = Number(r.headers.get("retry-after")) || 5;
      return res.status(429).json({ error: "rate_limited", retry_after: retryAfter });
    }
    if (!r.ok) {
      return res.status(r.status).json({ error: "spotify_recommendations_failed" });
    }
    const data = await r.json();

    const tracks = (data.tracks || []).map((t) => ({
      id: t.id,
      title: t.name,
      artist: t.artists.map((a) => a.name).join(", "),
      artist_ids: t.artists.map((a) => a.id),
      album: t.album?.name,
      cover_url: t.album?.images?.[2]?.url || t.album?.images?.[0]?.url || null,
      duration_ms: t.duration_ms,
      preview_url: t.preview_url,
      external_url: t.external_urls?.spotify || null,
    }));

    // Hydrate with audio features in one extra call
    const ids = tracks.map((t) => t.id);
    let features = [];
    if (ids.length) {
      const af = await spotifyFetch(
        `https://api.spotify.com/v1/audio-features?ids=${ids.join(",")}`
      );
      if (af.ok) {
        const afData = await af.json();
        features = afData.audio_features || [];
      }
    }
    const byId = new Map(features.filter(Boolean).map((f) => [f.id, f]));
    const enriched = tracks.map((t) => ({ ...t, features: byId.get(t.id) || null }));

    res.json({ tracks: enriched });
  } catch (err) {
    res.status(500).json({ error: "internal_error", message: err.message });
  }
});

export default router;
