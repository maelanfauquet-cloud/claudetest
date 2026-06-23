const API = import.meta.env.VITE_API_URL || "";

async function request(path, init = {}) {
  const res = await fetch(`${API}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init.headers || {}) },
  });
  if (!res.ok) {
    let body = null;
    try {
      body = await res.json();
    } catch {
      /* ignore */
    }
    const err = new Error(body?.error || `HTTP ${res.status}`);
    err.status = res.status;
    err.body = body;
    throw err;
  }
  return res.json();
}

export function searchTracks(q, { signal } = {}) {
  if (!q) return Promise.resolve([]);
  return request(`/api/search?q=${encodeURIComponent(q)}&limit=6`, { signal });
}

export function fetchAudioFeatures(ids) {
  return request(`/api/audio-features`, {
    method: "POST",
    body: JSON.stringify({ ids }),
  });
}

export function fetchRecommendations(body) {
  return request(`/api/recommendations`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}
