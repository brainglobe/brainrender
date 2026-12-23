from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

import brainrender
from brainrender.camera import get_camera
from brainrender.scene import Scene
from brainrender.video import Animation, VideoMaker


def test_video(tmp_path):
    s = Scene(title="BR")

    s.add_brain_region("TH")

    vm = VideoMaker(s, tmp_path, "test")
    savepath = vm.make_video(duration=1, fps=15, azimuth=3)

    assert savepath == str((tmp_path / "test.mp4").resolve())
    path = Path(savepath)
    assert path.exists()


def test_video_custom(tmp_path):
    def custom(scene, *args, **kwargs):
        return

    s = Scene(title="BR")

    s.add_brain_region("TH")

    vm = VideoMaker(s, tmp_path, "test", make_frame_func=custom)

    savepath = vm.make_video(duration=1, fps=15, azimuth=3)

    assert savepath == str((tmp_path / "test.mp4").resolve())
    path = Path(savepath)
    assert path.exists()


def test_animation(tmp_path):
    # Create a brainrender scene
    scene = Scene(title="brain regions", inset=False)

    # Add brain regions
    scene.add_brain_region("TH")

    anim = Animation(scene, tmp_path, "test")
    anim.add_keyframe(0, camera="top", zoom=1.3)
    anim.add_keyframe(1, camera="sagittal", zoom=2.1)
    anim.add_keyframe(2, camera="frontal", zoom=3)
    anim.add_keyframe(3, camera="frontal", zoom=2)
    anim.add_keyframe(3, camera="frontal", zoom=2)  # overwrite
    anim.add_keyframe(30, camera="frontal", zoom=2)  # too many

    savepath = anim.make_video(duration=3, fps=10)
    assert savepath == str((tmp_path / "test.mp4").resolve())
    path = Path(savepath)
    assert path.exists()


def test_compress(tmp_path):
    """Test that compress() builds correct absolute paths without os.chdir."""
    s = Scene(title="BR")
    vm = VideoMaker(s, tmp_path, "myvideo")

    # Create a fake uncompressed mp4 so Path.unlink() has something to remove
    fake_mp4 = tmp_path / "temp_video.mp4"
    fake_mp4.touch()

    with (
        patch("os.system") as mock_system,
        patch.object(vm.scene.plotter, "close", return_value=None),
    ):
        mock_system.return_value = 0
        vm.compress(str(tmp_path / "temp_video"))

    # os.system was called once with absolute paths
    assert mock_system.call_count == 1
    cmd = mock_system.call_args[0][0]

    expected_input = str((tmp_path / "temp_video.mp4").resolve())
    expected_output = str((tmp_path / "myvideo.mp4").resolve())

    assert expected_input in cmd, f"Input path missing from ffmpeg cmd: {cmd}"
    assert expected_output in cmd, (
        f"Output path missing from ffmpeg cmd: {cmd}"
    )
    # No bare filenames — must be absolute paths
    assert "myvideo.mp4" not in cmd.replace(expected_output, "")


@pytest.fixture
def no_video_output():
    """Skip writing frames and calling ffmpeg when making a video."""
    with (
        patch("brainrender.video.Video") as mock_video,
        patch.object(Animation, "generate_frames"),
    ):
        mock_video.return_value.close.return_value = (0, "")
        yield


def test_fix_camera_requires_animation(tmp_path):
    s = Scene(title="BR")
    vm = VideoMaker(s, tmp_path, "test")
    offscreen = brainrender.settings.OFFSCREEN

    with pytest.raises(ValueError, match="use an Animation"):
        vm.make_video(duration=1, fps=15, fix_camera=True)

    assert brainrender.settings.OFFSCREEN == offscreen


def test_animation_fix_camera(tmp_path, no_video_output):
    scene = Scene(title="BR", inset=False)
    anim = Animation(scene, tmp_path, "test")
    # copy the preset so the shared camera dict isn't modified
    anim.add_keyframe(0, camera=dict(get_camera("frontal")), zoom=1)

    anim.make_video(duration=1, fps=10, fix_camera=True)

    assert np.allclose(
        anim.keyframes[0]["camera"]["focal_point"],
        scene.root._mesh.center_of_mass(),
    )


def test_animation_fix_camera_without_camera(tmp_path, no_video_output):
    scene = Scene(title="BR", inset=False)
    anim = Animation(scene, tmp_path, "test")
    anim.add_keyframe(1, camera="frontal", zoom=1)  # frame 0 has no camera

    anim.make_video(duration=1, fps=10, fix_camera=True)

    assert anim.keyframes[0]["camera"] is None


def test_add_keyframe_with_duration(tmp_path):
    scene = Scene(title="BR", inset=False)
    anim = Animation(scene, tmp_path, "test")

    anim.add_keyframe(0, duration=0.003, camera="top", zoom=1.5)

    times = sorted(anim.keyframes)
    assert len(times) >= 3
    assert times[0] == 0
    assert anim.keyframes[0]["zoom"] == 1.5
    # only the keyframe at time 0 keeps the zoom
    assert all(anim.keyframes[t]["zoom"] is None for t in times[1:])
    assert all(anim.keyframes[t]["camera"] is not None for t in times)
