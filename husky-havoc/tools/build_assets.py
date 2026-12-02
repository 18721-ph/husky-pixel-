"""Repeatable slicing, chroma-key cleanup and preview export; no invented animation poses.

Uses Pillow as requested by the product specification's asset-processing pipeline.
Source artwork is preserved. RGBA alpha is retained for movement; green sources keyed.
"""
import json
import math
import struct
import wave
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
OUTPUT = ASSETS / "frames"
PREVIEW = ROOT / "validation"
GROUPS = [
    ("movement-refined.png", ["idle", "walk", "trot", "sprint", "turn"], False),
    ("poses-green.png", ["jump", "fall", "land", "sit", "sleep"], True),
    ("stunts.png", ["stretch", "yawn", "chase", "backflip", "hang"], True),
    ("extras.png", ["climb", "expressions", "peek"], True),
]
LOOPS = {"idle", "walk", "trot", "sprint", "fall", "sleep", "hang", "climb"}
DURATIONS = {"idle": 160, "walk": 100, "trot": 83, "sprint": 67, "turn": 100,
             "jump": 83, "fall": 100, "land": 83, "sit": 100, "sleep": 240,
             "stretch": 150, "yawn": 180, "chase": 110, "backflip": 160, "hang": 150,
             "climb": 120, "expressions": 250, "peek": 150}


def clean(image, green):
    image = image.convert("RGBA")
    pixels = []
    for r, g, b, a in image.getdata():
        if green:
            if g > r * 1.25 and g > b * 1.25 and g > 70:
                a = 0
            else:
                a = 255
                # Neutralize only green spill, retaining blue eyes and pink mouths.
                if g > max(r, b) + 12:
                    g = max(r, b)
        elif a < 24:
            a = 0
        pixels.append((r, g, b, a))
    image.putdata(pixels)
    # Keep the connected character, removing source specks and adjacent-row fragments.
    alpha = image.getchannel("A")
    width, height = image.size
    occupied = {(i % width, i // width) for i, value in enumerate(alpha.getdata()) if value > 24}
    largest = set()
    while occupied:
        seed = occupied.pop(); component = {seed}; pending = [seed]
        while pending:
            x, y = pending.pop()
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                point = x + dx, y + dy
                if point in occupied:
                    occupied.remove(point); component.add(point); pending.append(point)
        if len(component) > len(largest): largest = component
    image.putalpha(Image.new("L", image.size))
    alpha = Image.new("L", image.size)
    alpha.putdata([pixels[y * width + x][3] if (x, y) in largest else 0
                   for y in range(height) for x in range(width)])
    image.putalpha(alpha)
    return image


def export():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(exist_ok=True)
    manifest = {"schema_version": 1, "coordinate_space": 256, "animations": {}}
    all_first = []
    for filename, names, green in GROUPS:
        sheet = Image.open(ASSETS / "source" / filename)
        cells = []
        row_edges = [round(i * sheet.height / len(names)) for i in range(len(names) + 1)]
        if filename == "stunts.png":
            row_edges = [round(y * sheet.height / 1254) for y in (0, 260, 490, 720, 960, 1254)]
        for row, name in enumerate(names):
            row_cells = []
            for col in range(6):
                box = (round(col * sheet.width / 6), row_edges[row],
                       round((col + 1) * sheet.width / 6), row_edges[row + 1])
                cell = clean(sheet.crop(box), green)
                bounds = cell.getchannel("A").getbbox()
                if bounds is None:
                    raise ValueError(f"Empty frame {name}/{col}")
                row_cells.append(cell.crop(bounds))
            cells.append(row_cells)
        # Uniform scale per source, never resize each pose to the same bounding box.
        for name, row in zip(names, cells):
            max_dimension = max(max(cell.size) for cell in row)
            scale = (190 if name in ("yawn", "expressions", "sleep") else 220) / max_dimension
            frames, previews = [], []
            contact = Image.new("RGB", (6 * 256, 284), "#203246")
            for index, cell in enumerate(row):
                size = (max(1, round(cell.width * scale)), max(1, round(cell.height * scale)))
                sprite = cell.resize(size, Image.Resampling.NEAREST)
                frame = Image.new("RGBA", (256, 256))
                x, y = (256 - size[0]) // 2, 232 - size[1]
                if name == "backflip" and index in (2, 3, 4):
                    y = (256 - size[1]) // 2
                if name == "hang":
                    y = 16
                frame.alpha_composite(sprite, (x, y))
                path = f"frames/{name}-{index:02}.png"
                if name == "backflip":
                    frame.resize((384, 384), Image.Resampling.NEAREST).save(ASSETS / path)
                else:
                    frame.save(ASSETS / path)
                events = ["takeoff"] if name in ("jump", "backflip") and index == 2 else []
                frames.append({"path": path, "duration_ms": DURATIONS[name], "anchor": [128, 70 if name == "hang" else 232],
                               "bounds": [20, 16, 236, 232], "events": events})
                tile = Image.new("RGBA", (256, 256), "#203246"); tile.alpha_composite(frame)
                contact.paste(tile.convert("RGB"), (index * 256, 28))
                preview = Image.new("RGBA", (128, 128), "#203246")
                preview.alpha_composite(frame.resize((128, 128), Image.Resampling.NEAREST))
                previews.append(preview.convert("RGB"))
            ImageDraw.Draw(contact).text((12, 8), name.upper() + " · six distinct generated key poses", fill="#b2e9ff")
            contact.save(PREVIEW / f"{name}-contact.png")
            previews[0].save(PREVIEW / f"{name}.gif", save_all=True, append_images=previews[1:],
                             duration=DURATIONS[name], loop=0)
            all_first.append((name, previews[0]))
            manifest["animations"][name] = {"loop": name in LOOPS,
                "interruptible": name in LOOPS or name in ("sit", "expressions", "peek"),
                "recovery": "idle", "transitions": ["finished", "land", "surface_changed"], "frames": frames}
    (ASSETS / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    desktop = Image.new("RGB", (6 * 160, 3 * 160), "#101b29")
    draw = ImageDraw.Draw(desktop)
    for i, (name, frame) in enumerate(all_first):
        x, y = i % 6 * 160, i // 6 * 160
        desktop.paste(frame, (x + 16, y + 20)); draw.text((x + 16, y + 4), name, fill="#b2e9ff")
    desktop.save(PREVIEW / "desktop-scale.png")
    icon = Image.open(ASSETS / "frames" / "idle-00.png")
    icon.save(ASSETS / "icon.png")
    icon.save(ASSETS / "icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (128, 128), (256, 256)])
    (ASSETS / "sounds").mkdir(exist_ok=True)
    for name, frequency in (("pet", 660), ("land", 180)):
        with wave.open(str(ASSETS / "sounds" / f"{name}.wav"), "wb") as output:
            output.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
            output.writeframes(b"".join(struct.pack("<h", int(2000 * math.sin(2 * math.pi * frequency * i / 22050) *
                (1 - i / 2205) ** 2)) for i in range(2205)))
    print(f"Exported {len(manifest['animations'])} clips, 108 frames; contact sheets and GIFs in validation/")


if __name__ == "__main__":
    export()
