// Camelot Wheel: minor keys are "A" ring, major keys are "B" ring.
// Spotify encodes key 0..11 (C=0) and mode (0=minor, 1=major).

const CAMELOT_MAP = {
  "0_1": "8B", "0_0": "5A",
  "1_1": "3B", "1_0": "12A",
  "2_1": "10B", "2_0": "7A",
  "3_1": "5B", "3_0": "2A",
  "4_1": "12B", "4_0": "9A",
  "5_1": "7B", "5_0": "4A",
  "6_1": "2B", "6_0": "11A",
  "7_1": "9B", "7_0": "6A",
  "8_1": "4B", "8_0": "1A",
  "9_1": "11B", "9_0": "8A",
  "10_1": "6B", "10_0": "3A",
  "11_1": "1B", "11_0": "10A",
};

export function toCamelot(key, mode) {
  if (key == null || mode == null || key < 0) return null;
  return CAMELOT_MAP[`${key}_${mode}`] ?? null;
}

function parseCamelot(code) {
  if (!code) return null;
  const m = /^(\d{1,2})([AB])$/.exec(code);
  if (!m) return null;
  return { num: Number(m[1]), letter: m[2] };
}

function wrap12(n) {
  return ((n - 1) % 12 + 12) % 12 + 1;
}

// Returns one of: "perfect" | "compatible" | "energy" | "incompatible"
export function camelotRelation(a, b) {
  const pa = parseCamelot(a);
  const pb = parseCamelot(b);
  if (!pa || !pb) return "unknown";
  if (pa.num === pb.num && pa.letter === pb.letter) return "perfect";
  if (pa.num === pb.num && pa.letter !== pb.letter) return "compatible"; // relative major/minor
  if (pa.letter === pb.letter) {
    if (wrap12(pa.num + 1) === pb.num || wrap12(pa.num - 1) === pb.num) return "compatible";
    if (wrap12(pa.num + 7) === pb.num) return "energy";
  }
  return "incompatible";
}

export function isCompatible(a, b) {
  const rel = camelotRelation(a, b);
  return rel === "perfect" || rel === "compatible" || rel === "energy";
}
