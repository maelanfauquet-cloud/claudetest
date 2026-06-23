import "dotenv/config";
import express from "express";
import cors from "cors";

import searchRouter from "./routes/search.js";
import audioFeaturesRouter from "./routes/audioFeatures.js";
import recommendationsRouter from "./routes/recommendations.js";

const app = express();
const PORT = process.env.PORT || 3001;

app.use(cors());
app.use(express.json({ limit: "256kb" }));

app.get("/api/health", (_req, res) => res.json({ ok: true }));
app.use("/api/search", searchRouter);
app.use("/api/audio-features", audioFeaturesRouter);
app.use("/api/recommendations", recommendationsRouter);

app.use((err, _req, res, _next) => {
  res.status(500).json({ error: "internal_error", message: err.message });
});

app.listen(PORT, () => {
  // eslint-disable-next-line no-console
  console.log(`Setflow server listening on :${PORT}`);
});
