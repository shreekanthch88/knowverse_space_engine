"""Translates declarative template configs into Blender-ready SceneSpec blueprints."""

from __future__ import annotations

from typing import Any

from backend.app.schemas.common import RenderProfile
from scene_builder.animation_manager import (
    AnimationController,
    CircularOrbitTrajectory,
    EasingType,
    ObjectAnimationSpec,
    ScenePlaybackTiming,
)
from scene_builder.camera_manager import CameraController, CameraSpec
from scene_builder.lighting_manager import (
    LightKind,
    LightSpec,
    MaterialKind,
    MaterialSpec,
    WorldSpec,
)
from scene_builder.object_manager import ObjectKind, SceneObjectSpec
from scene_builder.scene_spec import (
    ColorRGB,
    RenderEngineName,
    RenderOutputConfig,
    SceneSpec,
    Transform3D,
    Vector3,
)

_CAMERA_PRESETS: dict[str, tuple[Vector3, Vector3, float]] = {
    "orbit_reveal": (Vector3(x=0.0, y=-14.5, z=5.2), Vector3(x=0.0, y=0.0, z=0.0), 38.0),
    "equatorial_glide": (Vector3(x=-13.0, y=-6.0, z=1.4), Vector3(x=0.0, y=0.0, z=0.0), 42.0),
    "polar_overview": (Vector3(x=0.0, y=-9.0, z=14.0), Vector3(x=0.0, y=0.0, z=0.0), 34.0),
}

_PROFILE_RENDER_DEFAULTS: dict[RenderProfile, dict[str, Any]] = {
    RenderProfile.PREVIEW: {"width": 540, "height": 960, "samples": 16, "engine": RenderEngineName.EEVEE},
    RenderProfile.STANDARD: {"width": 1080, "height": 1920, "samples": 32, "engine": RenderEngineName.EEVEE},
    RenderProfile.HIGH_QUALITY: {"width": 1080, "height": 1920, "samples": 64, "engine": RenderEngineName.CYCLES},
}


def build_black_hole_scene_spec(
    template_scene_config: dict[str, Any],
    *,
    scene_id: str = "black_hole_preview",
    render_profile: RenderProfile = RenderProfile.PREVIEW,
    frame_end: int = 1,
    engine: RenderEngineName | None = None,
) -> SceneSpec:
    """Convert `astronomy/black_hole_basic` scene config into a concrete SceneSpec."""
    visuals = template_scene_config["visual_elements"]
    disk_cfg = visuals["accretion_disk"]
    accent_rgb = ColorRGB.from_hex(disk_cfg.get("accent_color", "#FF9A3C"))
    glow_strength = float(disk_cfg.get("glow_intensity", 1.2)) * 4.0

    preset_name = template_scene_config.get("camera", {}).get("preset", "orbit_reveal")
    cam_loc, cam_target, cam_lens = _CAMERA_PRESETS.get(
        preset_name, _CAMERA_PRESETS["orbit_reveal"]
    )

    profile_defaults = _PROFILE_RENDER_DEFAULTS[render_profile]

    materials = [
        MaterialSpec(
            name="mat_event_horizon",
            kind=MaterialKind.PRINCIPLED,
            base_color=ColorRGB(r=0.0, g=0.0, b=0.0),
            roughness=1.0,
            metallic=0.0,
        ),
        MaterialSpec(
            name="mat_accretion_disk",
            kind=MaterialKind.EMISSION,
            base_color=accent_rgb,
            emission_color=accent_rgb,
            emission_strength=round(glow_strength, 3),
        ),
        MaterialSpec(
            name="mat_lensing_ring",
            kind=MaterialKind.EMISSION,
            base_color=ColorRGB(r=1.0, g=0.82, b=0.58),
            emission_color=ColorRGB(r=1.0, g=0.82, b=0.58),
            emission_strength=round(max(1.5, glow_strength * 0.6), 3),
            alpha=0.8,
        ),
        MaterialSpec(
            name="mat_spacetime_grid",
            kind=MaterialKind.WIREFRAME,
            base_color=ColorRGB(r=0.22, g=0.55, b=0.95),
            emission_color=ColorRGB(r=0.18, g=0.48, b=0.95),
            emission_strength=1.5,
        ),
        MaterialSpec(
            name="mat_orbiting_body",
            kind=MaterialKind.PRINCIPLED,
            base_color=ColorRGB(r=0.82, g=0.90, b=1.0),
            emission_color=ColorRGB(r=0.45, g=0.72, b=1.0),
            emission_strength=0.8,
            roughness=0.25,
            metallic=0.2,
        ),
    ]

    objects: list[SceneObjectSpec] = [
        SceneObjectSpec(
            name="EventHorizon",
            kind=ObjectKind.UV_SPHERE,
            material_name="mat_event_horizon",
            geometry_params={"radius": 1.0, "segments": 32, "rings": 16},
        ),
        SceneObjectSpec(
            name="AccretionDisk",
            kind=ObjectKind.ANNULUS_DISK,
            transform=Transform3D(rotation_degrees=Vector3(x=8.0, y=0.0, z=0.0)),
            material_name="mat_accretion_disk",
            geometry_params={
                "inner_radius": float(disk_cfg.get("inner_ratio_to_rs", 1.8)) * 0.6,
                "outer_radius": min(8.5, float(disk_cfg.get("outer_ratio_to_rs", 6.0))),
                "segments": int(disk_cfg.get("segments", 48)),
            },
        ),
    ]

    if visuals.get("gravitational_lensing_ring", {}).get("enabled", True):
        objects.append(
            SceneObjectSpec(
                name="GravitationalLensingRing",
                kind=ObjectKind.TORUS,
                transform=Transform3D(rotation_degrees=Vector3(x=90.0, y=0.0, z=0.0)),
                material_name="mat_lensing_ring",
                geometry_params={"major_radius": 2.15, "minor_radius": 0.08, "major_segments": 48, "minor_segments": 16},
            )
        )

    if visuals.get("spacetime_grid", {}).get("enabled", True):
        grid_sub = int(visuals["spacetime_grid"].get("subdivisions", 24))
        objects.append(
            SceneObjectSpec(
                name="SpacetimeGrid",
                kind=ObjectKind.GRAVITY_GRID,
                transform=Transform3D(location=Vector3(x=0.0, y=0.0, z=-2.2)),
                material_name="mat_spacetime_grid",
                geometry_params={"size": 14.0, "subdivisions": grid_sub, "well_depth": 2.8, "well_sigma": 2.4},
                shade_smooth=False,
            )
        )

    if visuals.get("orbiting_body", {}).get("enabled", True):
        orbit_r = min(6.5, float(visuals["orbiting_body"].get("orbit_radius_ratio_to_rs", 4.5)))
        objects.append(
            SceneObjectSpec(
                name="OrbitPath",
                kind=ObjectKind.ORBIT_RING,
                material_name="mat_spacetime_grid",
                geometry_params={"radius": orbit_r, "minor_radius": 0.025, "major_segments": 64},
            )
        )
        objects.append(
            SceneObjectSpec(
                name="OrbitingTestBody",
                kind=ObjectKind.UV_SPHERE,
                transform=Transform3D(location=Vector3(x=orbit_r, y=0.0, z=0.0)),
                material_name="mat_orbiting_body",
                geometry_params={"radius": 0.24, "segments": 24, "rings": 12},
            )
        )

    lights = [
        LightSpec(
            name="KeyAreaLight",
            kind=LightKind.AREA,
            location=Vector3(x=6.0, y=-8.0, z=7.0),
            rotation_degrees=Vector3(x=50.0, y=0.0, z=35.0),
            color=ColorRGB(r=1.0, g=0.92, b=0.80),
            energy=250.0,
            size=4.0,
        ),
        LightSpec(
            name="RimPointLight",
            kind=LightKind.POINT,
            location=Vector3(x=-7.0, y=6.0, z=4.0),
            color=ColorRGB(r=0.45, g=0.70, b=1.0),
            energy=140.0,
        ),
    ]

    camera = CameraSpec(location=cam_loc, target=cam_target, lens_mm=cam_lens)
    world = WorldSpec(background_color=ColorRGB(r=0.006, g=0.008, b=0.016), strength=1.0)
    render_cfg = RenderOutputConfig(
        width=profile_defaults["width"],
        height=profile_defaults["height"],
        fps=int(template_scene_config.get("fps", 24)),
        frame_start=1,
        frame_end=frame_end,
        samples=profile_defaults["samples"],
        engine=engine or profile_defaults["engine"],
        render_profile=render_profile,
        device="CPU",
    )

    return SceneSpec(
        scene_id=scene_id,
        title="Black Hole Illustrative Scene",
        world=world.model_dump(),
        materials=[m.model_dump() for m in materials],
        objects=[o.model_dump() for o in objects],
        lights=[l.model_dump() for l in lights],
        camera=camera.model_dump(),
        render=render_cfg,
        metadata={
            "source_template": "astronomy/black_hole_basic",
            "representation_level": "approximate_simulation",
            "labels": list(template_scene_config.get("labels", [])),
        },
    )


