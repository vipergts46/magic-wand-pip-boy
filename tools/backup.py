#!/usr/bin/env python3
"""Read-only backup of a Pip-Boy (Espruino) over USB serial.
usage: backup.py OUTDIR [--only SDPATH] [--no-flash]
Copies the SD card tree to OUTDIR/sd, Storage files to OUTDIR/storage and
the MCU flash image to OUTDIR/flash. Every chunk is CRC32-checked.
Only reads are sent to the device (plus Pip.kickIdleTimer() to keep it awake).
"""
import os, sys, termios, time, select, glob, re, json, base64, zlib, hashlib

CHUNK = 4608
RX = re.compile(rb'<<(!?)([A-Za-z0-9+/=]*)>>(-?\d*);')

class Dev:
    def __init__(self):
        # PIPBOY_PORT overrides auto-detect. macOS: cu.usbmodem*, Linux: ttyACM* (Linux untested)
        ports = [os.environ['PIPBOY_PORT']] if os.environ.get('PIPBOY_PORT') else \
            glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/ttyACM*')
        if not ports: sys.exit('no Pip-Boy serial port found (set PIPBOY_PORT=/dev/...)')
        self.fd = os.open(ports[0], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        a = termios.tcgetattr(self.fd)
        a[0] = 0; a[1] = 0; a[3] = 0
        a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        a[4] = a[5] = termios.B115200
        termios.tcsetattr(self.fd, termios.TCSANOW, a)
        os.write(self.fd, b'\x03'); time.sleep(0.3); self.drain()

    def drain(self):
        while select.select([self.fd], [], [], 0.2)[0]:
            try: os.read(self.fd, 65536)
            except BlockingIOError: pass

    def cmd(self, js, timeout=20):
        """js must print('<<'+b64+'>>'+crc+';'). Returns (bytes, crc or None)."""
        data = b'\x10' + js.encode() + b'\n'
        for i in range(0, len(data), 64):
            os.write(self.fd, data[i:i+64])
        buf = b''; end = time.time() + timeout
        while time.time() < end:
            if select.select([self.fd], [], [], 0.5)[0]:
                try: buf += os.read(self.fd, 65536)
                except BlockingIOError: continue
                m = RX.search(buf)
                if m:
                    payload = base64.b64decode(m.group(2))
                    if m.group(1): raise RuntimeError('device error: ' + payload.decode('utf8', 'replace'))
                    return payload, (int(m.group(3)) & 0xffffffff if m.group(3) else None)
        raise TimeoutError('no reply: ' + repr(buf[-200:]))

WRAP = '(function(){try{%s}catch(e){print("<<!"+btoa(""+e)+">>;")}})()'

def chunk_js(expr):
    # expr evaluates to a string of raw bytes
    return WRAP % ('Pip.kickIdleTimer();var _d=%s;if(_d===undefined)_d="";print("<<"+btoa(_d)+">>"+E.CRC32(_d)+";");_d=undefined;' % expr)

def get_chunk(dev, expr):
    for attempt in range(4):
        try:
            d, crc = dev.cmd(chunk_js(expr))
            if crc is not None and zlib.crc32(d) & 0xffffffff != crc:
                raise RuntimeError('crc mismatch')
            return d
        except (TimeoutError, RuntimeError) as e:
            if 'device error' in str(e) or attempt == 3: raise
            log('  retry (%s)' % e); time.sleep(0.5); dev.drain()

def log(s):
    print(time.strftime('%H:%M:%S ') + s, flush=True)

def listdir(dev, d):
    js = WRAP % ('var _r=fs.readdirSync(%s).filter(f=>f!="."&&f!="..").map(f=>{var s=fs.statSync(%s+f);return [f,s.dir?-1:s.size]});print("<<"+btoa(JSON.stringify(_r))+">>;");_r=undefined;'
                 % (json.dumps(d or '/'), json.dumps(d + '/' if d else '')))
    return json.loads(dev.cmd(js, 40)[0].decode('latin1'))

def walk(dev, d=''):
    out = []
    for name, size in listdir(dev, d):
        p = (d + '/' if d else '') + name
        if size < 0: out += walk(dev, p)
        else: out.append((p, size))
    return out

def pull_range(dev, dest, size, expr_at):
    """expr_at(offset, n) -> JS expression for that byte range (stateless, so retries are safe)."""
    tmp = dest + '.part'
    with open(tmp, 'wb') as f:
        off = 0
        while off < size:
            n = min(CHUNK, size - off)
            d = get_chunk(dev, expr_at(off, n))
            if len(d) != n: raise RuntimeError('short read at %d: got %d want %d' % (off, len(d), n))
            f.write(d); off += n
    os.replace(tmp, dest)

def pull_sd(dev, path, size, dest):
    if size == 0:
        open(dest, 'wb').close(); return
    q = json.dumps(path)
    dev.cmd(WRAP % ('if(global._bf)_bf.close();global._bf=E.openFile(%s,"r");global._bo=0;if(!_bf)throw "open failed";print("<<>>;")' % q))
    def expr(off, n):
        # sequential normally; reopen+skip if a retry left the pointer elsewhere
        return ('(function(){if(_bo!=%d){_bf.close();global._bf=E.openFile(%s,"r");if(%d)_bf.skip(%d);}'
                'var d=_bf.read(%d);global._bo=%d;return d})()' % (off, q, off, off, n, off + n))
    try:
        pull_range(dev, dest, size, expr)
    finally:
        try: dev.cmd(WRAP % 'if(global._bf)_bf.close();delete global._bf;delete global._bo;print("<<>>;")')
        except Exception as e: log('  close failed: %s' % e)

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def main():
    out = sys.argv[1]; only = None; flash = True
    a = sys.argv[2:]
    while a:
        if a[0] == '--only': only = a[1]; a = a[2:]
        elif a[0] == '--no-flash': flash = False; a = a[1:]
        else: sys.exit('bad arg ' + a[0])
    dev = Dev()
    env = json.loads(dev.cmd(WRAP % 'print("<<"+btoa(JSON.stringify(process.env))+">>;")')[0])
    log('device %s espruino %s' % (env.get('BOARD'), env.get('VERSION')))
    os.makedirs(out, exist_ok=True)
    manifest = {'env': env, 'started': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'files': {}}
    jobs = []
    if only:
        st = dict(listdir(dev, os.path.dirname(only)))
        jobs.append(('sd', only, st[os.path.basename(only)]))
    else:
        log('walking SD card...')
        files = walk(dev)
        log('%d files, %.1f MB on SD' % (len(files), sum(s for _, s in files) / 1e6))
        jobs += [('sd', p, s) for p, s in files]
        stor = json.loads(dev.cmd(WRAP % 'var S=require("Storage");print("<<"+btoa(JSON.stringify(S.list().map(n=>[n,S.read(n).length])))+">>;")')[0].decode('latin1'))
        jobs += [('storage', n, s) for n, s in stor]
        if flash:
            jobs.append(('flash', 'flash_0x08000000.bin', env.get('FLASH', 524288)))
    total = sum(s for _, _, s in jobs); done = 0; t0 = time.time(); failed = []
    for kind, path, size in jobs:
        dest = os.path.join(out, kind, path)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        try:
            if os.path.exists(dest) and os.path.getsize(dest) == size:
                pass  # resume: already have it
            elif kind == 'sd':
                pull_sd(dev, path, size, dest)
            elif kind == 'storage':
                q = json.dumps(path)
                pull_range(dev, dest, size, lambda o, n: 'require("Storage").read(%s,%d,%d)' % (q, o, n))
            else:
                pull_range(dev, dest, size, lambda o, n: 'E.toString(E.memoryArea(%d,%d))' % (0x08000000 + o, n))
            manifest['files'][kind + '/' + path] = {'size': size, 'sha256': sha(dest)}
        except Exception as e:
            failed.append((kind + '/' + path, str(e))); log('FAILED %s/%s: %s' % (kind, path, e))
            time.sleep(1); dev.drain()
        done += size
        el = time.time() - t0
        log('%5.1f%% %s/%s (%d B)  %.0f KB/s' % (100 * done / max(total, 1), kind, path, size, done / 1024 / max(el, .001)))
    manifest['failed'] = failed
    manifest['finished'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    with open(os.path.join(out, 'MANIFEST.json'), 'w') as f: json.dump(manifest, f, indent=1)
    log('DONE: %d files, %.1f MB, %d failed, %.0f s' % (len(jobs) - len(failed), total / 1e6, len(failed), time.time() - t0))
    sys.exit(1 if failed else 0)

main()
