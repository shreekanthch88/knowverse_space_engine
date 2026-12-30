import { useCallback, useEffect, useState } from "react";
import {
  AdapterStatus,
  api,
  BlenderStatus,
  ExportSettings,
  FFmpegStatus,
  HealthResponse,
  HostResources,
  ProjectResponse,
  ProjectSummary,
  RenderJob,
  RenderProfileConfig,
  TemplateSummary,
} from "./api/client";
import {
  DashboardOverview,
  ProjectsView,
  ScriptScenesView,
  TemplatesView,
} from "./DashboardViews";
import {
  ExportCentreView,
  HistoryDiagnosticsView,
  MotionGraphicsView,
  QualityControlView,
  RenderingView,
  SceneConfigView,
} from "./ProductionViews";

const TABS = [
  { id: "dashboard", label: "Dashboard" },
  { id: "projects", label: "Projects" },
  { id: "scripts", label: "Script & Scenes" },
  { id: "templates", label: "Scientific Templates" },
  { id: "scene", label: "Scene Config" },
  { id: "motion", label: "Motion Graphics" },
  { id: "rendering", label: "Rendering" },
  { id: "qc", label: "Quality Control" },
  { id: "export", label: "Export Centre" },
  { id: "history", label: "History & Diagnostics" },
] as const;

export default function App() {
  const [tab, setTab] = useState<string>("dashboard");
  const [notice, setNotice] = useState<{ kind: "ok" | "error" | "warn"; text: string } | null>(null);

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [blender, setBlender] = useState<BlenderStatus | null>(null);
  const [ffmpeg, setFFmpeg] = useState<FFmpegStatus | null>(null);
  const [resources, setResources] = useState<HostResources | null>(null);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [activeProject, setActiveProject] = useState<ProjectResponse | null>(null);
  const [templates, setTemplates] = useState<TemplateSummary[]>([]);
  const [profiles, setProfiles] = useState<RenderProfileConfig[]>([]);
  const [adapters, setAdapters] = useState<AdapterStatus[]>([]);
  const [jobs, setJobs] = useState<RenderJob[]>([]);
  const [presets, setPresets] = useState<ExportSettings[]>([]);

  const notify = useCallback((kind: "ok" | "error" | "warn", text: string) => {
    setNotice({ kind, text });
  }, []);

  const refreshProjects = useCallback(async () => {
    try {
      setProjects(await api.listProjects());
    } catch {
      // handled by initial offline banner
    }
  }, []);

  const refreshJobs = useCallback(async () => {
    try {
      setJobs(await api.listJobs());
    } catch {
      // ignore when backend offline
    }
  }, []);

  const selectProject = useCallback(
    async (projectId: string) => {
      try {
        setActiveProject(await api.getProject(projectId));
      } catch (err) {
        notify("error", String(err));
      }
    },
    [notify],
  );

  useEffect(() => {
    const loadAll = async () => {
      try {
        const [h, b, f, r, p, t, prof, adap, jb, exp] = await Promise.all([
          api.getHealth(),
          api.getBlenderStatus(),
          api.getFFmpegStatus(),
          api.getResources(),
          api.listProjects(),
          api.listTemplates(),
          api.getRenderProfiles(),
          api.getRenderAdapters(),
          api.listJobs(),
          api.getExportPresets(),
        ]);
        setHealth(h);
        setBlender(b);
        setFFmpeg(f);
        setResources(r);
        setProjects(p);
        setTemplates(t);
        setProfiles(prof);
        setAdapters(adap);
        setJobs(jb);
        setPresets(exp);
        if (p.length > 0) {
          setActiveProject(await api.getProject(p[0].project_id));
        }
      } catch (err) {
        notify("warn", `Backend not reachable yet: ${String(err)}`);
      }
    };
    void loadAll();
  }, [notify]);

  const clearActiveProject = useCallback(() => {
    setActiveProject(null);
  }, []);

  const ctx = { notify, refreshProjects, activeProject, selectProject, clearActiveProject };
  const currentTabLabel = TABS.find((t) => t.id === tab)?.label ?? "Dashboard";

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand-box">
          <h1>KNOWVERSE</h1>
          <p>EXPLORE BEYOND THE KNOWN.</p>
        </div>
        <nav className="nav">
          {TABS.map((item) => (
            <button
              key={item.id}
              className={tab === item.id ? "active" : ""}
              onClick={() => setTab(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>
        {activeProject && (
          <div className="card" style={{ padding: 12, marginTop: "auto", background: "var(--surface-2)" }}>
            <div className="muted">Active Project</div>
            <div style={{ fontSize: 13, fontWeight: 700, marginTop: 2 }}>{activeProject.project.name}</div>
            <div className="muted">v{activeProject.revision} • {activeProject.project.scenes.length} scenes</div>
          </div>
        )}
      </aside>

      <main className="main">
        <header className="topbar">
          <h2>{currentTabLabel}</h2>
          <div className="status-pills">
            <span className={`pill ${health?.status === "ok" ? "ok" : "err"}`}>
              API {health?.status === "ok" ? "OK" : "OFFLINE"}
            </span>
            <span className={`pill ${blender?.available ? "ok" : "warn"}`}>
              Blender {blender?.available ? "OK" : "PENDING"}
            </span>
            <span className={`pill ${ffmpeg?.ffmpeg_available ? "ok" : "warn"}`}>
              FFmpeg {ffmpeg?.ffmpeg_available ? "OK" : "PENDING"}
            </span>
          </div>
        </header>

        {notice && (
          <div className={`banner ${notice.kind}`} role="status">
            {notice.text}{" "}
            <button
              className="btn secondary"
              style={{ marginLeft: 10, padding: "2px 8px", fontSize: 11 }}
              onClick={() => setNotice(null)}
            >
              Dismiss
            </button>
          </div>
        )}

        {tab === "dashboard" && (
          <DashboardOverview
            health={health}
            blender={blender}
            ffmpeg={ffmpeg}
            resources={resources}
            projects={projects}
            jobs={jobs}
            onNavigate={setTab}
          />
        )}
        {tab === "projects" && <ProjectsView projects={projects} ctx={ctx} />}
        {tab === "scripts" && <ScriptScenesView ctx={ctx} />}
        {tab === "templates" && <TemplatesView templates={templates} ctx={ctx} />}
        {tab === "scene" && <SceneConfigView blender={blender} ctx={ctx} />}
        {tab === "motion" && <MotionGraphicsView ctx={ctx} />}
        {tab === "rendering" && (
          <RenderingView
            profiles={profiles}
            adapters={adapters}
            jobs={jobs}
            refreshJobs={refreshJobs}
            ctx={ctx}
          />
        )}
        {tab === "qc" && <QualityControlView ctx={ctx} />}
        {tab === "export" && <ExportCentreView ffmpeg={ffmpeg} presets={presets} ctx={ctx} />}
        {tab === "history" && <HistoryDiagnosticsView health={health} ctx={ctx} />}
      </main>
    </div>
  );
}
