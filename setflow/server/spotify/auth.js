const TOKEN_URL = "https://accounts.spotify.com/api/token";

let cached = { token: null, expiresAt: 0 };
let inflight = null;

async function fetchToken() {
  const { SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET } = process.env;
  if (!SPOTIFY_CLIENT_ID || !SPOTIFY_CLIENT_SECRET) {
    throw new Error("Missing SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET");
  }

  const basic = Buffer.from(`${SPOTIFY_CLIENT_ID}:${SPOTIFY_CLIENT_SECRET}`).toString("base64");
  const res = await fetch(TOKEN_URL, {
    method: "POST",
    headers: {
      Authorization: `Basic ${basic}`,
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: "grant_type=client_credentials",
  });

  if (!res.ok) {
    throw new Error(`Spotify auth failed: ${res.status}`);
  }
  const data = await res.json();
  // refresh 60s early to avoid edge expiry
  cached = {
    token: data.access_token,
    expiresAt: Date.now() + (data.expires_in - 60) * 1000,
  };
  return cached.token;
}

export async function getAccessToken({ force = false } = {}) {
  if (!force && cached.token && Date.now() < cached.expiresAt) {
    return cached.token;
  }
  if (inflight) return inflight;
  inflight = fetchToken().finally(() => {
    inflight = null;
  });
  return inflight;
}

// Helper: call Spotify with auto-retry on 401 (token rotation).
export async function spotifyFetch(url, init = {}, { retry = true } = {}) {
  const token = await getAccessToken();
  const res = await fetch(url, {
    ...init,
    headers: {
      ...(init.headers || {}),
      Authorization: `Bearer ${token}`,
    },
  });
  if (res.status === 401 && retry) {
    await getAccessToken({ force: true });
    return spotifyFetch(url, init, { retry: false });
  }
  return res;
}
