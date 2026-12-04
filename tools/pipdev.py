#!/usr/bin/env python3
"""Small tools for a Pip-Boy (Espruino) on USB serial. Close the browser IDE first.
  pipdev.py push LOCAL REMOTE [--force]   copy a file to the SD card (CRC-verified)
  pipdev.py rm REMOTE                     delete a file from the SD card
  pipdev.py run 'JS expression'           evaluate and print the result
  pipdev.py launch REMOTE [JSON-params]   start a holotape app, e.g. HOLO/HELLO/APP.JS
  pipdev.py shot OUT.png                  save what the UI buffer is showing
  pipdev.py i2cscan I2C1|I2C2             list I2C addresses that answer (one probe per command)
"""
import os, sys, termios, time, select, glob, re, json, base64, zlib, struct

RX = re.compile(rb'<<(!?)([A-Za-z0-9+/=]*)>>(-?\d*);')
WRAP = '(function(){try{%s}catch(e){print("<<!"+btoa(""+e)+">>;")}})()'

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
        os.write(self.fd, b'\x03'); time.sleep(0.3)
        while select.select([self.fd], [], [], 0.2)[0]:
            try: os.read(self.fd, 65536)
            except BlockingIOError: pass

    def cmd(self, body, timeout=20):
        """body is JS that ends by printing '<<'+base64+'>>'+optionalCrc+';'"""
        data = b'\x10' + (WRAP % body).encode() + b'\n'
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

    def run(self, expr):
        return self.cmd('print("<<"+btoa(""+(%s))+">>;")' % expr)[0].decode('utf8', 'replace')

def push(dev, local, remote, force=False):
    data = open(local, 'rb').read()
    q = json.dumps(remote)
    if dev.run('fs.statSync(%s)?1:0' % q) == '1' and not force:
        sys.exit('%s already exists on the device (use --force to overwrite)' % remote)
    parts = remote.split('/')[:-1]
    for i in range(1, len(parts) + 1):
        d = json.dumps('/'.join(parts[:i]))
        dev.cmd('if(!fs.statSync(%s))fs.mkdir(%s);print("<<>>;")' % (d, d))
    # Keep one file handle open and write 768-byte pieces, each CRC-checked on arrival.
    dev.cmd('if(global._pf)_pf.close();global._pf=E.openFile(%s,"w");if(!_pf)throw "open failed";print("<<>>;")' % q)
    try:
        for off in range(0, len(data), 768):
            piece = data[off:off + 768]
            _, crc = dev.cmd('Pip.kickIdleTimer();var d=atob("%s");_pf.write(d);print("<<>>"+E.CRC32(d)+";")' % base64.b64encode(piece).decode())
            if crc & 0xffffffff != zlib.crc32(piece) & 0xffffffff:
                sys.exit('chunk at %d corrupted in transit' % off)
    finally:
        dev.cmd('if(global._pf)_pf.close();delete global._pf;print("<<>>;")')
    # Verify by reading back in 4 KB pieces; never load the whole file into the device's RAM.
    got = dev.run('(function(){var f=E.openFile(%s,"r"),c=[],d,n=0;while((d=f.read(4096))!==undefined){c.push(E.CRC32(d)>>>0);n+=d.length;E.kickWatchdog()}f.close();return n+":"+c.join(",")})()' % q)
    want = '%d:%s' % (len(data), ','.join(str(zlib.crc32(data[o:o + 4096]) & 0xffffffff) for o in range(0, len(data), 4096)))
    if got != want: sys.exit('VERIFY FAILED %s (device and local copies differ)' % remote)
    print('pushed %s -> %s (%d bytes, CRC ok)' % (local, remote, len(data)))

def shot(dev, out):
    w, h, addr = 480, 320, 268462592          # the UI's 2-bit offscreen buffer `h`
    raw = b''
    while len(raw) < w * h // 4:
        n = min(4608, w * h // 4 - len(raw))
        d, crc = dev.cmd('var d=E.toString(E.memoryArea(%d,%d));print("<<"+btoa(d)+">>"+E.CRC32(d)+";")' % (addr + len(raw), n))
        if zlib.crc32(d) & 0xffffffff != crc: sys.exit('crc mismatch')
        raw += d
    rows = b''.join(b'\x00' + raw[y*120:(y+1)*120] for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 2, 0, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')
    open(out, 'wb').write(png)
    print('saved', out)

def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    dev = Dev()
    if a[0] == 'push': push(dev, a[1], a[2], '--force' in a)
    elif a[0] == 'rm': print(dev.run('fs.unlinkSync(%s)' % json.dumps(a[1])))
    elif a[0] == 'run': print(dev.run(a[1]))
    elif a[0] == 'launch':
        params = json.dumps(json.loads(a[2])) if len(a) > 2 else 'undefined'
        print(dev.run('(setTimeout(function(){Pip.loadHolotape(%s,%s)},10),"launching")' % (json.dumps(a[1]), params)))
    elif a[0] == 'shot': shot(dev, a[1])
    elif a[0] == 'i2cscan':
        # One address per command, feeding the watchdog each time: probing many absent
        # addresses in a single command blocks long enough to trip the watchdog and reboot.
        bus = a[1]
        if bus not in ('I2C1', 'I2C2'): sys.exit('bus must be I2C1 or I2C2')
        if bus == 'I2C2': dev.run('(Pip.I2CInit(I2C2),1)')
        found = []; slow = 0
        for addr in range(8, 120):
            r = dev.run('(function(){E.kickWatchdog();var t=getTime(),ok=0;try{%s.readFrom(%d,1);ok=1}catch(e){}return ok+","+Math.round((getTime()-t)*1000)})()' % (bus, addr))
            ok, ms = r.split(','); slow = max(slow, int(ms))
            if ok == '1': found.append('0x%02x' % addr)
        print('%s: %s (slowest probe %d ms)' % (bus, ' '.join(found) or 'nothing answered', slow))
    else: sys.exit(__doc__)

if __name__ == '__main__':
    main()
