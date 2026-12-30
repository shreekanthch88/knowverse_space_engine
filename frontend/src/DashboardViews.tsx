import React, { useState } from "react";
import {
  api,
  BlenderStatus,
  FFmpegStatus,
  HealthResponse,
  HostResources,
  OutputMode,
  ProjectResponse,
  ProjectStatus,
  ProjectSummary,
  RenderJob,
  RenderProfile,
  SubjectFamily,
  TemplateConfigResult,
  TemplateManifest,
  TemplateSummary,
} from "./api/client";

interface SharedCtx {
  notify: (kind: "ok" | "error" | "warn", message: string) => void;
  refreshProjects: () => Promise<void>;
  activeProject: ProjectResponse | null;
  selectProject: (projectId: string) => Promise<void>;
  clearActiveProject: () => void;
}

export const DashboardOverview: React.FC<{
  health: HealthResponse | null;
  blender: BlenderStatus | null;
  ffmpeg: FFmpegStatus | null;
  resources: HostResources | null;
  projects: ProjectSummary[];
  jobs: RenderJob[];
  onNavigate: (tab: string) => void;
}> = ({ health, blender, ffmpeg, resources, projects, jobs, onNavigate }) => {
  const activeJobs = jobs.filter((j) => j.status === "queued" || j.status === "running").length;
  const failedJobs = jobs.filter((j) => j.status === "failed").length;

  return (
    <div className="grid" style={{ gap: 18 }}>
      <div className="grid grid-4">
        <div className="card">
          <div className="muted">Projects</div>
          <div className="stat-value">{projects.length}</div>
          <div className="muted">Versioned JSON storage</div>
        </div>
        <div className="card">
          <div className="muted">Render Queue</div>
          <div className="stat-value">{jobs.length}</div>
          <div className="muted">{activeJobs} active • {failedJobs} failed</div>
        </div>
        <div className="card">
          <div className="muted">Host RAM</div>
          <div className="stat-value">{resources?.total_ram_gb ?? "—"} GB</div>
          <div className="muted">
            {resources?.available_ram_gb ?? "—"} GB free ({resources?.ram_used_percent ?? "—"}% used)
          </div>
        </div>
        <div className="card">
          <div className="muted">Free Disk (D:)</div>
          <div className="stat-value">{resources?.disk_free_gb ?? "—"} GB</div>
          <div className="muted">{resources?.cpu_logical_cores ?? "—"} logical CPU cores</div>
        </div>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <h3>Toolchain Status (Live Probes)</h3>
          <table>
            <tbody>
              <tr>
                <td>Backend API</td>
                <td><span className={`pill ${health?.status === "ok" ? "ok" : "err"}`}>{health?.status === "ok" ? `ONLINE v${health.version}` : "OFFLINE"}</span></td>
              </tr>
              <tr>
                <td>Blender 3D Engine</td>
                <td><span className={`pill ${blender?.available ? "ok" : "warn"}`}>{blender?.available ? blender.version ?? "AVAILABLE" : "NOT INSTALLED (PENDING)"}</span></td>
              </tr>
              <tr>
                <td>FFmpeg / FFprobe</td>
                <td><span className={`pill ${ffmpeg?.ffmpeg_available ? "ok" : "warn"}`}>{ffmpeg?.ffmpeg_available ? "AVAILABLE" : "NOT INSTALLED (PENDING)"}</span></td>
              </tr>
              <tr>
                <td>SVG Motion Graphics</td>
                <td><span className="pill ok">OPERATIONAL (STDLIB)</span></td>
              </tr>
              <tr>
                <td>Quality Control Engine</td>
                <td><span className="pill ok">OPERATIONAL (STDLIB)</span></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3>Hardware Suitability Advisories</h3>
          {resources ? (
            Object.entries(resources.profile_suitability).map(([prof, info]) => (
              <div key={prof} style={{ marginBottom: 10 }}>
                <span className={`pill ${info.recommended_locally ? "ok" : "warn"}`}>
                  {prof.toUpperCase()}: {info.recommended_locally ? "LOCAL OK" : "LIMITED"}
                </span>
                {info.warnings.map((w, i) => (
                  <div key={i} className="muted" style={{ marginTop: 4 }}>{w}</div>
                ))}
              </div>
            ))
          ) : (
            <div className="muted">Connect backend to read host hardware metrics.</div>
          )}
          <div className="btn-row">
            <button className="btn" onClick={() => onNavigate("projects")}>Manage Projects</button>
            <button className="btn secondary" onClick={() => onNavigate("templates")}>Configure Template</button>
            <button className="btn secondary" onClick={() => onNavigate("motion")}>Preview SVG</button>
          </div>
        </div>
      </div>
    </div>
  );
};

