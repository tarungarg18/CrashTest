import { Contrast } from "./inclusion";
import { useState, useEffect, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  Menu,
  BookOpen,
  Plug,
  House,
  FileSearch,
  ChartColumn,
  FlaskConical,
  History,
  LayoutDashboard,
  Search,
  Settings2,
  Wrench,
} from "lucide-react";
import { Skeleton, ErrorBoundary, Toasts } from "./experience";
import { Guard } from "./Guard";
import { SessionControl, useDemo } from "./shared";
import { Recorded } from "./Recorded";
const Wizard = lazy(() => import("./Lab").then((m) => ({ default: m.Wizard })));
const Bay = lazy(() => import("./Lab").then((m) => ({ default: m.Bay })));
const Investigate = lazy(() =>
  import("./Lab").then((m) => ({ default: m.Investigate })),
);
const Overview = lazy(() =>
  import("./Lab").then((m) => ({ default: m.Overview })),
);
const Repair = lazy(() => import("./Lab").then((m) => ({ default: m.Repair })));
const Settings = lazy(() =>
  import("./Lab").then((m) => ({ default: m.Settings })),
);
const Workflow = lazy(() =>
  import("./GuardTools").then((m) => ({ default: m.Workflow })),
);
const Integrations = lazy(() =>
  import("./GuardTools").then((m) => ({ default: m.Integrations })),
);
const Evidence = lazy(() =>
  import("./GuardTools").then((m) => ({ default: m.Evidence })),
);
import { Logo } from "./shared";
import "./style.css";
const nav: [string, string, typeof Menu][] = [
  ["/overview", "Overview", LayoutDashboard],
  ["/live", "Live Guard", ShieldCheck],
  ["/", "Citizen app", House],
  ["/integrations", "Integrations", Plug],
  ["/workflows", "Workflows", BookOpen],
  ["/tests/new", "New crash test", FlaskConical],
  ["/runs", "Runs", History],
  ["/failures", "Failure explorer", Search],
  ["/repair", "Repair lab", Wrench],
  ["/benchmarks", "Benchmarks", ChartColumn],
  ["/evidence", "Evidence", FileSearch],
  ["/settings", "Settings", Settings2],
];
function Route({ path }: { path: string }) {
  useEffect(() => {
    document.title =
      path === "/" ? "Udyam Readiness | CrashTest AI" : "CrashTest AI";
  }, [path]);
  useEffect(() => {
    const heading = document.querySelector("h1");
    if (heading instanceof HTMLElement) {
      heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
    }
  }, [path]);
  const [, section, key] = path.split("/");
  if (path === "/demo") return <Recorded />;
  if (section === "runs" && key) return <Bay runId={key} />;
  if (section === "repair" && key) return <Repair caseId={key} />;
  if (section === "evidence" && key) return <Evidence caseId={key} />;
  if (["overview", "runs", "repair", "evidence"].includes(section))
    return <Overview section={section} />;
  return (
    (
      {
        "/live": <Guard />,
        "/integrations": <Integrations />,
        "/workflows": <Workflow />,
        "/tests/new": <Wizard />,
        "/failures": <Investigate />,
        "/benchmarks": <Investigate benchmark />,
        "/settings": <Settings />,
      } as Record<string, React.ReactNode>
    )[path] || <a href="/">Return to Udyam Readiness</a>
  );
}
function App() {
  const demo = useDemo();
  const [open, toggle] = useState(false);
  const [path, setPath] = useState(location.pathname);
  useEffect(() => {
    const changed = () => {
      setPath(location.pathname + location.search);
      toggle(false);
      window.scrollTo(0, 0);
    };
    const navigate = (event: MouseEvent) => {
      if (
        event.defaultPrevented ||
        event.button ||
        event.metaKey ||
        event.ctrlKey ||
        event.shiftKey ||
        event.altKey
      )
        return;
      const link = (event.target as Element).closest("a");
      if (!link || link.target || link.hasAttribute("download")) return;
      const url = new URL(link.href);
      if (
        url.origin !== location.origin ||
        url.hash ||
        /\.(json|csv|txt)$/.test(url.pathname) ||
        url.pathname.startsWith("/api/")
      )
        return;
      event.preventDefault();
      history.pushState(null, "", url);
      changed();
    };
    window.addEventListener("popstate", changed);
    document.addEventListener("click", navigate);
    return () => {
      window.removeEventListener("popstate", changed);
      document.removeEventListener("click", navigate);
    };
  }, []);
  const view = (children: React.ReactNode) => (
    <ErrorBoundary key={path}>
      <Suspense
        fallback={
          <Skeleton
            kind={
              path.includes("benchmark")
                ? "benchmarks"
                : path.includes("evidence")
                  ? "evidence"
                  : path.includes("run")
                    ? "investigation"
                    : path.includes("overview")
                      ? "overview"
                      : path.includes("integration")
                        ? "integration"
                        : path.includes("live")
                          ? "guard"
                          : "citizen"
            }
          />
        }
      >
        {children}
      </Suspense>
      <Toasts />
    </ErrorBoundary>
  );
  if (path === "/") return view(<Guard citizen />);
  let name =
    nav.find((n) => n[0] === path || path.startsWith(n[0] + "/"))?.[1] ||
    "Workspace";
  return (
    <div className="app">
      <a href="#content" className="skip">
        Skip to content
      </a>
      <aside className={open ? "open" : ""}>
        <Logo />
        <nav>
          {nav
            .filter(
              ([url]) =>
                !demo?.publicDemo ||
                !["/settings", "/integrations"].includes(String(url)),
            )
            .map(([url, label, Icon]) => (
              <a
                key={url}
                href={url}
                aria-current={path === url ? "page" : undefined}
              >
                <Icon />
                {label}
              </a>
            ))}
        </nav>
        <div className="railNote">
          <FileSearch /> Udyam readiness
          <br />
          Independent verification
        </div>
      </aside>
      {open && (
        <button
          className="shade"
          aria-label="Close menu"
          onClick={() => toggle(false)}
        />
      )}
      <div className="space">
        <header className="top">
          <button
            className="mobile"
            aria-expanded={open}
            aria-label="Menu"
            onClick={() => toggle(!open)}
          >
            <Menu />
          </button>{" "}
          Workspace <span>/</span> <strong>{name}</strong>
          <Contrast />
          <small>CrashTest AI</small>
          <SessionControl />
        </header>
        <main id="content">
          <p>
            <a href="/demo">
              Start here: a genuine recorded failure and its evidence
            </a>
          </p>
          {view(<Route path={path.split("?")[0]} />)}
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
