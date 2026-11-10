"""Render 3D próprio do estado de sim.py, sem modelos ou mapas externos."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont

from sim import CELL, RAYS, Simulation, center


BG = "#0b141d"
WHITE = "#edf3f4"
MUTED = "#95aab6"
TEAL = "#69f2cb"
GOLD = "#f5be79"


def font(size, bold=False, mono=False):
    paths = (["/System/Library/Fonts/Menlo.ttc"] if mono else
             ["/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else
              "/System/Library/Fonts/Supplemental/Arial.ttf"])
    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


class Renderer:
    def __init__(self, size=1080):
        self.size = size
        self.fonts = {"small": font(21), "mono": font(21, mono=True),
                      "title": font(62, bold=True), "value": font(40, bold=True),
                      "label": font(18), "body": font(25)}
        self.azimuth, self.elevation = -1.05, 0.78
        self.cloud = set()
        self.trail = []
        self.trail_pixels = []

    def observe(self, scan):
        """Acumula os retornos do scan na nuvem de pontos exibida."""
        for x, y, hit, _ in scan:
            if hit:
                self.cloud.add((round(x / 0.05), round(y / 0.05)))

    def project(self, point):
        x, y, z = point
        x, y = x - 4, y - 3
        ca, sa = math.cos(self.azimuth), math.sin(self.azimuth)
        ce, se = math.cos(self.elevation), math.sin(self.elevation)
        horizontal = ca * x + sa * y
        return (2 * (540 + 78 * (-sa * x + ca * y)),
                2 * (520 - 78 * (-se * horizontal + ce * z)),
                ce * horizontal + se * z)

    def frame(self, sim, scan, progress, speedup):
        image = Image.new("RGB", (2160, 2160), BG)
        draw = ImageDraw.Draw(image)

        def polygon(points, fill, outline=None):
            draw.polygon([self.project(p)[:2] for p in points], fill=fill, outline=outline)

        polygon([(0, 0, -0.1), (8, 0, -0.1), (8, 6, -0.1), (0, 6, -0.1)],
                "#192b37", "#365160")
        for i in range(17):
            draw.line([self.project((i / 2, y, 0))[:2] for y in (0, 6)], fill="#233b48", width=2)
        for i in range(13):
            draw.line([self.project((x, i / 2, 0))[:2] for x in (0, 8)], fill="#233b48", width=2)

        for cell in sorted(sim.cleaned):
            x, y = center(cell)
            h = CELL * 0.47
            polygon([(x - h, y - h, 0.003), (x + h, y - h, 0.003),
                     (x + h, y + h, 0.003), (x - h, y + h, 0.003)], "#22574f")
        # shortcut: ordenação de faces, usar z-buffer se a cena ganhar malhas complexas.
        primitives = []

        def face(points, color):
            projected = [self.project(p) for p in points]
            primitives.append((sum(p[2] for p in projected) / len(points),
                               "face", [p[:2] for p in projected], color))

        def line(a, b, color):
            pa, pb = self.project(a), self.project(b)
            primitives.append(((pa[2] + pb[2]) / 2, "line", [pa[:2], pb[:2]], color))

        def box(left, bottom, right, top, height, colors):
            floor = [(left, bottom, 0), (right, bottom, 0),
                     (right, top, 0), (left, top, 0)]
            roof = [(x, y, height) for x, y, _ in floor]
            for i in range(4):
                j = (i + 1) % 4
                face([floor[i], floor[j], roof[j], roof[i]], colors[i % 2])
            face(roof, colors[2])

        box(-0.06, 0, 0, 6.06, 0.52, ("#3b5260", "#304651", "#6b8791"))
        box(0, 6, 8, 6.06, 0.52, ("#3b5260", "#304651", "#6b8791"))
        box(8, 0, 8.06, 6, 0.10, ("#3b5260", "#304651", "#6b8791"))
        box(0, -0.06, 8, 0, 0.10, ("#3b5260", "#304651", "#6b8791"))
        for rect, height in zip(sim.world.obstacles, (0.64, 0.74, 0.42)):
            box(*rect, height, ("#4a6170", "#36505d", "#7e949e"))

        self.observe(scan)
        for index, (x, y, hit, _) in enumerate(scan):
            if index % 3:
                continue
            for step in range(12):
                a, b = step / 12, (step + 1) / 12
                line((sim.x + (x - sim.x) * a, sim.y + (y - sim.y) * a, 0.29),
                     (sim.x + (x - sim.x) * b, sim.y + (y - sim.y) * b, 0.29),
                     "#2f8779" if hit else "#234f54")
        for qx, qy in sorted(self.cloud):
            p = self.project((qx * 0.05, qy * 0.05, 0.295))
            primitives.append((p[2], "point", p[:2], TEAL))

        def cylinder(radius, z0, z1, top_color, side_color):
            ring = [(sim.x + radius * math.cos(i * math.tau / 32),
                     sim.y + radius * math.sin(i * math.tau / 32)) for i in range(32)]
            for i in range(32):
                a, b = ring[i], ring[(i + 1) % 32]
                face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], side_color)
            face([(*p, z1) for p in ring], top_color)

        robot_start = len(primitives)
        cylinder(0.22, 0.035, 0.18, "#eef1eb", "#8da6ac")
        cylinder(0.085, 0.18, 0.29, "#69f2cb", "#2d6c64")
        front = (sim.x + 0.16 * math.cos(sim.heading), sim.y + 0.16 * math.sin(sim.heading), 0.19)
        line((sim.x + 0.1 * math.cos(sim.heading), sim.y + 0.1 * math.sin(sim.heading), 0.19),
             front, "#233e47")
        robot = primitives[robot_start:]
        del primitives[robot_start:]

        for _, kind, points, color in sorted(primitives, key=lambda p: p[0]):
            if kind == "face":
                draw.polygon(points, fill=color)
            elif kind == "line":
                draw.line(points, fill=color, width=2)
            else:
                x, y = points
                draw.ellipse((x - 3.4, y - 3.4, x + 3.4, y + 3.4), fill=color)

        # Trajetória = posições reais de sim.path, desenhada sobre a cena para não sumir
        # atrás de raios e obstáculos. O robô é redesenhado por cima depois.
        self.trail = list(sim.path)
        self.trail_pixels = [self.project((x, y, 0.012))[:2] for x, y in self.trail]
        if len(self.trail_pixels) > 1:
            # Discos em cada posição: PIL serrilha polilinhas largas de segmentos curtos.
            for radius, color in ((11, BG), (5.5, GOLD)):
                draw.line(self.trail_pixels, fill=color, width=int(2 * radius))
                for x, y in self.trail_pixels:
                    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
        robot.sort(key=lambda p: p[0])
        for _, kind, points, color in robot:
            if kind == "face":
                draw.polygon(points, fill=color)
            else:
                draw.line(points, fill=color, width=2)
        markers = [(self.trail_pixels[0], "INÍCIO", "#7ee787")]
        if sim.done:
            markers.append((self.trail_pixels[-1], "FIM", "#ff7b72"))
        for (x, y), _, color in markers:
            draw.ellipse((x - 20, y - 20, x + 20, y + 20), fill=color, outline="#0b141d", width=6)

        image = image.resize((1080, 1080), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(image)
        for (x, y), label, color in markers:
            draw.text((x / 2, y / 2 - 16), label, font=self.fonts["label"], fill=color,
                      anchor="mb", stroke_width=3, stroke_fill=BG)
        draw.text((58, 44), "ROBÓTICA  /  LiDAR", font=self.fonts["small"], fill=TEAL)
        draw.rounded_rectangle((798, 38, 1022, 74), radius=18, fill="#1a3037")
        draw.text((815, 45), "SIMULAÇÃO PRÓPRIA", font=self.fonts["label"], fill=TEAL)
        draw.text((54, 100), "O que o robô enxerga.", font=self.fonts["title"], fill=WHITE)
        draw.text((58, 180), "Medir o ambiente. Desviar. Continuar limpando.",
                  font=self.fonts["body"], fill=MUTED)
        draw.text((58, 790), "● retornos LiDAR", font=self.fonts["small"], fill=TEAL)
        draw.text((300, 790), "― trajetória real", font=self.fonts["small"], fill=GOLD)
        draw.text((520, 790), "■ área varrida", font=self.fonts["small"], fill="#6bbaa5")
        draw.text((800, 790), f"t {sim.time:05.1f} s", font=self.fonts["mono"], fill=MUTED)
        draw.line((58, 837, 1022, 837), fill="#2d414d", width=1)
        coverage = sim.summary()["coverage_percent"]
        values = [(58, f"{coverage:.0f}%", "PISO VARRIDO"),
                  (330, f"{sim.distance:.1f} m", "DISTÂNCIA"),
                  (600, f"{len(self.cloud)}", "PONTOS ÚNICOS*"),
                  (870, str(RAYS), "RAIOS / SCAN")]
        for x, value, label in values:
            draw.text((x, 857), value, font=self.fonts["value"], fill=WHITE)
            draw.text((x, 911), label, font=self.fonts["label"], fill=MUTED)
        draw.text((58, 961), f"LiDAR planar em cena 3D  ·  mapa conhecido  ·  reprodução {speedup:g}×",
                  font=self.fonts["small"], fill=MUTED)
        draw.text((58, 998), "* Retornos acumulados em células de 5 cm. Sem SLAM ou física de contato.",
                  font=self.fonts["label"], fill="#839aa8")
        draw.rectangle((58, 1045, 1022, 1048), fill="#2d414d")
        draw.rectangle((58, 1045, 58 + 964 * progress, 1048), fill=TEAL)
        return image if self.size == 1080 else image.resize((self.size, self.size), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("docs/lidar-3d.mp4"))
    parser.add_argument("--seconds", type=int, default=24)
    parser.add_argument("--sim-seconds", type=int, default=180)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--size", type=int, default=1080)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 60 or not 1 <= args.sim_seconds <= 600:
        parser.error("Duração deve ser 1..60 s; tempo simulado, 1..600 s.")
    if not 1 <= args.fps <= 60 or not 360 <= args.size <= 2160 or args.size % 2:
        parser.error("FPS deve ser 1..60; resolução deve ser par, entre 360 e 2160.")
    expected_suffix = ".png" if args.preview else ".mp4"
    if args.output.suffix.lower() != expected_suffix:
        parser.error(f"Use saída {expected_suffix}.")
    if args.output.exists() or args.output.with_suffix(".json").exists():
        parser.error("Saída já existe. Escolha outro nome para preservar o arquivo.")
    if not args.preview and not shutil.which("ffmpeg"):
        parser.error("ffmpeg não encontrado no PATH.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sim, renderer = Simulation(), Renderer(args.size)
    speedup = args.sim_seconds / args.seconds
    if args.preview:
        # Quadro final: percurso completo, do início ao fim.
        # Mesma cadência de scans do vídeo, para a nuvem acumulada ser equivalente.
        while not sim.done and sim.time < args.sim_seconds:
            renderer.observe(sim.scan())
            sim.advance(speedup / args.fps)
        renderer.frame(sim, sim.scan(), 1, speedup).save(args.output)
        return
    temporary = args.output.with_suffix(".partial.mp4")
    if temporary.exists():
        parser.error("Arquivo parcial já existe. Escolha outro nome de saída.")
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-f", "rawvideo",
               "-pixel_format", "rgb24", "-video_size", f"{args.size}x{args.size}",
               "-framerate", str(args.fps), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "medium", "-crf", "21", "-maxrate", "2400k",
               "-bufsize", "4800k", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
               str(temporary)]
    telemetry = []
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        for index in range(args.seconds * args.fps):
            scan = sim.scan()
            telemetry.append({"frame": index, "t": round(sim.time, 6),
                              "pose": [sim.x, sim.y, sim.heading],
                              "ranges": [round(p[3], 6) for p in scan],
                              "cleaned_cells": len(sim.cleaned)})
            frame = renderer.frame(sim, scan, index / max(1, args.seconds * args.fps - 1), speedup)
            process.stdin.write(frame.tobytes())
            sim.advance(speedup / args.fps)
            if index % args.fps == 0:
                print(f"Render: {index // args.fps + 1}/{args.seconds} s", flush=True)
        process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError("FFmpeg não concluiu a exportação.")
        hashes = {p: hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()
                  for p in ("sim.py", "render.py")}
        metadata = {"type": "independent_planar_lidar_3d_visualization", "fps": args.fps,
                    "size": args.size, "video_seconds": args.seconds, "speedup": speedup,
                    "source_sha256": hashes, "summary_after_last_frame": sim.summary(),
                    "frames": telemetry}
        args.output.with_suffix(".json").write_text(json.dumps(metadata, separators=(",", ":")) + "\n")
        temporary.rename(args.output)
        print(json.dumps(sim.summary(), indent=2))
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait()
        if temporary.exists():
            temporary.unlink()


if __name__ == "__main__":
    main()
