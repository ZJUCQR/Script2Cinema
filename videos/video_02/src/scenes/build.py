import bpy
from math import pi
from src.config import FPS, COUNT, SIZE
from src.core.world import assemble
from src.core.timeline import pose


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = SIZE
    r.resolution_percentage = 100
    r.fps = FPS
    r.use_persistent_data = True
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 12
    scene.frame_end = COUNT
    c = scene.cycles
    c.samples = 40
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.035
    c.adaptive_min_samples = 12
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_use_gpu = True
    c.max_bounces = 5
    c.diffuse_bounces = 2
    c.volume_bounces = 1
    c.sample_clamp_indirect = 8
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    animate = assemble(scene)
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.dof.use_dof = True
    camera.data.dof.aperture_fstop = 2.8

    def sample(frame):
        scene.frame_set(frame)
        t = (frame - 1) / FPS
        pos, lens, yaw, pitch, focus = pose(t)
        camera.location = pos
        camera.rotation_euler = (pi / 2 + pitch, 0, -yaw)
        camera.data.lens = lens
        camera.data.dof.focus_distance = focus
        animate(t)

    return scene, sample
