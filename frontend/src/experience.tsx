import { Component, type ReactNode, useEffect, useState } from "react";

export function notify(message: string, tone = "success") {
  window.dispatchEvent(
    new CustomEvent("crash-notice", { detail: { message, tone } }),
  );
}
export function Toasts() {
  const [notice, set] = useState<{ message: string; tone: string }>();
  useEffect(() => {
    const receive = (event: Event) => set((event as CustomEvent).detail);
    window.addEventListener("crash-notice", receive);
    return () => window.removeEventListener("crash-notice", receive);
  }, []);
  return notice ? (
    <div
      className={"toast " + notice.tone}
      role={notice.tone === "error" ? "alert" : "status"}
    >
      {notice.message}
      <button aria-label="Dismiss notification" onClick={() => set(undefined)}>
        ×
      </button>
    </div>
  ) : null;
}
export function Skeleton({ kind = "page" }: { kind?: string }) {
  const count =
    kind === "result"
      ? 3
      : ["table", "benchmarks", "evidence", "investigation"].includes(kind)
        ? 6
        : kind === "overview"
          ? 7
          : 4;
  return (
    <div
      className={"skeleton " + kind}
      role="status"
      aria-label={"Loading " + kind}
    >
      <span className="sr-only">Loading {kind}</span>
      {Array.from({ length: count }, (_, i) => (
        <div className="skeleton-line" key={i} />
      ))}
    </div>
  );
}
export class ErrorBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <section className="panel" role="alert">
        <h1>This view could not open</h1>
        <p>
          Reload the view to recover. Your saved decisions remain available.
        </p>
        <button onClick={() => location.reload()}>Reload view</button>
      </section>
    ) : (
      this.props.children
    );
  }
}
export function Tooltip({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  const [visible, set] = useState(false);
  return (
    <span className="tooltip-wrap">
      <button
        type="button"
        aria-label={label}
        onFocus={() => set(true)}
        onBlur={() => set(false)}
        onMouseEnter={() => set(true)}
        onMouseLeave={() => set(false)}
        onKeyDown={(e) => {
          if (e.key === "Escape") set(false);
        }}
      >
        {children}
      </button>
      {visible && (
        <span className="tooltip" role="tooltip">
          {label}
        </span>
      )}
    </span>
  );
}
