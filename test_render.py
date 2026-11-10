import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from render import Renderer
from sim import Simulation


class RenderTests(unittest.TestCase):
    @unittest.skipUnless(Path(__file__).with_name("docs").joinpath("lidar-3d.json").exists(),
                         "Demo ainda não exportada")
    def test_exported_telemetry_matches_simulation(self):
        root = Path(__file__).parent
        data = json.loads((root / "docs/lidar-3d.json").read_text())
        for name, digest in data["source_sha256"].items():
            self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), digest)
        sim = Simulation()
        self.assertEqual(len(data["frames"]), data["video_seconds"] * data["fps"])
        for index, frame in enumerate(data["frames"]):
            self.assertEqual(frame["frame"], index)
            self.assertAlmostEqual(frame["t"], sim.time, places=5)
            self.assertEqual(frame["pose"], [sim.x, sim.y, sim.heading])
            self.assertEqual(frame["ranges"], [round(p[3], 6) for p in sim.scan()])
            self.assertEqual(frame["cleaned_cells"], len(sim.cleaned))
            self.assertTrue(sim.world.free(sim.x, sim.y))
            sim.advance(data["speedup"] / data["fps"])
        self.assertEqual(data["summary_after_last_frame"], sim.summary())

    def test_render_preserves_state_and_shows_real_hits(self):
        sim = Simulation()
        sim.advance(10)
        before = sim.summary()
        renderer = Renderer(360)
        scan = sim.scan()
        frame = renderer.frame(sim, scan, 0.5, 1)
        self.assertEqual(sim.summary(), before)
        self.assertEqual(frame.size, (360, 360))
        expected = {(round(x / 0.05), round(y / 0.05)) for x, y, hit, _ in scan if hit}
        self.assertEqual(renderer.cloud, expected)
        self.assertGreater(len(frame.getcolors(360 * 360)), 100)

    def test_trail_is_exactly_the_robot_path(self):
        sim, renderer = Simulation(), Renderer(1080)
        poses = []
        for _ in range(6):
            poses.append((sim.x, sim.y))
            frame = renderer.frame(sim, sim.scan(), 0.5, 1)
            self.assertEqual(renderer.trail, sim.path)
            self.assertEqual(renderer.trail[-1], (sim.x, sim.y))
            self.assertEqual(renderer.trail_pixels,
                             [renderer.project((x, y, 0.012))[:2] for x, y in sim.path])
            sim.advance(8)
        # Toda pose usada nos quadros aparece, em ordem, na linha desenhada.
        indices = [renderer.trail.index(p) for p in poses]
        self.assertEqual(indices, sorted(indices))
        # A linha dourada está de fato nos pixels das posições, longe do robô e do marcador.
        robot = renderer.project((sim.x, sim.y, 0))[:2]
        start = renderer.trail_pixels[0]
        samples = [p for p in renderer.trail_pixels[::40]
                   if math.dist(p, robot) > 120 and math.dist(p, start) > 60]
        gold = sum(max(abs(a - b) for a, b in zip(frame.getpixel((x / 2, y / 2)), (245, 190, 121))) < 40
                   for x, y in samples)
        self.assertGreater(len(samples), 20)
        self.assertGreater(gold / len(samples), 0.95)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requer FFmpeg")
    def test_one_frame_export_and_no_overwrite(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            output = Path(folder) / "smoke.mp4"
            command = [sys.executable, str(Path(__file__).with_name("render.py")),
                       "--seconds", "1", "--sim-seconds", "1", "--fps", "1",
                       "--size", "360", "--output", str(output)]
            subprocess.run(command, check=True, capture_output=True)
            metadata = json.loads(output.with_suffix(".json").read_text())
            self.assertEqual(len(metadata["frames"]), 1)
            self.assertEqual(len(metadata["frames"][0]["ranges"]), 120)
            probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                    "stream=width,height,nb_frames", "-of", "json", str(output)],
                                   check=True, capture_output=True, text=True)
            stream = json.loads(probe.stdout)["streams"][0]
            self.assertEqual((stream["width"], stream["height"], stream["nb_frames"]), (360, 360, "1"))
            original = output.read_bytes()
            refused = subprocess.run(command, capture_output=True)
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(output.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
