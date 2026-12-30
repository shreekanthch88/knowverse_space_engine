"""Orchestrating QualityControlEngine producing persisted JSON QualityReports."""

from __future__ import annotations

from pathlib import Path

from backend.app.schemas.project import ProjectSchema
from quality_control.frame_checks import check_black_frames, check_frame_sequence
from quality_control.media_checks import (
    check_av_sync,
    check_mp4_integrity,
    check_resolution_and_duration,
    check_wav_audio,
)
from quality_control.review_checks import (
    audit_asset_licensing,
    build_scientific_review_checklist,
)
from quality_control.schemas import QCCheckResult, QCSeverity, QualityReport


def _summarize_render_log(log_path: Path | None) -> tuple[dict[str, object], QCCheckResult | None]:
    if log_path is None:
        return {}, None
    if not log_path.is_file():
        return (
            {"log_path": str(log_path), "exists": False},
            QCCheckResult(
                check_id="logs.render_log",
                category="logs",
                severity=QCSeverity.WARNING,
                message=f"Render log not found: {log_path}",
                target=str(log_path),
            ),
        )
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    error_lines = [line for line in lines if "ERROR" in line.upper() or "TRACEBACK" in line.upper()]
    warning_lines = [line for line in lines if "WARNING" in line.upper()]
    summary = {
        "log_path": str(log_path),
        "line_count": len(lines),
        "error_count": len(error_lines),
        "warning_count": len(warning_lines),
    }
    severity = QCSeverity.FAIL if error_lines else (QCSeverity.WARNING if warning_lines else QCSeverity.PASS)
    msg = (
        f"Render log contains {len(error_lines)} error line(s)."
        if error_lines
        else f"Render log inspected ({len(lines)} lines, {len(warning_lines)} warnings)."
    )
    return summary, QCCheckResult(
        check_id="logs.render_log",
        category="logs",
        severity=severity,
        message=msg,
        target=str(log_path),
        details=summary,
    )


class QualityControlEngine:
    """Runs technical, scientific-review, and asset-licensing QC checks."""

    def evaluate_project(
        self,
        project: ProjectSchema,
        *,
        report_id: str | None = None,
        frames_dir: Path | None = None,
        expected_frames: int | None = None,
        video_path: Path | None = None,
        audio_path: Path | None = None,
        expected_duration_seconds: float | None = None,
        actual_width: int | None = None,
        actual_height: int | None = None,
        actual_video_duration: float | None = None,
        render_log_path: Path | None = None,
        black_frame_threshold: float = 5.0,
        max_av_drift_seconds: float = 0.25,
    ) -> QualityReport:
        checks: list[QCCheckResult] = []

        if frames_dir is not None:
            checks.extend(check_frame_sequence(frames_dir, expected_end=expected_frames))
            checks.extend(check_black_frames(frames_dir, luminance_threshold=black_frame_threshold))

        if video_path is not None:
            checks.append(check_mp4_integrity(video_path))

        audio_duration: float | None = None
        if audio_path is not None:
            audio_check, audio_duration = check_wav_audio(audio_path)
            checks.append(audio_check)

        if actual_video_duration is not None and audio_duration is not None:
            checks.append(
                check_av_sync(
                    video_duration_seconds=actual_video_duration,
                    audio_duration_seconds=audio_duration,
                    max_drift_seconds=max_av_drift_seconds,
                )
            )

        target_duration = (
            expected_duration_seconds
            if expected_duration_seconds is not None
            else project.total_duration_seconds
        )
        if actual_width is not None or actual_height is not None or actual_video_duration is not None:
            checks.extend(
                check_resolution_and_duration(
                    actual_width=actual_width,
                    actual_height=actual_height,
                    expected_width=project.resolution.width,
                    expected_height=project.resolution.height,
                    actual_duration_seconds=actual_video_duration,
                    expected_duration_seconds=target_duration,
                )
            )

        log_summary, log_check = _summarize_render_log(render_log_path)
        if log_check is not None:
            checks.append(log_check)

        sci_checklist, sci_check = build_scientific_review_checklist(project.scientific_disclosure)
        checks.append(sci_check)

        all_assets = [*project.assets]
        for scene in project.scenes:
            all_assets.extend(scene.asset_refs)
        license_audit, license_checks, licensing_passed = audit_asset_licensing(all_assets)
        checks.extend(license_checks)

        tech_checks = [c for c in checks if c.category in {"frames", "video", "audio", "sync", "logs"}]
        technical_passed = all(c.severity != QCSeverity.FAIL for c in tech_checks)
        overall_ready = (
            technical_passed
            and licensing_passed
            and sci_checklist.status == "reviewed_with_disclosures"
        )

        return QualityReport(
            report_id=report_id or f"qc-{project.project_id}",
            project_id=project.project_id,
            technical_passed=technical_passed,
            asset_licensing_passed=licensing_passed,
            scientific_review_status=sci_checklist.status,
            overall_release_ready=overall_ready,
            checks=checks,
            scientific_checklist=sci_checklist,
            license_audit=license_audit,
            render_log_summary=log_summary,
        )
