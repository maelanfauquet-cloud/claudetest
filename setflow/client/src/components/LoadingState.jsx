export default function LoadingState() {
  return (
    <div className="space-y-6" aria-busy="true" aria-live="polite">
      <div className="card p-6 space-y-4">
        <div className="skeleton h-4 w-24" />
        <div className="skeleton h-8 w-72 max-w-full" />
        <div className="skeleton h-3 w-96 max-w-full" />
      </div>
      <div className="card p-6">
        <div className="skeleton h-64 w-full" />
      </div>
      <ul className="space-y-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <li key={i} className="card p-4 flex items-center gap-4">
            <div className="skeleton h-12 w-12" />
            <div className="flex-1 space-y-2">
              <div className="skeleton h-4 w-1/2" />
              <div className="skeleton h-3 w-1/3" />
            </div>
            <div className="skeleton h-6 w-16 hidden sm:block" />
          </li>
        ))}
      </ul>
    </div>
  );
}
