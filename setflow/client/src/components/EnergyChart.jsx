import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

function CustomTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const t = payload[0].payload;
  return (
    <div className="card px-3 py-2 shadow-2xl text-xs">
      <div className="font-display text-text-primary text-sm">{t.title}</div>
      <div className="text-text-muted">{t.artist}</div>
      <div className="mt-1 flex gap-3 font-mono text-text-muted">
        <span>{Math.round(t.tempo)} BPM</span>
        {t.camelot && <span>{t.camelot}</span>}
        <span>E {(t.energy * 100).toFixed(0)}%</span>
      </div>
    </div>
  );
}

export default function EnergyChart({ tracks }) {
  const data = tracks.map((t, i) => ({
    pos: i + 1,
    energy: Number(t.energy?.toFixed?.(3) ?? t.energy ?? 0),
    title: t.title,
    artist: t.artist,
    tempo: t.tempo,
    camelot: t.camelot,
  }));

  return (
    <div className="w-full h-64 sm:h-72 animate-fade-up">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 12, right: 12, left: -8, bottom: 0 }}>
          <defs>
            <linearGradient id="energyFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#FF6B35" stopOpacity={0.55} />
              <stop offset="100%" stopColor="#FF6B35" stopOpacity={0.02} />
            </linearGradient>
            <linearGradient id="energyStroke" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#6B8ED7" />
              <stop offset="50%" stopColor="#FF6B35" />
              <stop offset="100%" stopColor="#FFB347" />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#1E1E30" vertical={false} />
          <XAxis
            dataKey="pos"
            stroke="#8B8FA8"
            tick={{ fill: "#8B8FA8", fontSize: 12, fontFamily: "JetBrains Mono" }}
            tickLine={false}
            axisLine={{ stroke: "#1E1E30" }}
          />
          <YAxis
            domain={[0, 1]}
            stroke="#8B8FA8"
            tick={{ fill: "#8B8FA8", fontSize: 12, fontFamily: "JetBrains Mono" }}
            tickFormatter={(v) => `${Math.round(v * 100)}`}
            tickLine={false}
            axisLine={{ stroke: "#1E1E30" }}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ stroke: "#FF6B35", strokeOpacity: 0.3 }} />
          <Area
            type="monotone"
            dataKey="energy"
            stroke="url(#energyStroke)"
            strokeWidth={2.5}
            fill="url(#energyFill)"
            isAnimationActive
            animationDuration={1200}
            animationEasing="ease-out"
            dot={{ r: 3, stroke: "#FF6B35", strokeWidth: 1.5, fill: "#09090F" }}
            activeDot={{ r: 5, stroke: "#FFB347", fill: "#FF6B35" }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
