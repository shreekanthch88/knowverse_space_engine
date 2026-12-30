"""Engine-agnostic 3D scene specification primitives (Phase 4)."""

from scene_builder.camera_manager import CameraSpec
from scene_builder.lighting_manager import LightSpec, MaterialSpec, WorldSpec
from scene_builder.object_manager import SceneObjectSpec
from scene_builder.scene_spec import (
    ColorRGB,
    RenderEngineName,
    RenderOutputConfig,
    SceneSpec,
    Transform3D,
    Vector3,
)

__all__ = [
    "CameraSpec",
    "ColorRGB",
    "LightSpec",
    "MaterialSpec",
    "RenderEngineName",
    "RenderOutputConfig",
    "SceneObjectSpec",
    "SceneSpec",
    "Transform3D",
    "Vector3",
    "WorldSpec",
]
