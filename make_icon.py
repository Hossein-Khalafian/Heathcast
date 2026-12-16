import struct
import subprocess
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
endings = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

found = []
for path in folder.iterdir():
    if not path.is_file():
        continue
    name = path.name.lower()
    if name.startswith("logo") and (path.suffix.lower() in endings or ".png" in name or ".jpg" in name):
        found.append(path)

print("---")
for path in sorted(folder.iterdir()):
    if path.is_file():
        print(path.name)
print("---")

if not found:
    print("NO PICTURE")
    sys.exit(1)

source = max(found, key=lambda path: path.stat().st_size)
print(source.name)

png_path = folder / "logo.png"
temp = folder / "_mark.png"

try:
    from PIL import Image
    image = Image.open(source).convert("RGBA")
    image.resize((256, 256)).save(temp)
except ImportError:
    safe = str(source).replace("'", "''")
    out = str(temp).replace("'", "''")
    command = (
        "Add-Type -AssemblyName System.Drawing; "
        f"$img = [System.Drawing.Image]::FromFile('{safe}'); "
        "$bmp = New-Object System.Drawing.Bitmap 256, 256; "
        "$g = [System.Drawing.Graphics]::FromImage($bmp); "
        "$g.Clear([System.Drawing.Color]::Transparent); "
        "$g.DrawImage($img, 0, 0, 256, 256); "
        "$g.Dispose(); $img.Dispose(); "
        f"$bmp.Save('{out}', [System.Drawing.Imaging.ImageFormat]::Png); "
        "$bmp.Dispose()"
    )
    subprocess.check_call(["powershell", "-NoProfile", "-Command", command])

png_bytes = temp.read_bytes()
if source.resolve() == png_path.resolve():
    temp.replace(png_path)
else:
    png_path.write_bytes(png_bytes)
    temp.unlink()

data = struct.pack("<HHH", 0, 1, 1)
data += struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png_bytes), 22)
data += png_bytes
(folder / "logo.ico").write_bytes(data)
print("logo.png")
print("logo.ico")