export const ProjectsView: React.FC<{
  projects: ProjectSummary[];
  ctx: SharedCtx;
}> = ({ projects, ctx }) => {
  const [projectId, setProjectId] = useState("black-hole-poc");
  const [name, setName] = useState("Black Hole Scientific Explainer");
  const [subjectFamily, setSubjectFamily] = useState<SubjectFamily>("astronomy");
  const [topic, setTopic] = useState("Black Holes");
  const [outputMode, setOutputMode] = useState<OutputMode>("cinematic_educational_video");
  const [renderProfile, setRenderProfile] = useState<RenderProfile>("preview");

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await api.createProject({
        project_id: projectId.trim(),
        name: name.trim(),
        subject_family: subjectFamily,
        topic: topic.trim(),
        output_mode: outputMode,
        render_profile: renderProfile,
        resolution: { width: 1080, height: 1920, fps: 30 },
      });
      await ctx.refreshProjects();
      await ctx.selectProject(created.project.project_id);
      ctx.notify("ok", `Created project '${created.project.project_id}'.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const handleDuplicate = async (src: ProjectSummary) => {
    try {
      const full = await api.getProject(src.project_id);
      const copyId = `${src.project_id}-copy-${Date.now().toString().slice(-4)}`;
      await api.createProject({
        project_id: copyId,
        name: `${full.project.name} (Copy)`,
        description: full.project.description,
        output_mode: full.project.output_mode,
        subject_family: full.project.subject_family,
        topic: full.project.topic,
        render_profile: full.project.render_profile,
        resolution: full.project.resolution,
        scenes: full.project.scenes,
        assets: full.project.assets,
        scientific_disclosure: full.project.scientific_disclosure,
        tags: full.project.tags,
      });
      await ctx.refreshProjects();
      await ctx.selectProject(copyId);
      ctx.notify("ok", `Duplicated '${src.project_id}' -> '${copyId}'.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const handleStatusChange = async (pid: string, status: ProjectStatus) => {
    try {
      await api.updateProject(pid, { status, change_note: `Status set to ${status}` });
      await ctx.refreshProjects();
      if (ctx.activeProject?.project.project_id === pid) await ctx.selectProject(pid);
      ctx.notify("ok", `Updated '${pid}' status to '${status}'.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const handleDelete = async (pid: string) => {
    try {
      await api.deleteProject(pid);
      await ctx.refreshProjects();
      if (ctx.activeProject?.project.project_id === pid) {
        ctx.clearActiveProject();
      }
      ctx.notify("ok", `Deleted project '${pid}'.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  return (
    <div className="grid" style={{ gap: 16 }}>
      <form className="card" onSubmit={handleCreate}>
        <h3>Create New Project</h3>
        <div className="form-grid">
          <label className="field">Project ID<input value={projectId} onChange={(e) => setProjectId(e.target.value)} required /></label>
          <label className="field">Name<input value={name} onChange={(e) => setName(e.target.value)} required /></label>
          <label className="field">Subject Family
            <select value={subjectFamily} onChange={(e) => setSubjectFamily(e.target.value as SubjectFamily)}>
              {["astronomy", "physics", "biology", "chemistry", "earth_science", "technology"].map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </label>
          <label className="field">Topic<input value={topic} onChange={(e) => setTopic(e.target.value)} required /></label>
          <label className="field">Output Mode
            <select value={outputMode} onChange={(e) => setOutputMode(e.target.value as OutputMode)}>
              <option value="scientific_animation">scientific_animation</option>
              <option value="cinematic_educational_video">cinematic_educational_video</option>
            </select>
          </label>
          <label className="field">Render Profile
            <select value={renderProfile} onChange={(e) => setRenderProfile(e.target.value as RenderProfile)}>
              <option value="preview">preview</option>
              <option value="standard">standard</option>
              <option value="high_quality">high_quality</option>
            </select>
          </label>
        </div>
        <div className="btn-row"><button type="submit" className="btn">Create Project</button></div>
      </form>

      <div className="card">
        <h3>Project Library ({projects.length})</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>ID / Name</th><th>Subject</th><th>Mode</th><th>Scenes</th><th>Rev</th><th>Status</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {projects.length === 0 ? (
                <tr><td colSpan={7} className="muted">No projects yet. Create one above.</td></tr>
              ) : (
                projects.map((p) => (
                  <tr key={p.project_id}>
                    <td>
                      <strong>{p.name}</strong>
                      <div className="muted">{p.project_id}</div>
                    </td>
                    <td>{p.subject_family} / {p.topic}</td>
                    <td>{p.output_mode}</td>
                    <td>{p.scene_count} ({p.total_duration_seconds}s)</td>
                    <td>v{p.revision}</td>
                    <td>
                      <select value={p.status} onChange={(e) => handleStatusChange(p.project_id, e.target.value as ProjectStatus)}>
                        {["draft", "ready", "rendering", "completed", "failed", "archived"].map((st) => (
                          <option key={st} value={st}>{st}</option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <div className="btn-row" style={{ marginTop: 0 }}>
                        <button className="btn secondary" onClick={() => ctx.selectProject(p.project_id)}>Open</button>
                        <button className="btn secondary" onClick={() => handleDuplicate(p)}>Duplicate</button>
                        <button className="btn danger" onClick={() => handleDelete(p.project_id)}>Delete</button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export const ScriptScenesView: React.FC<{ ctx: SharedCtx }> = ({ ctx }) => {
  const [sceneId, setSceneId] = useState("scene-01");
  const [title, setTitle] = useState("Accretion Disk Reveal");
  const [duration, setDuration] = useState(8);
  const [narration, setNarration] = useState("Matter spirals inward forming a glowing accretion disk around the central shadow.");
  const [templateId, setTemplateId] = useState("astronomy/black_hole_basic");
  const project = ctx.activeProject?.project;

  if (!project) {
    return <div className="card muted">Select or create a project in <strong>Projects</strong> first.</div>;
  }

  const ordered = [...project.scenes].sort((a, b) => a.order - b.order);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.addScene(project.project_id, {
        scene_id: sceneId.trim(),
        title: title.trim(),
        duration_seconds: Number(duration),
        template_id: templateId.trim() || null,
        narration_text: narration.trim() || null,
        recompute_timeline: true,
      });
      await ctx.selectProject(project.project_id);
      await ctx.refreshProjects();
      setSceneId(`scene-0${ordered.length + 2}`);
      ctx.notify("ok", `Added scene '${sceneId}'.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const moveScene = async (index: number, delta: number) => {
    const next = [...ordered];
    const target = index + delta;
    if (target < 0 || target >= next.length) return;
    [next[index], next[target]] = [next[target], next[index]];
    try {
      await api.reorderScenes(project.project_id, next.map((s) => s.scene_id));
      await ctx.selectProject(project.project_id);
      ctx.notify("ok", "Scenes reordered and timeline reflowed.");
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const removeScene = async (sid: string) => {
    try {
      await api.deleteScene(project.project_id, sid);
      await ctx.selectProject(project.project_id);
      await ctx.refreshProjects();
      ctx.notify("ok", `Removed scene '${sid}'.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  return (
    <div className="grid" style={{ gap: 16 }}>
      <form className="card" onSubmit={handleAdd}>
        <h3>Add Scene to "{project.name}"</h3>
        <div className="form-grid">
          <label className="field">Scene ID<input value={sceneId} onChange={(e) => setSceneId(e.target.value)} required /></label>
          <label className="field">Title<input value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
          <label className="field">Duration (s)<input type="number" step="0.5" min="0.5" value={duration} onChange={(e) => setDuration(Number(e.target.value))} required /></label>
          <label className="field">Template ID<input value={templateId} onChange={(e) => setTemplateId(e.target.value)} /></label>
        </div>
        <label className="field" style={{ marginTop: 10 }}>
          Approved Narration / Script
          <textarea value={narration} onChange={(e) => setNarration(e.target.value)} />
        </label>
        <div className="btn-row"><button type="submit" className="btn">Add Scene</button></div>
      </form>

      <div className="card">
        <h3>Ordered Scene Timeline ({ordered.length} scenes • {ctx.activeProject?.total_duration_seconds}s)</h3>
        <div className="table-wrap">
          <table>
            <thead><tr><th>#</th><th>Scene</th><th>Timing</th><th>Template</th><th>Script</th><th>Order</th></tr></thead>
            <tbody>
              {ordered.length === 0 ? (
                <tr><td colSpan={6} className="muted">No scenes yet.</td></tr>
              ) : (
                ordered.map((s, idx) => (
                  <tr key={s.scene_id}>
                    <td>{s.order}</td>
                    <td><strong>{s.title}</strong><div className="muted">{s.scene_id}</div></td>
                    <td>{s.timing.start_seconds}s → {(s.timing.start_seconds + s.timing.duration_seconds).toFixed(1)}s ({s.timing.duration_seconds}s)</td>
                    <td>{s.template_id ?? "—"}</td>
                    <td style={{ maxWidth: 260 }}>{s.narration_text ?? "—"}</td>
                    <td>
                      <div className="btn-row" style={{ marginTop: 0 }}>
                        <button className="btn secondary" disabled={idx === 0} onClick={() => moveScene(idx, -1)}>↑</button>
                        <button className="btn secondary" disabled={idx === ordered.length - 1} onClick={() => moveScene(idx, 1)}>↓</button>
                        <button className="btn danger" onClick={() => removeScene(s.scene_id)}>×</button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export const TemplatesView: React.FC<{
  templates: TemplateSummary[];
  ctx: SharedCtx;
}> = ({ templates, ctx }) => {
  const [manifest, setManifest] = useState<TemplateManifest | null>(null);
  const [params, setParams] = useState<Record<string, unknown>>({});
  const [profile, setProfile] = useState<RenderProfile>("preview");
  const [configResult, setConfigResult] = useState<TemplateConfigResult | null>(null);

  const loadManifest = async (tid: string) => {
    try {
      const m = await api.getTemplateManifest(tid);
      setManifest(m);
      const defaults: Record<string, unknown> = {};
      m.parameters.forEach((p) => { defaults[p.name] = p.default; });
      setParams(defaults);
      setConfigResult(null);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const runConfigure = async () => {
    if (!manifest) return;
    try {
      const res = await api.configureTemplate(manifest.template_id, {
        render_profile: profile,
        parameters: params,
      });
      setConfigResult(res);
      ctx.notify("ok", `Configured '${manifest.template_id}' v${res.version}.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="card">
        <h3>Discovered Scientific Templates ({templates.length})</h3>
        <div className="grid grid-2">
          {templates.map((t) => (
            <div key={t.template_id} className="card" style={{ background: "var(--surface-2)" }}>
              <span className="pill info">{t.subject_family}</span>{" "}
              <span className="pill warn">{t.representation_level}</span>
              <h3 style={{ marginTop: 10 }}>{t.name}</h3>
              <p className="muted">{t.description}</p>
              <div className="muted">ID: {t.template_id} • v{t.version} • {t.parameter_count} params</div>
              <div className="btn-row">
                <button className="btn" onClick={() => loadManifest(t.template_id)}>Inspect & Configure</button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {manifest && (
        <div className="card">
          <h3>Configure: {manifest.name} (v{manifest.version})</h3>
          <div className="form-grid">
            <label className="field">Render Profile
              <select value={profile} onChange={(e) => setProfile(e.target.value as RenderProfile)}>
                <option value="preview">preview</option>
                <option value="standard">standard</option>
                <option value="high_quality">high_quality</option>
              </select>
            </label>
            {manifest.parameters.map((p) => (
              <label key={p.name} className="field">
                {p.label} {p.unit ? `(${p.unit})` : ""}
                {p.param_type === "boolean" ? (
                  <select
                    value={String(params[p.name])}
                    onChange={(e) => setParams({ ...params, [p.name]: e.target.value === "true" })}
                  >
                    <option value="true">true</option>
                    <option value="false">false</option>
                  </select>
                ) : p.param_type === "enum" ? (
                  <select
                    value={String(params[p.name])}
                    onChange={(e) => setParams({ ...params, [p.name]: e.target.value })}
                  >
                    {p.choices.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                ) : p.param_type === "color_hex" ? (
                  <input
                    type="color"
                    value={String(params[p.name] ?? "#FF9A3C")}
                    onChange={(e) => setParams({ ...params, [p.name]: e.target.value })}
                  />
                ) : (
                  <input
                    type={p.param_type === "string" ? "text" : "number"}
                    step={p.param_type === "float" ? "0.1" : "1"}
                    value={String(params[p.name] ?? "")}
                    onChange={(e) =>
                      setParams({
                        ...params,
                        [p.name]:
                          p.param_type === "string" ? e.target.value : Number(e.target.value),
                      })
                    }
                  />
                )}
              </label>
            ))}
          </div>
          <div className="btn-row">
            <button className="btn" onClick={runConfigure}>Validate & Generate Declarative Scene Config</button>
          </div>
          {configResult && (
            <pre className="code">{JSON.stringify(configResult.scene_config, null, 2)}</pre>
          )}
        </div>
      )}
    </div>
  );
};
