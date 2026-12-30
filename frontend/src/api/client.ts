export type SubjectFamily =
  | "astronomy"
  | "physics"
  | "biology"
  | "chemistry"
  | "earth_science"
  | "technology";

export type OutputMode = "scientific_animation" | "cinematic_educational_video";
export type RenderProfile = "preview" | "standard" | "high_quality";
export type ProjectStatus = "draft" | "ready" | "rendering" | "completed" | "failed" | "archived";

export interface HealthResponse {
  status: string;
  app_name: string;
  brand: string;
  version: string;
  environment: string;
  phase: string;
  timestamp: string;
}

export interface ProjectResolution {
  width: number;
  height: number;
  fps: number;
}

export interface ScientificDisclosure {
  representation_level: string;
  assumptions: string[];
  units: string[];
  sources: string[];
  limitations: string[];
  reviewed: boolean;
  notes: string;
}

export interface AssetReference {
  asset_id: string;
  name: string;
  asset_type: string;
  source: string;
  creator: string;
  license_name: string;
  attribution: string;
  commercial_use_allowed: boolean;
  modification_allowed: boolean;
  synthetic_or_ai_generated: boolean;
}

export interface SceneSchema {
  scene_id: string;
  order: number;
  title: string;
  description: string;
  template_id: string | null;
  template_parameters: Record<string, unknown>;
  timing: { start_seconds: number; duration_seconds: number; fps: number };
  transition_in: { transition_type: string; duration_seconds: number };
  transition_out: { transition_type: string; duration_seconds: number };
  narration_text: string | null;
  labels: string[];
  asset_refs: AssetReference[];
}

