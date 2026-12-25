"""Build a single-screen cyan layout for the Holley 7" Digital Dash: background JPG,
Digital_Dash.conf and a restore .tgz you can load back onto the dash.

Usage: python build_cyan.py <your_dash_backup.tgz> <out_dir> [--font Inter-Bold.otf]

Make a backup of your own dash first and pass that .tgz in. Brightness settings and the
[Sensors] block (your dash's own calibration) are copied from it; nothing else is changed.
Needs Pillow (pip install pillow) and a bold TTF/OTF font. The layout was drawn with Inter Bold
(https://rsms.me/inter/, SIL Open Font License); pass --font or set HOLLEY_FONT to its path.
"""
import argparse, sys, os, io, re, tarfile, time
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser(description='Build the cyan single-screen Holley dash layout.')
ap.add_argument('backup', help="your dash's own backup .tgz")
ap.add_argument('out_dir')
ap.add_argument('--font', default=os.environ.get('HOLLEY_FONT'), help='path to a bold .ttf/.otf (default: $HOLLEY_FONT)')
args = ap.parse_args()
SRC, OUT = args.backup, args.out_dir
FONT = args.font
if not FONT or not os.path.isfile(FONT):
    sys.exit('Font not found. Pass --font path/to/Inter-Bold.otf or set HOLLEY_FONT.')
os.makedirs(OUT, exist_ok=True)
IMG_NAME = 'CyanStreet.jpg'

def argb(a, rgb):
    return (a << 24) | rgb

CYAN = 0x4FE0E8; WHITE = 0xFFFFFF; YEL = 0xFFCC00; RED = 0xFF3B30; GRN = 0x00C000
C_WHITE = argb(255, WHITE); C_YEL = argb(255, YEL); C_RED = argb(255, RED); C_CYAN = argb(255, CYAN)

# ---------- layout geometry (800x480) ----------
TILE_W, TILE_H = 210, 104
LX, RX = 12, 578
ROWS = [84, 196, 308]
TILES = [  # (x, y, label, channel, precision, min, max, thresholds)
    (LX, ROWS[0], 'BOOST', 100, 1, -15, 30, dict(maxN=12, maxC=13)),
    (LX, ROWS[1], 'AFR', 7, 1, 8, 20, None),
    (LX, ROWS[2], 'BATT', 36, 1, 8, 18, dict(minC=11.5, minN=12.2, maxN=15.0, maxC=15.5)),
    (RX, ROWS[0], 'COOLANT', 34, 0, 0, 260, dict(maxN=215, maxC=225)),
    (RX, ROWS[1], 'OIL', 37, 0, 0, 120, dict(minC=10, minN=20)),
    (RX, ROWS[2], 'E85 %', 254, 0, 0, 100, None),
]
GEAR_BOX = (355, 346, 90, 84)

# ---------- background image ----------
def background(path):
    im = Image.new('RGB', (800, 480), (0, 0, 0))
    d = ImageDraw.Draw(im)
    f_lab = ImageFont.truetype(FONT, 20)
    f_small = ImageFont.truetype(FONT, 18)
    cyan = (0x4F, 0xE0, 0xE8); fill = (0x04, 0x25, 0x2B)
    for x, y, lab, *_ in TILES:
        d.rounded_rectangle([x, y, x + TILE_W, y + TILE_H], radius=10, fill=fill, outline=cyan, width=3)
        d.text((x + TILE_W / 2, y + 20), lab, font=f_lab, fill=cyan, anchor='mm')
    d.text((400, 258), 'MPH', font=f_small, fill=cyan, anchor='mm')
    d.text((400, 334), 'RPM', font=f_small, fill=cyan, anchor='mm')
    gx, gy, gw, gh = GEAR_BOX
    d.rounded_rectangle([gx, gy, gx + gw, gy + gh], radius=10, fill=(0x06, 0x17, 0x1B), outline=(0x2A, 0x70, 0x74), width=2)
    d.text((452, 459), 'MAT', font=f_small, fill=cyan, anchor='rm')
    im.save(path, 'JPEG', quality=92, progressive=False, optimize=False)

