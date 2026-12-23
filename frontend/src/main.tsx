import { Contrast } from "./inclusion";
import { useState } from "react";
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
import { Wizard, Bay, Investigate, Overview, Repair, Settings } from "./Lab";
import { Guard, Workflow, Integrations, Evidence } from "./Guard";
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
  const [, section, key] = path.split("/");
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
  const [open, toggle] = useState(false),
    path = location.pathname;
  if (path === "/") return <Guard citizen />;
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
          {nav.map(([url, label, Icon]) => (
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
          <small>CrashTest AI · v3</small>
        </header>
        <main id="content">
          <Route path={path} />
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
