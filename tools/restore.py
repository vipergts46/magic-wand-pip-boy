#!/usr/bin/env python3
"""Compare a Pip-Boy's SD card against a backup made by backup.py, and put files back.

  restore.py BACKUP verify  [PATH ...]            compare device vs backup (reads only)
  restore.py BACKUP restore PATH [PATH ...]       write those files from the backup
  restore.py BACKUP restore --changed             write every file that differs or is missing

Options:
  --prefix DIR   work under DIR/ on the device instead of the card root
                 (restore into a scratch folder to rehearse without touching stock files)

PATHs are SD-card paths as in the backup, e.g. JS/QUESTS.JS. Files are written to a
temporary name, CRC-checked, and only then swapped into place.
This handles SD-card files only. It cannot recover a unit that no longer boots to a prompt.
"""
import os, sys, json, zlib, base64, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pipdev import Dev

CHUNK = 4608          # compare granularity
WCHUNK = 768          # bytes per write command (keeps each line well under the 2 KB input buffer)
BATCH = 48            # chunks CRC'd per command, so no single command runs long

def q(s): return json.dumps(s)

def local_crcs(path):
    out = []
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(CHUNK), b''):
            out.append(zlib.crc32(b) & 0xffffffff)
    return out

def dev_size(dev, remote):
    r = dev.run('(function(){var s=fs.statSync(%s);return s?(s.dir?-2:s.size):-1})()' % q(remote))
    return int(r)

def dev_crcs(dev, remote, size):
    """CRC32 of each CHUNK of a device file, computed on the device (only the numbers cross USB)."""
    if size == 0: return []
    dev.cmd('if(global._bf)_bf.close();global._bf=E.openFile(%s,"r");if(!_bf)throw "open failed";print("<<>>;")' % q(remote))
    out = []
    try:
        n = -(-size // CHUNK)
        while len(out) < n:
            r = dev.run('(function(){Pip.kickIdleTimer();var r=[];for(var i=0;i<%d;i++){var d=_bf.read(%d);if(d===undefined)break;r.push(E.CRC32(d))}return r.join(",")})()' % (min(BATCH, n - len(out)), CHUNK))
            got = [int(x) & 0xffffffff for x in r.split(',') if x]
            if not got: break
            out += got
    finally:
        dev.cmd('if(global._bf)_bf.close();delete global._bf;print("<<>>;")')
    return out

def compare(dev, local, remote):
    """-> 'same' | 'missing' | 'differs (reason)'"""
    size = dev_size(dev, remote)
    if size == -1: return 'missing'
    if size == -2: return 'differs (is a directory)'
    lsize = os.path.getsize(local)
    if size != lsize: return 'differs (size %d on device, %d in backup)' % (size, lsize)
    a, b = local_crcs(local), dev_crcs(dev, remote, size)
    if a != b:
        bad = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
        return 'differs (content, first at byte %d)' % (bad * CHUNK)
    return 'same'

def put(dev, local, remote):
    """Write local -> remote via a temp file, verify, then swap into place."""
    data = open(local, 'rb').read()
    parts = remote.split('/')[:-1]
    for i in range(1, len(parts) + 1):
        d = q('/'.join(parts[:i]))
        dev.cmd('if(!fs.statSync(%s))fs.mkdir(%s);print("<<>>;")' % (d, d))
    tmp = '/'.join(parts + ['RESTORE.TMP'])
    dev.cmd('if(global._wf)_wf.close();if(fs.statSync(%s))fs.unlinkSync(%s);global._wf=E.openFile(%s,"w");if(!_wf)throw "open failed";print("<<>>;")' % (q(tmp), q(tmp), q(tmp)))
    try:
        for off in range(0, len(data), WCHUNK):
            piece = data[off:off + WCHUNK]
            _, crc = dev.cmd('Pip.kickIdleTimer();var d=atob("%s");_wf.write(d);print("<<>>"+E.CRC32(d)+";")' % base64.b64encode(piece).decode())
            if crc != zlib.crc32(piece) & 0xffffffff:
                raise RuntimeError('chunk at %d was corrupted in transit' % off)
    finally:
        dev.cmd('if(global._wf)_wf.close();delete global._wf;print("<<>>;")')
    state = compare(dev, local, tmp)
    if state != 'same':
        dev.cmd('fs.unlinkSync(%s);print("<<>>;")' % q(tmp))
        raise RuntimeError('temp copy did not verify (%s); original left untouched' % state)
    dev.cmd('if(fs.statSync(%s))fs.unlinkSync(%s);fs.renameSync(%s,%s);print("<<>>;")' % (q(remote), q(remote), q(tmp), q(remote)))
    state = compare(dev, local, remote)
    if state != 'same': raise RuntimeError('final check failed: ' + state)

def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[1] not in ('verify', 'restore'): sys.exit(__doc__)
    backup, mode, rest = a[0], a[1], a[2:]
    prefix = ''; changed = False; paths = []
    while rest:
        if rest[0] == '--prefix': prefix = rest[1].strip('/') + '/'; rest = rest[2:]
        elif rest[0] == '--changed': changed = True; rest = rest[1:]
        else: paths.append(rest[0]); rest = rest[1:]
    man = json.load(open(os.path.join(backup, 'MANIFEST.json')))
    known = sorted(k[3:] for k in man['files'] if k.startswith('sd/'))
    for p in paths:
        if p not in known: sys.exit('%s is not in the backup' % p)
    if mode == 'restore' and not paths and not changed: sys.exit('restore needs PATHs or --changed')
    targets = paths or known
    dev = Dev()
    t0 = time.time(); counts = {}; todo = []
    for p in targets:
        local = os.path.join(backup, 'sd', p)
        state = compare(dev, local, prefix + p)
        key = state.split(' ')[0]; counts[key] = counts.get(key, 0) + 1
        if key != 'same' or paths: print('%-9s %s%s' % (key.upper(), prefix + p, state[len(key):]), flush=True)
        if key != 'same': todo.append(p)
    print('checked %d files in %.0f s: %s' % (len(targets), time.time() - t0, ', '.join('%d %s' % (v, k) for k, v in sorted(counts.items()))))
    if mode == 'verify': sys.exit(1 if todo else 0)
    if not todo: print('nothing to restore'); return
    for p in todo:
        put(dev, os.path.join(backup, 'sd', p), prefix + p)
        print('RESTORED  %s (%d bytes, verified)' % (prefix + p, os.path.getsize(os.path.join(backup, 'sd', p))), flush=True)

if __name__ == '__main__':
    main()
