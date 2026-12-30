"""Standalone headless Blender (`bpy`) worker script for KNOWVERSE SCIENCE ENGINE.

Usage (invoked by BlenderAdapter):
    blender --background --factory-startup --python-exit-code 1 \
        --python render_scene.py -- --spec scene_spec.json --output-dir frames/
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

RESULT_MARKER = "KNOWVERSE_RENDER_RESULT:"


def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="KNOWVERSE headless Blender scene builder/renderer.")
    parser.add_argument("--spec", required=True, help="Path to scene_spec.json")
    parser.add_argument("--output-dir", required=True, help="Directory for rendered frame images")
    parser.add_argument("--save-blend", default=None, help="Optional path to save the generated .blend file")
    return parser.parse_args(argv)


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _configure_world(world_spec: dict[str, Any]) -> None:
    world = bpy.data.worlds.new("KnowverseWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node is not None:
        rgb = world_spec.get("background_color", {"r": 0.006, "g": 0.008, "b": 0.016})
        bg_node.inputs[0].default_value = (rgb["r"], rgb["g"], rgb["b"], 1.0)
        bg_node.inputs[1].default_value = float(world_spec.get("strength", 1.0))


def _create_materials(material_specs: list[dict[str, Any]]) -> dict[str, Any]:
    created: dict[str, Any] = {}
    for spec in material_specs:
        mat = bpy.data.materials.new(name=spec["name"])
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()

        output = nodes.new(type="ShaderNodeOutputMaterial")
        kind = spec.get("kind", "principled")
        base = spec.get("base_color", {"r": 1.0, "g": 1.0, "b": 1.0})
        emit = spec.get("emission_color", {"r": 0.0, "g": 0.0, "b": 0.0})
        emit_strength = float(spec.get("emission_strength", 0.0))

        if kind in ("emission", "wireframe"):
            shader = nodes.new(type="ShaderNodeEmission")
            shader.inputs["Color"].default_value = (
                emit["r"] if emit_strength > 0 else base["r"],
                emit["g"] if emit_strength > 0 else base["g"],
                emit["b"] if emit_strength > 0 else base["b"],
                1.0,
            )
            shader.inputs["Strength"].default_value = max(0.5, emit_strength)
            links.new(shader.outputs["Emission"], output.inputs["Surface"])
        else:
            shader = nodes.new(type="ShaderNodeBsdfPrincipled")
            shader.inputs["Base Color"].default_value = (base["r"], base["g"], base["b"], 1.0)
            if "Roughness" in shader.inputs:
                shader.inputs["Roughness"].default_value = float(spec.get("roughness", 0.5))
            if "Metallic" in shader.inputs:
                shader.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
            if "Emission Color" in shader.inputs and emit_strength > 0:
                shader.inputs["Emission Color"].default_value = (emit["r"], emit["g"], emit["b"], 1.0)
                shader.inputs["Emission Strength"].default_value = emit_strength
            elif "Emission" in shader.inputs and emit_strength > 0:
                shader.inputs["Emission"].default_value = (emit["r"], emit["g"], emit["b"], 1.0)
            links.new(shader.outputs["BSDF"], output.inputs["Surface"])

        created[spec["name"]] = mat
    return created


def _create_annulus_disk(name: str, params: dict[str, Any]) -> Any:
    inner_r = float(params.get("inner_radius", 1.5))
    outer_r = float(params.get("outer_radius", 5.5))
    segments = int(params.get("segments", 48))

    verts = []
    faces = []
    for i in range(segments):
        angle = (2.0 * math.pi * i) / segments
        ca, sa = math.cos(angle), math.sin(angle)
        verts.append((inner_r * ca, inner_r * sa, 0.0))
        verts.append((outer_r * ca, outer_r * sa, 0.0))
    for i in range(segments):
        nxt = (i + 1) % segments
        a, b = i * 2, i * 2 + 1
        c, d = nxt * 2 + 1, nxt * 2
        faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def _create_gravity_grid(name: str, params: dict[str, Any]) -> Any:
    size = float(params.get("size", 14.0))
    subdivisions = max(4, int(params.get("subdivisions", 24)))
    depth = float(params.get("well_depth", 2.8))
    sigma = float(params.get("well_sigma", 2.4))

    half = size / 2.0
    step = size / subdivisions
    verts = []
    faces = []

    for iy in range(subdivisions + 1):
        y = -half + iy * step
        for ix in range(subdivisions + 1):
            x = -half + ix * step
            r2 = x * x + y * y
            z = -depth * math.exp(-r2 / (2.0 * sigma * sigma))
            verts.append((x, y, z))

    stride = subdivisions + 1
    for iy in range(subdivisions):
        for ix in range(subdivisions):
            a = iy * stride + ix
            b = a + 1
            c = a + stride + 1
            d = a + stride
            faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    mod = obj.modifiers.new(name="GridWireframe", type="WIREFRAME")
    mod.thickness = 0.03
    mod.use_even_offset = True
    return obj


def _apply_transform(obj: Any, transform: dict[str, Any]) -> None:
    loc = transform.get("location", {"x": 0.0, "y": 0.0, "z": 0.0})
    rot = transform.get("rotation_degrees", {"x": 0.0, "y": 0.0, "z": 0.0})
    scl = transform.get("scale", {"x": 1.0, "y": 1.0, "z": 1.0})
    obj.location = (loc["x"], loc["y"], loc["z"])
    obj.rotation_euler = (
        math.radians(rot["x"]),
        math.radians(rot["y"]),
        math.radians(rot["z"]),
    )
    obj.scale = (scl["x"], scl["y"], scl["z"])


def _build_objects(object_specs: list[dict[str, Any]], materials: dict[str, Any]) -> None:
    for spec in object_specs:
        kind = spec["kind"]
        name = spec["name"]
        params = spec.get("geometry_params", {})

        if kind == "uv_sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=int(params.get("segments", 32)),
                ring_count=int(params.get("rings", 16)),
                radius=float(params.get("radius", 1.0)),
            )
            obj = bpy.context.active_object
            obj.name = name
        elif kind in ("torus", "orbit_ring"):
            bpy.ops.mesh.primitive_torus_add(
                major_radius=float(params.get("major_radius", params.get("radius", 2.0))),
                minor_radius=float(params.get("minor_radius", 0.05)),
                major_segments=int(params.get("major_segments", 48)),
                minor_segments=int(params.get("minor_segments", 12)),
            )
            obj = bpy.context.active_object
            obj.name = name
        elif kind == "annulus_disk":
            obj = _create_annulus_disk(name, params)
        elif kind == "plane":
            bpy.ops.mesh.primitive_plane_add(size=float(params.get("size", 2.0)))
            obj = bpy.context.active_object
            obj.name = name
        elif kind == "gravity_grid":
            obj = _create_gravity_grid(name, params)
        else:
            raise ValueError(f"Unsupported object kind: {kind}")

        _apply_transform(obj, spec.get("transform", {}))
        mat_name = spec.get("material_name")
        if mat_name and mat_name in materials:
            obj.data.materials.append(materials[mat_name])
        if spec.get("shade_smooth", True) and kind != "gravity_grid":
            for poly in obj.data.polygons:
                poly.use_smooth = True
        if not spec.get("visible", True):
            obj.hide_render = True


def _build_lights(light_specs: list[dict[str, Any]]) -> None:
    for spec in light_specs:
        light_data = bpy.data.lights.new(name=spec["name"], type=spec.get("kind", "POINT"))
        rgb = spec.get("color", {"r": 1.0, "g": 1.0, "b": 1.0})
        light_data.color = (rgb["r"], rgb["g"], rgb["b"])
        light_data.energy = float(spec.get("energy", 100.0))
        if hasattr(light_data, "size"):
            light_data.size = float(spec.get("size", 1.0))

        light_obj = bpy.data.objects.new(name=spec["name"], object_data=light_data)
        bpy.context.collection.objects.link(light_obj)
        loc = spec.get("location", {"x": 0.0, "y": 0.0, "z": 5.0})
        rot = spec.get("rotation_degrees", {"x": 0.0, "y": 0.0, "z": 0.0})
        light_obj.location = (loc["x"], loc["y"], loc["z"])
        light_obj.rotation_euler = (
            math.radians(rot["x"]),
            math.radians(rot["y"]),
            math.radians(rot["z"]),
        )


def _build_camera(camera_spec: dict[str, Any]) -> None:
    cam_data = bpy.data.cameras.new(name=camera_spec.get("name", "MainCamera"))
    cam_data.lens = float(camera_spec.get("lens_mm", 35.0))
    cam_data.clip_start = float(camera_spec.get("clip_start", 0.1))
    cam_data.clip_end = float(camera_spec.get("clip_end", 500.0))

    cam_obj = bpy.data.objects.new(cam_data.name, cam_data)
    bpy.context.collection.objects.link(cam_obj)

    loc = camera_spec.get("location", {"x": 0.0, "y": -14.0, "z": 5.5})
    target = camera_spec.get("target", {"x": 0.0, "y": 0.0, "z": 0.0})
    cam_obj.location = (loc["x"], loc["y"], loc["z"])

    direction = Vector((target["x"], target["y"], target["z"])) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj


def _select_engine(requested: str) -> str:
    scene = bpy.context.scene
    valid_engines = {
        item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items
    }
    if requested == "cycles" and "CYCLES" in valid_engines:
        scene.render.engine = "CYCLES"
        return "CYCLES"
    if requested == "workbench" and "BLENDER_WORKBENCH" in valid_engines:
        scene.render.engine = "BLENDER_WORKBENCH"
        return "BLENDER_WORKBENCH"
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES", "BLENDER_WORKBENCH"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            return candidate
    return scene.render.engine


def _configure_render(render_spec: dict[str, Any], output_dir: Path) -> str:
    scene = bpy.context.scene
    engine_used = _select_engine(str(render_spec.get("engine", "eevee")))

    scene.render.resolution_x = int(render_spec.get("width", 540))
    scene.render.resolution_y = int(render_spec.get("height", 960))
    scene.render.resolution_percentage = 100
    scene.render.fps = int(render_spec.get("fps", 24))
    scene.frame_start = int(render_spec.get("frame_start", 1))
    scene.frame_end = int(render_spec.get("frame_end", 1))
    scene.render.image_settings.file_format = str(render_spec.get("output_format", "PNG"))
    scene.render.film_transparent = bool(render_spec.get("transparent_background", False))
    scene.render.filepath = str(output_dir / "frame_####")

    samples = int(render_spec.get("samples", 16))
    if engine_used == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
    elif hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = samples

    return engine_used


def _apply_track_keyframes(obj: Any, track: dict[str, Any]) -> None:
    prop = track["property"]
    for kf in track.get("keyframes", []):
        frame = int(kf["frame"])
        val = kf["value"]
        if prop == "location":
            obj.location = (float(val[0]), float(val[1]), float(val[2]))
            obj.keyframe_insert(data_path="location", frame=frame)
        elif prop == "rotation_degrees":
            obj.rotation_euler = (
                math.radians(float(val[0])),
                math.radians(float(val[1])),
                math.radians(float(val[2])),
            )
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        elif prop == "scale":
            obj.scale = (float(val[0]), float(val[1]), float(val[2]))
            obj.keyframe_insert(data_path="scale", frame=frame)
        elif prop == "lens_mm" and hasattr(obj, "data") and hasattr(obj.data, "lens"):
            obj.data.lens = float(val)
            obj.data.keyframe_insert(data_path="lens", frame=frame)


def _apply_animations(
    animation_specs: list[dict[str, Any]],
    camera_anim: dict[str, Any] | None,
) -> None:
    for obj_anim in animation_specs:
        obj = bpy.data.objects.get(obj_anim["object_name"])
        if obj is None:
            continue
        for track in obj_anim.get("tracks", []):
            _apply_track_keyframes(obj, track)

    if camera_anim:
        cam_obj = bpy.data.objects.get(camera_anim.get("camera_name", "MainCamera"))
        if cam_obj is not None:
            loc_track = camera_anim.get("location_track")
            if loc_track:
                _apply_track_keyframes(cam_obj, loc_track)
            lens_track = camera_anim.get("lens_track")
            if lens_track:
                _apply_track_keyframes(cam_obj, lens_track)
            tracked_name = camera_anim.get("tracking_object_name")
            if tracked_name:
                target_obj = bpy.data.objects.get(tracked_name)
                if target_obj is not None:
                    constraint = cam_obj.constraints.new(type="TRACK_TO")
                    constraint.target = target_obj
                    constraint.track_axis = "TRACK_NEGATIVE_Z"
                    constraint.up_axis = "UP_Y"


def main() -> None:
    args = _parse_args()
    spec_path = Path(args.spec).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    _clear_scene()
    _configure_world(spec.get("world", {}))
    materials = _create_materials(spec.get("materials", []))
    _build_objects(spec.get("objects", []), materials)
    _build_lights(spec.get("lights", []))
    _build_camera(spec.get("camera", {}))
    _apply_animations(spec.get("animations", []), spec.get("camera_animation"))
    engine_used = _configure_render(spec.get("render", {}), output_dir)

    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.save_blend).resolve()))

    bpy.ops.render.render(animation=True)

    payload = {
        "engine_used": engine_used,
        "blender_version": bpy.app.version_string,
        "frame_start": bpy.context.scene.frame_start,
        "frame_end": bpy.context.scene.frame_end,
        "width": bpy.context.scene.render.resolution_x,
        "height": bpy.context.scene.render.resolution_y,
    }
    print(f"{RESULT_MARKER}{json.dumps(payload)}", flush=True)


if __name__ == "__main__":
    main()
