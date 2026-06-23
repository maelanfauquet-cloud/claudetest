# Setflow

DJ setlist generator that turns 1–4 seed tracks into a coherent 8–12 track journey, with a real energy curve, smooth BPM transitions, and Camelot-wheel harmonic awareness.

Built with React + Vite + Tailwind on the front, a thin Express proxy on the back, and the Spotify Web API for everything music.

## How it works

1. Pick up to 4 seed tracks via Spotify autocomplete.
2. Setflow pulls their audio features (energy, tempo, key, valence…) and asks Spotify for 20 sonically similar candidates.
3. A greedy algorithm orders the tracks against a target energy curve (Opening → Build → Peak → Journey → Descent → Close) while minimising BPM jumps and respecting Camelot compatibility.
4. The result is rendered as an animated energy chart plus a tracklist with per-transition warnings.

## Quick start

```bash
# 1. Get Spotify credentials at https://developer.spotify.com/dashboard
#    (create an app, grab the Client ID and Client Secret).

# 2. Configure env
cp .env.example .env
# edit .env: paste SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET

# 3. Install & run
npm install
npm run dev
```

The frontend runs on http://localhost:5173 and proxies `/api/*` to the Express server on http://localhost:3001.

## Environment variables

| Variable | Where | Description |
|---|---|---|
| `SPOTIFY_CLIENT_ID` | server | Spotify app Client ID |
| `SPOTIFY_CLIENT_SECRET` | server | Spotify app Client Secret — never sent to the browser |
| `PORT` | server | Server port (default 3001) |
| `VITE_API_URL` | client | Base URL for the API (defaults to relative `/api` via the dev proxy) |

## Project layout

```
setflow/
├── client/                React + Vite + Tailwind
│   └── src/
│       ├── components/    SeedInput, SetlistCard, EnergyChart, VibeHeader, PhaseTag, LoadingState
│       ├── hooks/         useSpotifySearch, useSetlistGen
│       └── utils/         camelot.js, energyCurve.js, spotifyClient.js
└── server/                Express proxy hiding the Spotify client_secret
    ├── routes/            search, audio-features, recommendations
    └── spotify/           Client Credentials token cache + auto-refresh on 401
```

## Deployment

- **Frontend** → Vercel. Set `VITE_API_URL` to your server URL.
- **Backend** → Railway or Render. Set `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` as secrets.

The backend exposes:

- `GET  /api/search?q=...&limit=6`
- `POST /api/audio-features` `{ ids: [...] }`
- `POST /api/recommendations` `{ seed_tracks, target_energy, target_tempo, ... }`
- `GET  /api/health`

## Algorithm notes

The energy curve is defined as a 7-anchor piecewise linear function (see `client/src/utils/energyCurve.js`). For a setlist of N tracks the algorithm:

1. Samples N target energy values along the curve.
2. For each slot, picks the unused track minimising a weighted score:
   - distance to the target energy (primary),
   - BPM delta vs the previous track (≤4 BPM preferred),
   - Camelot incompatibility penalty,
   - same-artist-twice penalty.
3. Annotates each transition with `bpm_warning` / `harmony_warning` flags so the UI can flag rough joins without blocking the result.

Camelot conversion lives in `client/src/utils/camelot.js`. Two tracks are considered compatible when their Camelot codes match exactly, share a number (±1), share a number with opposite ring (A/B), or sit at +7 on the same ring (energy boost).

## Security

- The Spotify Client Secret never leaves the server.
- The server uses the Client Credentials Flow and caches the token in memory with auto-refresh on 401.
- No user data is logged.

## Roadmap

- Energy-profile presets (sunset / club peak / afterhour)
- Set history in `localStorage`
- Optional OAuth user flow to push generated sets back to Spotify as a playlist