# ---------- config items ----------
KEY_ORDER = ['label', 'fontSize', 'pos', 'size', 'units', 'precision', 'minValue', 'maxValue', 'scalingDivisor',
             'minCaution', 'maxCaution', 'minNormal', 'maxNormal', 'minThresholdEnabled', 'maxThresholdEnabled',
             'minPeakEnabled', 'maxPeakEnabled', 'numericIndicatorEnabled', 'peakReductionEnabled', 'channel',
             'foreground', 'background', 'startAngle', 'endAngle', 'steps', 'crown', 'rpmModeEnabled', 'gaugeType',
             'displayUnits', 'displayLabel', 'isLED', 'valueMult2', 'valueMult', 'valueMultB', 'scaleValues',
             'orientation', 'updateRate', 'c0', 'c1', 'c2', 'c3', 'c4', 'wfr', 'av']

def b(v): return 'true' if v else 'false'
def num(v):
    return str(int(v)) if float(v).is_integer() else str(v)

def item(**k):
    base = dict(label='', fontSize=15, units='', precision=0, minValue=0, maxValue=100, scalingDivisor=1,
                minCaution=0, maxCaution=100, minNormal=0, maxNormal=100, minThresholdEnabled=False,
                maxThresholdEnabled=False, minPeakEnabled=False, maxPeakEnabled=False, numericIndicatorEnabled=True,
                peakReductionEnabled=False, foreground=C_WHITE, background=0, startAngle=-120, endAngle=120, steps=3,
                crown=True, rpmModeEnabled=False, displayUnits=False, displayLabel=False, isLED=False, valueMult2=0,
                valueMult=1, valueMultB=0, scaleValues=True, orientation=False, updateRate=6,
                c0=C_RED, c1=C_YEL, c2=C_WHITE, c3=C_YEL, c4=C_RED, wfr=0, av=0)
    base.update(k)
    x, y = base.pop('xy'); w, h = base.pop('wh')
    base['pos'] = f'"({x},{y})"'; base['size'] = f'"({w},{h})"'
    out = {}
    for key in KEY_ORDER:
        v = base[key]
        if isinstance(v, bool): v = b(v)
        elif isinstance(v, float): v = num(v)
        out[key] = str(v)
    return out

def tile_item(x, y, lab, ch, prec, lo, hi, thr):
    t = thr or {}
    return item(label=lab, xy=(x + 34, y + 34), wh=(TILE_W - 16, TILE_H - 40), channel=ch, precision=prec,
                minValue=lo, maxValue=hi,
                minCaution=t.get('minC', lo), minNormal=t.get('minN', lo),
                maxNormal=t.get('maxN', hi), maxCaution=t.get('maxC', hi),
                minThresholdEnabled='minC' in t, maxThresholdEnabled='maxC' in t, gaugeType=2)

items = []
# 1. RPM shift bar across the top (type 6, as Holley's own Layout_ RPM bar). Cyan to 6,000, yellow to 6,500, red above.
items.append(item(label='Engine RPM', fontSize=20, xy=(20, 6), wh=(760, 86), units='rpm', minValue=0, maxValue=7000,
                  scalingDivisor=1000, minCaution=0, maxCaution=6500, minNormal=0, maxNormal=6000,
                  maxThresholdEnabled=True, channel=1, startAngle=-205, endAngle=45, steps=14, gaugeType=6,
                  displayUnits=False, c0=C_CYAN, c1=C_CYAN, c2=C_CYAN, c3=C_YEL, c4=argb(255, 0xFF0000)))
# 2-7. six tiles
for t in TILES:
    items.append(tile_item(*t))
# 8. MPH big centre
items.append(item(label='MPH', xy=(220, 96), wh=(300, 148), channel=146, minValue=0, maxValue=200, maxNormal=200,
                  maxCaution=200, gaugeType=2))
# 9. RPM number under MPH (shows the threshold colours too)
items.append(item(label='RPM', xy=(300, 270), wh=(200, 54), channel=1, minValue=0, maxValue=8000, maxNormal=6000,
                  maxCaution=6500, maxThresholdEnabled=True, gaugeType=2))
