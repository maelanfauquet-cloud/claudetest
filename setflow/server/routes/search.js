import { Router } from "express";
import { spotifyFetch } from "../spotify/auth.js";

const router = Router();

router.get("/", async (req, res) => {
  const q = (req.query.q || "").toString().trim();
  const limit = Math.min(Number(req.query.limit) || 6, 20);
  if (!q) return res.json([]);

  try {
    const url = `https://api.spotify.com/v1/search?type=track&limit=${limit}&q=${encodeURIComponent(q)}`;
    const r = await spotifyFetch(url);
    if (r.status === 429) {
      const retryAfter = Number(r.headers.get("retry-after")) || 5;
      return res.status(429).json({ error: "rate_limited", retry_after: retryAfter });
    }
    if (!r.ok) {
      return res.status(r.status).json({ error: "spotify_search_failed" });
    }
    const data = await r.json();
    const items = (data.tracks?.items || []).map((t) => ({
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
    res.json(items);
  } catch (err) {
    res.status(500).json({ error: "internal_error", message: err.message });
  }
});

export default router;