export interface ProjectSchema {
  schema_version: string;
  project_id: string;
  name: string;
  description: string;
  output_mode: OutputMode;
  subject_family: SubjectFamily;
  topic: string;
  status: ProjectStatus;
  render_profile: RenderProfile;
  resolution: ProjectResolution;
  scenes: SceneSchema[];
  assets: AssetReference[];
  scientific_disclosure: ScientificDisclosure;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface ProjectSummary {
  project_id: string;
  name: string;
  output_mode: OutputMode;
  subject_family: SubjectFamily;
  topic: string;
  status: ProjectStatus;
  render_profile: RenderProfile;
  schema_version: string;
  revision: number;
  scene_count: number;
  asset_count: number;
  total_duration_seconds: number;
  updated_at: string;
}

export interface ProjectResponse {
  revision: number;
  total_duration_seconds: number;
  aspect_ratio_label: string;
  project: ProjectSchema;
}

export interface ProjectRevisionInfo {
  revision: number;
  schema_version: string;
  saved_at: string;
  reason: string;
}

export interface ValidationReport {
  project_id: string;
  revision: number;
  schema_version: string;
  is_valid: boolean;
  scene_count: number;
  total_duration_seconds: number;
  issues: { severity: string; code: string; message: string; target?: string | null }[];
}

export interface TemplateSummary {
  template_id: string;
  version: string;
  name: string;
  description: string;
  subject_family: SubjectFamily;
  representation_level: string;
  parameter_count: number;
  recommended_duration_seconds: number;
  tags: string[];
}

export interface TemplateParameterSpec {
  name: string;
  label: string;
  description: string;
  param_type: "integer" | "float" | "boolean" | "string" | "enum" | "color_hex";
  unit?: string | null;
  required: boolean;
  default: unknown;
  min_value?: number | null;
  max_value?: number | null;
  choices: string[];
}

export interface TemplateManifest {
  template_id: string;
  version: string;
  name: string;
  description: string;
  subject_family: SubjectFamily;
  parameters: TemplateParameterSpec[];
  scientific_disclosure: ScientificDisclosure;
  license_info: {
    author: string;
    source: string;
    license_name: string;
    commercial_use_allowed: boolean;
    modification_allowed: boolean;
  };
  labels: string[];
  tags: string[];
}

export interface TemplateConfigResult {
  template_id: string;
  version: string;
  render_profile: RenderProfile;
  validated_parameters: Record<string, unknown>;
  scientific_disclosure: ScientificDisclosure;
  scene_config: Record<string, unknown>;
}

export interface BlenderStatus {
  available: boolean;
  executable: string | null;
  version: string | null;
  worker_script_exists: boolean;
  message: string;
}

export interface BlenderPlan {
  blender_available: boolean;
  blender_version: string | null;
  command_preview: string[];
  scene_spec: Record<string, unknown>;
}

export interface FFmpegStatus {
  ffmpeg_available: boolean;
  ffmpeg_version: string | null;
  ffprobe_available: boolean;
  ffprobe_version: string | null;
  message: string;
}

export interface ExportSettings {
  preset_name: string;
  width: number;
  height: number;
  fps: number;
  video_codec: string;
  audio_codec: string;
  crf: number;
  x264_preset: string;
  audio_bitrate: string;
}

export interface CompositionPlan {
  composition_id: string;
  ffmpeg_available: boolean;
  ffprobe_available: boolean;
  expected_duration_seconds: number;
  aspect_ratio_label: string;
  output_path: string;
  filter_complex: string;
  command_preview: string[];
}

export interface HostResources {
  os_platform: string;
  cpu_logical_cores: number;
  total_ram_gb: number | null;
  available_ram_gb: number | null;
  ram_used_percent: number | null;
  disk_path: string;
  disk_total_gb: number;
  disk_free_gb: number;
  disk_used_percent: number;
  profile_suitability: Record<string, { recommended_locally: boolean; warnings: string[] }>;
}

export interface RenderProfileConfig {
  profile: RenderProfile;
  label: string;
  purpose: string;
  default_width: number;
  default_height: number;
  default_fps: number;
  default_samples: number;
  recommended_engine: string;
  min_ram_gb: number;
  cloud_recommended: boolean;
  policy_note: string;
}

export interface AdapterStatus {
  adapter_id: string;
  is_cloud: boolean;
  enabled: boolean;
  available: boolean;
  requires_approval: boolean;
  message: string;
}

export interface RenderJob {
  job_id: string;
  project_id: string | null;
  scene_id: string | null;
  adapter_id: string;
  render_profile: RenderProfile;
  status: "queued" | "running" | "completed" | "failed" | "cancelled";
  progress_percent: number;
  attempt: number;
  max_retries: number;
  last_error_code: string | null;
  last_error_message: string | null;
  diagnostics: string[];
  updated_at: string;
}

export interface QualityReport {
  report_id: string;
  project_id: string | null;
  technical_passed: boolean;
  asset_licensing_passed: boolean;
  scientific_review_status: string;
  overall_release_ready: boolean;
  scientific_accuracy_note: string;
  checks: { check_id: string; category: string; severity: string; message: string; target?: string | null }[];
  scientific_checklist: {
    representation_level: string;
    epistemic_category: string;
    human_review_completed: boolean;
    status: string;
    items: { item: string; passed: boolean; value?: string }[];
  } | null;
  license_audit: {
    asset_id: string;
    name: string;
    license_name: string;
    commercial_use_allowed: boolean;
    attribution_present: boolean;
    approved_for_commercial_release: boolean;
    notes: string[];
  }[];
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (response.status === 204) {
    return undefined as T;
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const msg =
      body && typeof body === "object" && "message" in body
        ? String((body as { message: unknown }).message)
        : `HTTP ${response.status}`;
    const code =
      body && typeof body === "object" && "code" in body
        ? String((body as { code: unknown }).code)
        : `HTTP_${response.status}`;
    throw new Error(`${code}: ${msg}`);
  }
  return body as T;
}

export const api = {
  getHealth: () => request<HealthResponse>("/health"),
  getBlenderStatus: () => request<BlenderStatus>("/api/v1/engines/blender/status"),
  planBlackHole: (payload: Record<string, unknown>) =>
    request<BlenderPlan>("/api/v1/engines/blender/black-hole/plan", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getFFmpegStatus: () => request<FFmpegStatus>("/api/v1/engines/composition/status"),
  getExportPresets: () => request<ExportSettings[]>("/api/v1/engines/composition/presets"),
  planComposition: (payload: Record<string, unknown>) =>
    request<CompositionPlan>("/api/v1/engines/composition/plan", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getResources: () => request<HostResources>("/api/v1/rendering/resources"),
  getRenderProfiles: () => request<RenderProfileConfig[]>("/api/v1/rendering/profiles"),
  getRenderAdapters: () => request<AdapterStatus[]>("/api/v1/rendering/adapters"),
  listJobs: () => request<RenderJob[]>("/api/v1/rendering/jobs"),
  enqueueJob: (payload: Record<string, unknown>) =>
    request<RenderJob>("/api/v1/rendering/jobs", { method: "POST", body: JSON.stringify(payload) }),
  dispatchJob: (jobId: string) =>
    request<RenderJob>(`/api/v1/rendering/jobs/${encodeURIComponent(jobId)}/dispatch`, { method: "POST" }),
  cancelJob: (jobId: string) =>
    request<RenderJob>(`/api/v1/rendering/jobs/${encodeURIComponent(jobId)}/cancel`, { method: "POST" }),
  retryJob: (jobId: string) =>
    request<RenderJob>(`/api/v1/rendering/jobs/${encodeURIComponent(jobId)}/retry`, { method: "POST" }),
  listProjects: () => request<ProjectSummary[]>("/api/v1/projects"),
  getProject: (projectId: string) => request<ProjectResponse>(`/api/v1/projects/${encodeURIComponent(projectId)}`),
  createProject: (payload: Record<string, unknown>) =>
    request<ProjectResponse>("/api/v1/projects", { method: "POST", body: JSON.stringify(payload) }),
  updateProject: (projectId: string, payload: Record<string, unknown>) =>
    request<ProjectResponse>(`/api/v1/projects/${encodeURIComponent(projectId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteProject: (projectId: string) =>
    request<void>(`/api/v1/projects/${encodeURIComponent(projectId)}`, { method: "DELETE" }),
  getRevisions: (projectId: string) =>
    request<ProjectRevisionInfo[]>(`/api/v1/projects/${encodeURIComponent(projectId)}/revisions`),
  getRevisionSnapshot: (projectId: string, revision: number) =>
    request<ProjectSchema>(`/api/v1/projects/${encodeURIComponent(projectId)}/revisions/${revision}`),
  validateProject: (projectId: string) =>
    request<ValidationReport>(`/api/v1/projects/${encodeURIComponent(projectId)}/validate`),
  addScene: (projectId: string, payload: Record<string, unknown>) =>
    request<ProjectResponse>(`/api/v1/projects/${encodeURIComponent(projectId)}/scenes`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateScene: (projectId: string, sceneId: string, payload: Record<string, unknown>) =>
    request<ProjectResponse>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/scenes/${encodeURIComponent(sceneId)}`,
      { method: "PATCH", body: JSON.stringify(payload) },
    ),
  deleteScene: (projectId: string, sceneId: string) =>
    request<ProjectResponse>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/scenes/${encodeURIComponent(sceneId)}`,
      { method: "DELETE" },
    ),
  reorderScenes: (projectId: string, sceneIds: string[]) =>
    request<ProjectResponse>(`/api/v1/projects/${encodeURIComponent(projectId)}/scenes/order`, {
      method: "PUT",
      body: JSON.stringify({ scene_ids: sceneIds, recompute_timeline: true }),
    }),
  listTemplates: () => request<TemplateSummary[]>("/api/v1/templates"),
  getTemplateManifest: (templateId: string) => request<TemplateManifest>(`/api/v1/templates/${templateId}`),
  configureTemplate: (templateId: string, payload: Record<string, unknown>) =>
    request<TemplateConfigResult>(`/api/v1/templates/${templateId}/configure`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  renderOverlaySvg: (payload: Record<string, unknown>) =>
    request<{ overlay_id: string; width: number; height: number; element_count: number; svg: string }>(
      "/api/v1/engines/motion-graphics/render-svg",
      { method: "POST", body: JSON.stringify(payload) },
    ),
  getBlackHoleOverlaySvg: async (width: number, height: number): Promise<string> => {
    const res = await fetch(
      `${API_BASE}/api/v1/engines/motion-graphics/black-hole/overlay?width=${width}&height=${height}`,
    );
    if (!res.ok) throw new Error(`Failed to fetch SVG overlay (${res.status})`);
    return res.text();
  },
  reviewProjectQC: (projectId: string) =>
    request<QualityReport>(`/api/v1/qc/projects/${encodeURIComponent(projectId)}/review`, {
      method: "POST",
      body: JSON.stringify({}),
    }),
};
