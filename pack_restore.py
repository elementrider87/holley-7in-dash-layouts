"""Pack restore file: original backup members, Digital_Dash.conf replaced, every .jpg in the folder added to internal/images.
Stdlib only. Usage: python pack_restore.py <your_dash_backup.tgz> <layout_folder> <out.tgz>"""
import sys, os, io, tarfile, time
src, folder, dst = sys.argv[1], sys.argv[2], sys.argv[3]
CONF = 'home/root/.config/Holley/Digital_Dash.conf'
conf = open(os.path.join(folder, 'Digital_Dash.conf'), 'rb').read()
imgs = {f: open(os.path.join(folder, f), 'rb').read() for f in sorted(os.listdir(folder)) if f.lower().endswith('.jpg')}
now = int(time.time())
with tarfile.open(src, 'r:gz') as t, tarfile.open(dst, 'w:gz', format=tarfile.GNU_FORMAT) as out:
    for m in t.getmembers():
        if m.name == CONF:
            m2 = tarfile.TarInfo(m.name)
            m2.size = len(conf); m2.mode = m.mode; m2.uid = m.uid; m2.gid = m.gid
            m2.uname = m.uname; m2.gname = m.gname; m2.mtime = now
            out.addfile(m2, io.BytesIO(conf))
        elif m.name.startswith('internal/images/') and m.name[16:] in imgs:
            continue
        else:
            out.addfile(m, t.extractfile(m) if m.isfile() else None)
    for f, data in imgs.items():
        ti = tarfile.TarInfo('internal/images/' + f)
        ti.size = len(data); ti.mode = 0o644; ti.uname = ti.gname = 'root'; ti.mtime = now
        out.addfile(ti, io.BytesIO(data))
with tarfile.open(dst, 'r:gz') as chk:
    names = chk.getnames()
    assert chk.extractfile(CONF).read() == conf
    for f, data in imgs.items(): assert chk.extractfile('internal/images/' + f).read() == data
print('ok', len(names), 'members', os.path.getsize(dst), 'bytes; images', list(imgs))