def attach_black_hole_animation(
    spec: SceneSpec,
    *,
    duration_seconds: float = 5.0,
    fps: int = 24,
) -> SceneSpec:
    """Attach deterministic disk spin, orbiting body trajectory, and camera reveal to a black-hole SceneSpec."""
    timing = ScenePlaybackTiming(fps=fps, duration_seconds=duration_seconds, frame_start=1)
    anim_ctrl = AnimationController(timing)
    cam_ctrl = CameraController(timing)

    object_names = {obj["name"] for obj in spec.objects}
    animations: list[ObjectAnimationSpec] = []

    if "AccretionDisk" in object_names:
        animations.append(
            ObjectAnimationSpec(
                object_name="AccretionDisk",
                tracks=[anim_ctrl.spin_track(axis="z", start_degrees=0.0, end_degrees=180.0, easing=EasingType.LINEAR)],
            )
        )

    if "OrbitingTestBody" in object_names:
        body_obj = next(obj for obj in spec.objects if obj["name"] == "OrbitingTestBody")
        orbit_r = max(2.0, abs(float(body_obj.get("transform", {}).get("location", {}).get("x", 4.5))))
        orbit_track = anim_ctrl.track_from_trajectory(
            CircularOrbitTrajectory(radius=orbit_r, start_angle_degrees=0.0, end_angle_degrees=360.0),
            sample_step=max(1, timing.frame_count // 24),
        )
        animations.append(ObjectAnimationSpec(object_name="OrbitingTestBody", tracks=[orbit_track]))

    camera_anim = cam_ctrl.orbit_reveal(
        camera_name=spec.camera.get("name", "MainCamera"),
        radius=14.5,
        height_offset=5.2,
        start_angle_degrees=-95.0,
        end_angle_degrees=-35.0,
        lens_start_mm=34.0,
        lens_end_mm=42.0,
        sample_step=max(1, timing.frame_count // 20),
    )

    updated_render = spec.render.model_copy(
        update={"fps": fps, "frame_start": timing.frame_start, "frame_end": timing.frame_end}
    )
    return spec.model_copy(
        update={
            "render": updated_render,
            "animations": [a.model_dump() for a in animations],
            "camera_animation": camera_anim.model_dump(),
        }
    )