# 10. Gear under RPM (type 7 gear readout)
gx, gy, gw, gh = GEAR_BOX
items.append(item(label='Gear', fontSize=20, xy=(gx + 8, gy + 2), wh=(gw - 16, gh - 4), channel=145, minValue=0,
                  maxValue=6, minCaution=0, maxCaution=10, minNormal=0, maxNormal=10, gaugeType=7,
                  minPeakEnabled=True, maxPeakEnabled=True, steps=5, c2=C_WHITE))
# 11-13. lamps, one font size
for x, lab, ch in [(14, 'FAN 1', 294), (104, 'FAN 2', 295), (194, 'FP2', 43)]:
    items.append(item(label=lab, units=lab, xy=(x, 424), wh=(80, 46), channel=ch, minValue=0, maxValue=1,
                      minCaution=0, maxCaution=1, minNormal=0, maxNormal=1, maxThresholdEnabled=True,
                      foreground=argb(255, 0x00A000), background=argb(128, 0), steps=1, gaugeType=5,
                      displayLabel=True, c3=argb(255, 0x00A000), c4=argb(255, 0x00A000)))
# 14. MAT small, deg F
items.append(item(label='MAT', units='\\xb0\\x46', xy=(458, 440), wh=(110, 38), channel=33, minValue=-40, maxValue=999,
                  minCaution=-40, minNormal=-40, maxNormal=140, maxCaution=160, maxThresholdEnabled=True,
                  displayUnits=True, gaugeType=2))

# ---------- write conf ----------
CONF = 'home/root/.config/Holley/Digital_Dash.conf'
orig_tar = tarfile.open(SRC, 'r:gz')
orig_conf = orig_tar.extractfile(CONF).read().decode('latin-1')
defaults = dict(re.findall(r'^(brightness|auto-brightness|sa)=(.*)$', orig_conf.split('[Layout0]')[0], re.M))
sensors = re.search(r'^\[Sensors\]\n(.*?)\n\n', orig_conf + '\n\n', re.S | re.M)

lines = ['[Defaults]', f"brightness={defaults.get('brightness', '11')}",
         f"auto-brightness={defaults.get('auto-brightness', 'false')}", 'Screen=0', 'numScreens=1',
         f"sa={defaults.get('sa', 'false')}", '', '[Layout0]', f'Background=/internal/images/{IMG_NAME}',
         f'analogMeters\\size={len(items)}', 'labels\\size=0', 'outputs\\size=0', 'v=5']
for i, it in enumerate(items, 1):
    for k, v in it.items():
        lines.append(f'analogMeters\\{i}\\{k}={v}')
lines.append('')
if sensors:
    lines += ['[Sensors]', sensors.group(1).strip(), '']
conf = '\n'.join(lines) + '\n'
open(os.path.join(OUT, 'Digital_Dash.conf'), 'w', encoding='latin-1', newline='\n').write(conf)

bg_path = os.path.join(OUT, IMG_NAME)
background(bg_path)

# ---------- restore tgz: original members, conf replaced, image added ----------
tgz = os.path.join(OUT, 'Dash_Config_cyan.tgz')
now = int(time.time())
with tarfile.open(tgz, 'w:gz', format=tarfile.GNU_FORMAT) as out:
    for m in orig_tar.getmembers():
        if m.name == CONF:
            data = conf.encode('latin-1'); m2 = tarfile.TarInfo(m.name)
            m2.size = len(data); m2.mode = m.mode; m2.uid = m.uid; m2.gid = m.gid
            m2.uname = m.uname; m2.gname = m.gname; m2.mtime = now
            out.addfile(m2, io.BytesIO(data))
            continue
        if m.name == 'internal/images/' + IMG_NAME:
            continue  # replaced below
        out.addfile(m, orig_tar.extractfile(m) if m.isfile() else None)
    img = open(bg_path, 'rb').read(); ti = tarfile.TarInfo('internal/images/' + IMG_NAME)
    ti.size = len(img); ti.mode = 0o644; ti.uname = ti.gname = 'root'; ti.mtime = now
    out.addfile(ti, io.BytesIO(img))
print('items', len(items), 'conf lines', len(lines), 'tgz', os.path.getsize(tgz))
