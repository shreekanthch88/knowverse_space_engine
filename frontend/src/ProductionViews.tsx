import React, { useState } from "react";
import {
  AdapterStatus,
  api,
  BlenderPlan,
  BlenderStatus,
  CompositionPlan,
  ExportSettings,
  FFmpegStatus,
  HealthResponse,
  ProjectResponse,
  ProjectRevisionInfo,
  ProjectSchema,
  QualityReport,
  RenderJob,
  RenderProfile,
  RenderProfileConfig,
  ValidationReport,
} from "./api/client";

interface SharedCtx {
  notify: (kind: "ok" | "error" | "warn", message: string) => void;
  activeProject: ProjectResponse | null;
}

export const SceneConfigView: React.FC<{ blender: BlenderStatus | null; ctx: SharedCtx }> = ({ blender, ctx }) => {
  const [mass, setMass] = useState(10);
  const [preset, setPreset] = useState("orbit_reveal");
  const [profile, setProfile] = useState<RenderProfile>("preview");
  const [frames, setFrames] = useState(1);
  const [plan, setPlan] = useState<BlenderPlan | null>(null);

  const buildPlan = async () => {
    try {
      const res = await api.planBlackHole({
        job_id: "bh-scene-plan-01",
        render_profile: profile,
        frame_end: frames,
        parameters: { mass_solar: Number(mass), camera_preset: preset },
      });
      setPlan(res);
      ctx.notify("ok", "Generated Blender SceneSpec & CLI preview (no render executed).");
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  return (
    <div className="grid" style={{ gap: 16 }}>
      {!blender?.available && (
        <div className="banner warn">
          Blender is <strong>not installed</strong> on this host. Scene planning works locally; live 3D rendering requires installing Blender first.
        </div>
      )}
      <div className="card">
        <h3>Black-Hole 3D SceneSpec Builder</h3>
        <div className="form-grid">
          <label className="field">Black Hole Mass (solar masses)
            <input type="number" min={3} max={1000} value={mass} onChange={(e) => setMass(Number(e.target.value))} />
          </label>
          <label className="field">Camera Preset
            <select value={preset} onChange={(e) => setPreset(e.target.value)}>
              <option value="orbit_reveal">orbit_reveal</option>
              <option value="equatorial_glide">equatorial_glide</option>
              <option value="polar_overview">polar_overview</option>
            </select>
          </label>
          <label className="field">Render Profile
            <select value={profile} onChange={(e) => setProfile(e.target.value as RenderProfile)}>
              <option value="preview">preview (540x960)</option>
              <option value="standard">standard (1080x1920)</option>
              <option value="high_quality">high_quality (Cycles)</option>
            </select>
          </label>
          <label className="field">Frames
            <input type="number" min={1} max={300} value={frames} onChange={(e) => setFrames(Number(e.target.value))} />
          </label>
        </div>
        <div className="btn-row"><button className="btn" onClick={buildPlan}>Generate SceneSpec & CLI Plan</button></div>
      </div>
      {plan && (
        <div className="card">
          <h3>Headless Command Preview</h3>
          <pre className="code">{plan.command_preview.join(" ")}</pre>
          <h3 style={{ marginTop: 14 }}>Generated SceneSpec JSON</h3>
          <pre className="code">{JSON.stringify(plan.scene_spec, null, 2)}</pre>
        </div>
      )}
    </div>
  );
};

export const MotionGraphicsView: React.FC<{ ctx: SharedCtx }> = ({ ctx }) => {
  const [title, setTitle] = useState("BLACK HOLE");
  const [subtitle, setSubtitle] = useState("Gravitational Lensing & Accretion Disk");
  const [labelText, setLabelText] = useState("Event Horizon");
  const [svgMarkup, setSvgMarkup] = useState<string>("");

  const loadBlackHolePreset = async () => {
    try {
      const svg = await api.getBlackHoleOverlaySvg(540, 960);
      setSvgMarkup(svg);
      ctx.notify("ok", "Loaded 540×960 black-hole scientific overlay SVG.");
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const renderCustom = async () => {
    try {
      const res = await api.renderOverlaySvg({
        overlay_id: "custom-preview",
        canvas: { width: 540, height: 960, background_color: null },
        titles: [
          {
            element_id: "t-main",
            eyebrow: "KNOWVERSE • EXPLORE BEYOND THE KNOWN.",
            title,
            subtitle,
            x: 270,
            y: 120,
            style: { font_size: 36, font_weight: "800", text_anchor: "middle" },
            animation: { effect: "slide_up", start_seconds: 0.1, duration_seconds: 0.8 },
          },
        ],
        arrows: [
          { element_id: "a1", x1: 180, y1: 420, x2: 265, y2: 500, color: "#38BDF8", stroke_width: 2.5 },
        ],
        labels: [
          {
            element_id: "l1",
            text: labelText,
            subtext: "Illustrative reference",
            x: 40,
            y: 375,
            style: { font_size: 16, font_weight: "600" },
          },
        ],
        footer_disclaimer: "ILLUSTRATIVE SCIENTIFIC VISUALISATION — NOT OBSERVATIONAL FOOTAGE",
      });
      setSvgMarkup(res.svg);
      ctx.notify("ok", `Rendered SVG with ${res.element_count} elements.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  return (
    <div className="grid grid-2">
      <div className="card">
        <h3>SVG Overlay Generator (540×960 Preview)</h3>
        <div className="grid" style={{ gap: 10 }}>
          <label className="field">Title<input value={title} onChange={(e) => setTitle(e.target.value)} /></label>
          <label className="field">Subtitle<input value={subtitle} onChange={(e) => setSubtitle(e.target.value)} /></label>
          <label className="field">Callout Label<input value={labelText} onChange={(e) => setLabelText(e.target.value)} /></label>
        </div>
        <div className="btn-row">
          <button className="btn" onClick={renderCustom}>Render Custom SVG</button>
          <button className="btn secondary" onClick={loadBlackHolePreset}>Load Black-Hole Overlay</button>
        </div>
        <p className="muted" style={{ marginTop: 12 }}>
          SVG XML is generated and escaped on the FastAPI backend. Visual inspection over a real Blender frame remains pending Blender installation.
        </p>
      </div>

      <div className="card">
        <h3>Live Overlay Preview</h3>
        {svgMarkup ? (
          <div className="svg-stage" dangerouslySetInnerHTML={{ __html: svgMarkup }} />
        ) : (
          <div className="muted">Click "Load Black-Hole Overlay" or "Render Custom SVG" to preview.</div>
        )}
      </div>
    </div>
  );
};

export const RenderingView: React.FC<{
  profiles: RenderProfileConfig[];
  adapters: AdapterStatus[];
  jobs: RenderJob[];
  refreshJobs: () => Promise<void>;
  ctx: SharedCtx;
}> = ({ profiles, adapters, jobs, refreshJobs, ctx }) => {
  const [jobId, setJobId] = useState(`render-${Date.now().toString().slice(-4)}`);
  const [adapterId, setAdapterId] = useState("local_blender");
  const [profile, setProfile] = useState<RenderProfile>("preview");

  const enqueue = async () => {
    try {
      await api.enqueueJob({
        job_id: jobId.trim(),
        project_id: ctx.activeProject?.project.project_id ?? null,
        adapter_id: adapterId,
        render_profile: profile,
      });
      await refreshJobs();
      setJobId(`render-${Math.floor(1000 + Math.random() * 9000)}`);
      ctx.notify("ok", `Enqueued job '${jobId}'.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const act = async (fn: () => Promise<RenderJob>, label: string) => {
    try {
      const updated = await fn();
      await refreshJobs();
      ctx.notify(updated.status === "failed" ? "warn" : "ok", `${label}: status='${updated.status}'${updated.last_error_code ? ` (${updated.last_error_code})` : ""}`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="grid grid-2">
        <div className="card">
          <h3>Render Profiles</h3>
          <table>
            <thead><tr><th>Profile</th><th>Defaults</th><th>Min RAM</th></tr></thead>
            <tbody>
              {profiles.map((p) => (
                <tr key={p.profile}>
                  <td><strong>{p.label}</strong><div className="muted">{p.recommended_engine}</div></td>
                  <td>{p.default_width}×{p.default_height} @ {p.default_fps}fps ({p.default_samples} smp)</td>
                  <td>{p.min_ram_gb} GB {p.cloud_recommended ? <span className="pill warn">Cloud rec.</span> : null}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3>Adapters & Job Enqueue</h3>
          {adapters.map((a) => (
            <div key={a.adapter_id} style={{ marginBottom: 8 }}>
              <span className={`pill ${a.available ? "ok" : "warn"}`}>{a.adapter_id}</span>{" "}
              {a.requires_approval && <span className="pill err">APPROVAL REQUIRED</span>}
              <div className="muted">{a.message}</div>
            </div>
          ))}
          <div className="form-grid" style={{ marginTop: 12 }}>
            <label className="field">Job ID<input value={jobId} onChange={(e) => setJobId(e.target.value)} /></label>
            <label className="field">Adapter
              <select value={adapterId} onChange={(e) => setAdapterId(e.target.value)}>
                {adapters.map((a) => <option key={a.adapter_id} value={a.adapter_id}>{a.adapter_id}</option>)}
              </select>
            </label>
            <label className="field">Profile
              <select value={profile} onChange={(e) => setProfile(e.target.value as RenderProfile)}>
                <option value="preview">preview</option>
                <option value="standard">standard</option>
                <option value="high_quality">high_quality</option>
              </select>
            </label>
          </div>
          <div className="btn-row"><button className="btn" onClick={enqueue}>Enqueue Job</button></div>
        </div>
      </div>

      <div className="card">
        <h3>Persistent Render Job Queue ({jobs.length})</h3>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Job ID</th><th>Adapter / Profile</th><th>Status</th><th>Attempts</th><th>Last Error</th><th>Actions</th></tr></thead>
            <tbody>
              {jobs.length === 0 ? (
                <tr><td colSpan={6} className="muted">No render jobs yet.</td></tr>
              ) : (
                jobs.map((j) => (
                  <tr key={j.job_id}>
                    <td><strong>{j.job_id}</strong><div className="muted">{j.project_id ?? "—"}</div></td>
                    <td>{j.adapter_id} / {j.render_profile}</td>
                    <td><span className={`pill ${j.status === "completed" ? "ok" : j.status === "failed" ? "err" : "info"}`}>{j.status}</span></td>
                    <td>{j.attempt} / {j.max_retries + 1}</td>
                    <td className="muted">{j.last_error_code ? `${j.last_error_code}: ${j.last_error_message}` : "—"}</td>
                    <td>
                      <div className="btn-row" style={{ marginTop: 0 }}>
                        {j.status === "queued" && <button className="btn" onClick={() => act(() => api.dispatchJob(j.job_id), "Dispatch")}>Dispatch</button>}
                        {j.status === "failed" && <button className="btn secondary" onClick={() => act(() => api.retryJob(j.job_id), "Retry")}>Retry</button>}
                        {(j.status === "queued" || j.status === "failed") && <button className="btn danger" onClick={() => act(() => api.cancelJob(j.job_id), "Cancel")}>Cancel</button>}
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

export const QualityControlView: React.FC<{ ctx: SharedCtx }> = ({ ctx }) => {
  const [report, setReport] = useState<QualityReport | null>(null);
  const project = ctx.activeProject?.project;

  const runQC = async () => {
    if (!project) return;
    try {
      const res = await api.reviewProjectQC(project.project_id);
      setReport(res);
      ctx.notify("ok", `Completed QC review for '${project.project_id}'.`);
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  if (!project) {
    return <div className="card muted">Select or create a project first to run Quality Control.</div>;
  }

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="card">
        <h3>Quality Control Review: {project.name}</h3>
        <div className="banner warn">
          Automated technical QC checks do <strong>NOT</strong> certify scientific accuracy. Technical, licensing, and scientific-review results are tracked independently.
        </div>
        <button className="btn" onClick={runQC}>Run Project QC Review</button>
      </div>

      {report && (
        <>
          <div className="grid grid-4">
            <div className="card">
              <div className="muted">Technical QC</div>
              <div style={{ marginTop: 8 }}><span className={`pill ${report.technical_passed ? "ok" : "err"}`}>{report.technical_passed ? "PASS" : "FAIL"}</span></div>
            </div>
            <div className="card">
              <div className="muted">Asset Licensing</div>
              <div style={{ marginTop: 8 }}><span className={`pill ${report.asset_licensing_passed ? "ok" : "err"}`}>{report.asset_licensing_passed ? "CLEARED" : "ISSUES"}</span></div>
            </div>
            <div className="card">
              <div className="muted">Scientific Review</div>
              <div style={{ marginTop: 8 }}><span className={`pill ${report.scientific_review_status === "reviewed_with_disclosures" ? "ok" : "warn"}`}>{report.scientific_review_status}</span></div>
            </div>
            <div className="card">
              <div className="muted">Release Ready</div>
              <div style={{ marginTop: 8 }}><span className={`pill ${report.overall_release_ready ? "ok" : "warn"}`}>{report.overall_release_ready ? "READY" : "NOT READY"}</span></div>
            </div>
          </div>

          <div className="card">
            <h3>Checks & Findings</h3>
            <table>
              <thead><tr><th>Check</th><th>Category</th><th>Severity</th><th>Message</th></tr></thead>
              <tbody>
                {report.checks.map((c, idx) => (
                  <tr key={`${c.check_id}-${idx}`}>
                    <td><code>{c.check_id}</code></td>
                    <td>{c.category}</td>
                    <td><span className={`pill ${c.severity === "pass" ? "ok" : c.severity === "fail" ? "err" : "warn"}`}>{c.severity}</span></td>
                    <td>{c.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
};

export const ExportCentreView: React.FC<{
  ffmpeg: FFmpegStatus | null;
  presets: ExportSettings[];
  ctx: SharedCtx;
}> = ({ ffmpeg, presets, ctx }) => {
  const [selectedPreset, setSelectedPreset] = useState("vertical_9x16_preview");
  const [plan, setPlan] = useState<CompositionPlan | null>(null);

  const buildPlan = async () => {
    const presetObj = presets.find((p) => p.preset_name === selectedPreset) ?? presets[0];
    if (!presetObj) return;
    try {
      const res = await api.planComposition({
        composition_id: "bh-export-plan",
        title: ctx.activeProject?.project.name ?? "Black Hole Explainer",
        clips: [
          {
            clip_id: "scene-1",
            source_path: "renders/scene1.mp4",
            order: 0,
            duration_seconds: 8,
            transition_out: "cross_dissolve",
            transition_duration_seconds: 1,
          },
          {
            clip_id: "scene-2",
            source_path: "renders/scene2.mp4",
            order: 1,
            duration_seconds: 10,
          },
        ],
        audio_tracks: [],
        export: {
          preset_name: presetObj.preset_name,
          width: presetObj.width,
          height: presetObj.height,
          fps: presetObj.fps,
          video_codec: presetObj.video_codec,
          audio_codec: presetObj.audio_codec,
          crf: presetObj.crf,
          x264_preset: presetObj.x264_preset,
          audio_bitrate: presetObj.audio_bitrate,
        },
      });
      setPlan(res);
      ctx.notify("ok", "Generated FFmpeg dry-run export plan (no MP4 written).");
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  return (
    <div className="grid" style={{ gap: 16 }}>
      {!ffmpeg?.ffmpeg_available && (
        <div className="banner warn">
          FFmpeg / FFprobe are <strong>not installed</strong> on this host. Export planning works; actual MP4 generation requires installing FFmpeg first.
        </div>
      )}
      <div className="card">
        <h3>Export Presets (9:16 Vertical & 16:9 Horizontal)</h3>
        <div className="form-grid">
          <label className="field">Select Export Preset
            <select value={selectedPreset} onChange={(e) => setSelectedPreset(e.target.value)}>
              {presets.map((p) => (
                <option key={p.preset_name} value={p.preset_name}>
                  {p.preset_name} ({p.width}×{p.height} @ {p.fps}fps)
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="btn-row"><button className="btn" onClick={buildPlan}>Preview FFmpeg Composition Plan</button></div>
      </div>
      {plan && (
        <div className="card">
          <h3>Plan: {plan.aspect_ratio_label} • Expected Duration: {plan.expected_duration_seconds}s</h3>
          <pre className="code">{plan.command_preview.join(" ")}</pre>
          <h3 style={{ marginTop: 14 }}>Filtergraph</h3>
          <pre className="code">{plan.filter_complex}</pre>
        </div>
      )}
    </div>
  );
};

export const HistoryDiagnosticsView: React.FC<{
  health: HealthResponse | null;
  ctx: SharedCtx;
}> = ({ health, ctx }) => {
  const [revisions, setRevisions] = useState<ProjectRevisionInfo[]>([]);
  const [validation, setValidation] = useState<ValidationReport | null>(null);
  const [snapshot, setSnapshot] = useState<ProjectSchema | null>(null);
  const project = ctx.activeProject?.project;

  const loadDiagnostics = async () => {
    if (!project) return;
    try {
      const [revs, val] = await Promise.all([
        api.getRevisions(project.project_id),
        api.validateProject(project.project_id),
      ]);
      setRevisions(revs);
      setValidation(val);
      ctx.notify("ok", "Loaded revision history and validation diagnostics.");
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  const openSnapshot = async (rev: number) => {
    if (!project) return;
    try {
      setSnapshot(await api.getRevisionSnapshot(project.project_id, rev));
    } catch (err) {
      ctx.notify("error", String(err));
    }
  };

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="card">
        <h3>System Health & Diagnostics</h3>
        <pre className="code">{JSON.stringify(health ?? { status: "unavailable" }, null, 2)}</pre>
      </div>
      {project ? (
        <div className="card">
          <h3>Project History & Validation: {project.project_id}</h3>
          <div className="btn-row"><button className="btn" onClick={loadDiagnostics}>Load Revisions & Validate</button></div>
          {revisions.length > 0 && (
            <table style={{ marginTop: 12 }}>
              <thead><tr><th>Revision</th><th>Schema</th><th>Reason</th><th>Saved</th><th>Inspect</th></tr></thead>
              <tbody>
                {revisions.map((r) => (
                  <tr key={r.revision}>
                    <td>v{r.revision}</td>
                    <td>{r.schema_version}</td>
                    <td>{r.reason}</td>
                    <td className="muted">{r.saved_at}</td>
                    <td><button className="btn secondary" onClick={() => openSnapshot(r.revision)}>View JSON</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {validation && (
            <pre className="code">{JSON.stringify(validation, null, 2)}</pre>
          )}
          {snapshot && (
            <pre className="code">{JSON.stringify(snapshot, null, 2)}</pre>
          )}
        </div>
      ) : (
        <div className="card muted">Select a project in <strong>Projects</strong> to inspect revision history.</div>
      )}
    </div>
  );
};
