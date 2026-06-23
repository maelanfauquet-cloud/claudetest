const STYLES = {
  Opening: "bg-phase-open/15 text-phase-open border-phase-open/30",
  Build: "bg-phase-build/15 text-phase-build border-phase-build/30",
  Peak: "bg-phase-peak/15 text-phase-peak border-phase-peak/40",
  Journey: "bg-phase-build/15 text-phase-build border-phase-build/30",
  Descent: "bg-phase-open/15 text-phase-open border-phase-open/30",
  Close: "bg-text-muted/10 text-text-muted border-border",
};

export default function PhaseTag({ phase }) {
  const cls = STYLES[phase] || STYLES.Close;
  return (
    <span
      className={`chip border font-display uppercase tracking-wider text-[10px] ${cls}`}
    >
      {phase}
    </span>
  );
}
