import { Router } from "express";
import { spotifyFetch } from "../spotify/auth.js";

const router = Router();

router.post("/", async (req, res) => {
  const ids = Array.isArray(req.body?.ids) ? req.body.ids.filter(Boolean) : [];
  if (!ids.length) return res.json({ audio_features: [] });

  try {
    // /audio-features accepts up to 100 ids per call
    const batches = [];
    for (let i = 0; i < ids.length; i += 100) batches.push(ids.slice(i, i + 100));

    const out = [];
    for (const batch of batches) {
      const url = `https://api.spotify.com/v1/audio-features?ids=${batch.join(",")}`;
      const r = await spotifyFetch(url);
      if (r.status === 429) {
        const retryAfter = Number(r.headers.get("retry-after")) || 5;
        return res.status(429).json({ error: "rate_limited", retry_after: retryAfter });
      }
      if (!r.ok) {
        return res.status(r.status).json({ error: "spotify_audio_features_failed" });
      }
      const data = await r.json();
      out.push(...(data.audio_features || []));
    }
    res.json({ audio_features: out });
  } catch (err) {
    res.status(500).json({ error: "internal_error", message: err.message });
  }
});

export default router;
