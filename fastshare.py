#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FastShare - fast file transfer between phone and laptop on a local network (no internet needed)
Requires only Python 3.8+. No extra libraries.

Run:     python fastshare.py
Options: python fastshare.py --port 8000 --dir C:\\Users\\You\\Share
"""
import argparse
import json
import os
import secrets
import socket
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CHUNK = 4 * 1024 * 1024  # 4MB: large blocks for maximum speed
TOKEN = secrets.token_urlsafe(6)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared")

PAGE = r"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#4f46e5">
<title>FastShare</title>
<style>
  :root{--bg:#f3f4f8;--card:#fff;--tx:#161a23;--mut:#6b7280;--ac:#4f46e5;--ac2:#7c3aed;--br:#e8eaf0;--ok:#16a34a;--chip:#eef0ff;--sh:0 6px 24px rgba(30,41,90,.08)}
  @media(prefers-color-scheme:dark){:root{--bg:#0d0f15;--card:#161924;--tx:#eceef5;--mut:#9aa3b5;--ac:#818cf8;--ac2:#a78bfa;--br:#262b3a;--ok:#4ade80;--chip:#1f2340;--sh:0 6px 24px rgba(0,0,0,.35)}}
  *{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
  body{margin:0;background:var(--bg);color:var(--tx);font-family:Tahoma,"Segoe UI",system-ui,sans-serif;line-height:1.6}
  .hero{background:linear-gradient(135deg,var(--ac),var(--ac2));color:#fff;padding:26px 18px 58px}
  .hero .in{max-width:720px;margin:0 auto}
  .hero h1{margin:0;font-size:24px;display:flex;align-items:center;gap:8px}
  .hero p{margin:4px 0 0;opacity:.92;font-size:13px}
  .wrap{max-width:720px;margin:-38px auto 32px;padding:0 14px}
  .card{background:var(--card);border:1px solid var(--br);border-radius:18px;padding:18px;margin-bottom:14px;box-shadow:var(--sh)}
  .card h2{margin:0 0 12px;font-size:15px;display:flex;align-items:center;justify-content:space-between;gap:8px}
  .drop{border:2px dashed var(--br);background:var(--chip);border-radius:16px;padding:28px 14px;text-align:center;cursor:pointer;transition:.2s}
  .drop.on{border-color:var(--ac);transform:scale(1.01)}
  .drop svg{width:42px;height:42px;stroke:var(--ac);fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
  .drop b{display:block;margin-top:6px}
  .drop small{color:var(--mut)}
  .btn{border:0;border-radius:12px;padding:10px 16px;font:inherit;font-size:14px;cursor:pointer;color:#fff;background:linear-gradient(135deg,var(--ac),var(--ac2));text-decoration:none;display:inline-flex;align-items:center;gap:6px;transition:.15s}
  .btn:active{transform:scale(.97)}
  .btn.g{background:transparent;color:var(--tx);border:1px solid var(--br)}
  .btn.s{padding:7px 12px;font-size:13px;border-radius:10px}
  .up{padding:12px 0;border-top:1px solid var(--br)}
  .up:first-child{border-top:0}
  .uhead{display:flex;align-items:center;gap:10px}
  .ico{width:38px;height:38px;border-radius:12px;background:var(--chip);display:flex;align-items:center;justify-content:center;font-size:19px;flex:none}
  .nm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:start}
  .pct{font-size:12px;color:var(--mut);flex:none}
  .bar{height:8px;background:var(--br);border-radius:99px;overflow:hidden;margin:8px 0 4px}
  .bar>i{display:block;height:100%;width:0;border-radius:99px;background:linear-gradient(90deg,var(--ac),var(--ac2));transition:width .15s}
  .up small{color:var(--mut);display:block;direction:ltr;text-align:start;font-size:12px}
  .seg{display:inline-flex;background:var(--chip);border-radius:12px;padding:3px;gap:2px}
  .seg button{border:0;background:transparent;color:var(--mut);font:inherit;font-size:13px;padding:6px 14px;border-radius:9px;cursor:pointer}
  .seg button.on{background:var(--card);color:var(--ac);box-shadow:0 1px 4px rgba(0,0,0,.12)}
  .tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:14px}
  .speed{text-align:center;padding:10px 0 2px}
  .speed .big{font-size:44px;font-weight:700;background:linear-gradient(135deg,var(--ac),var(--ac2));-webkit-background-clip:text;background-clip:text;color:transparent}
  .speed .unit{font-size:15px;color:var(--mut);margin-inline-start:6px}
  .speed .sub{color:var(--mut);font-size:13px;direction:ltr}
  .row{display:flex;align-items:center;gap:10px;padding:11px 0;border-top:1px solid var(--br)}
  .row:first-child{border-top:0}
  .meta{flex:1;min-width:0}
  .meta .sz{color:var(--mut);font-size:12px}
  .empty{text-align:center;color:var(--mut);padding:18px 0;font-size:14px}
  .hint{color:var(--mut);font-size:12px;margin:6px 0 0}
</style>
</head>
<body>
<div class="hero"><div class="in">
  <h1>⚡ FastShare</h1>
  <p>انتقال سریع فایل بین گوشی و لپ‌تاپ، بدون اینترنت</p>
</div></div>

<div class="wrap">
  <div class="card">
    <h2>ارسال به لپ‌تاپ</h2>
    <div id="drop" class="drop">
      <svg viewBox="0 0 24 24"><path d="M12 16V4M7 9l5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg>
      <b>فایل‌ها را بکشید یا اینجا را لمس کنید</b>
      <small>می‌توانید چند فایل را یک‌جا انتخاب کنید</small>
    </div>
    <label class="hint" style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="keep" checked> نگه داشتن آپلود در پس‌زمینه (پخش صدای خیلی کم‌صدا)؛ اگر صدایی شنیدید این را بردارید</label>
    <p class="hint">برای ادامه‌ی آپلود وقتی از این صفحه بیرون می‌روید: کروم را باز نگه دارید (از لیست برنامه‌ها پاکش نکنید) و صرفه‌جویی باتری را برای کروم خاموش کنید.</p>
    <input id="pick" type="file" multiple hidden>
    <div id="ups"></div>
  </div>

  <div class="card">
    <h2>تست سرعت شبکه</h2>
    <div class="tools">
      <span style="color:var(--mut);font-size:13px">تعداد اتصال:</span>
      <div class="seg" id="seg">
        <button data-n="1">۱</button><button data-n="4">۴</button><button data-n="5" class="on">۵</button>
      </div>
    </div>
    <div class="tools">
      <button class="btn" onclick="speed('down')">⬇ دانلود به گوشی</button>
      <button class="btn" onclick="speed('up')">⬆ آپلود از گوشی</button>
    </div>
    <div class="speed">
      <span class="big" id="spBig">—</span><span class="unit">MB/s</span>
      <div class="sub" id="spSub">برای شروع یکی از دکمه‌ها را بزنید</div>
    </div>
    <p class="hint">این تست فقط سرعت وای‌فای را می‌سنجد و به حافظه‌ی گوشی یا لپ‌تاپ وابسته نیست.</p>
  </div>

  <div class="card">
    <h2>فایل‌های روی لپ‌تاپ <button class="btn g s" onclick="load()">↻ تازه‌سازی</button></h2>
    <div id="list"></div>
  </div>
</div>

<script>
const K = new URLSearchParams(location.search).get('k') || '';
const q = s => s + (s.includes('?') ? '&' : '?') + 'k=' + encodeURIComponent(K);
const $ = id => document.getElementById(id);
const fmt = n => { const u=['B','KB','MB','GB','TB']; let i=0; while(n>=1024&&i<4){n/=1024;i++} return n.toFixed(i?1:0)+' '+u[i]; };
const icon = name => {
  const e = (name.split('.').pop() || '').toLowerCase();
  if (['jpg','jpeg','png','gif','webp','heic','bmp'].includes(e)) return '🖼️';
  if (['mp4','mkv','mov','avi','webm'].includes(e)) return '🎬';
  if (['mp3','wav','flac','m4a','ogg'].includes(e)) return '🎵';
  if (['zip','rar','7z','tar','gz'].includes(e)) return '📦';
  if (['pdf','doc','docx','txt','xls','xlsx','ppt','pptx'].includes(e)) return '📄';
  if (e === 'apk') return '📱';
  return '📁';
};

let par = 5;
document.querySelectorAll('#seg button').forEach(b => {
  b.onclick = () => { par = +b.dataset.n; document.querySelectorAll('#seg button').forEach(x => x.classList.toggle('on', x === b)); };
});

const drop = $('drop'), pick = $('pick');
drop.onclick = () => pick.click();
pick.onchange = () => { send([...pick.files]); pick.value = ''; };
['dragover','dragenter'].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.add('on'); }));
['dragleave','drop'].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.remove('on'); }));
drop.addEventListener('drop', ev => send([...ev.dataTransfer.files]));

// Keeps the browser tab alive in the background by playing an inaudible looping sound.
let keepAudio = null, keepCount = 0;
function silentWav(){
  // 16-bit mono, 1 second. Samples are only 0 or 1 (about -90 dBFS): inaudible, but not pure digital silence.
  const sr = 8000, n = sr, bytes = n * 2, b = new ArrayBuffer(44 + bytes), v = new DataView(b);
  const w = (o, t) => { for (let i = 0; i < t.length; i++) v.setUint8(o + i, t.charCodeAt(i)); };
  w(0, 'RIFF'); v.setUint32(4, 36 + bytes, true); w(8, 'WAVE'); w(12, 'fmt ');
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, sr, true); v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  w(36, 'data'); v.setUint32(40, bytes, true);
  for (let i = 0; i < n; i++) v.setInt16(44 + i * 2, i < n / 2 ? 1 : 0, true);
  return URL.createObjectURL(new Blob([b], {type: 'audio/wav'}));
}
function keepOn(){
  keepCount++;
  if (keepAudio || !$('keep').checked) return;
  try { keepAudio = new Audio(silentWav()); keepAudio.loop = true; keepAudio.play().catch(() => {}); } catch (e) {}
}
function keepOff(){
  keepCount = Math.max(0, keepCount - 1);
  if (keepCount === 0 && keepAudio) { try { keepAudio.pause(); } catch (e) {} keepAudio = null; }
}

let busy = Promise.resolve();
function send(files){
  files.forEach(f => {
    keepOn();
    busy = busy.then(() => upload(f)).then(keepOff, keepOff);
  });
}

const PAR = 5, CH = 16*1024*1024;
function upload(file){
  return new Promise(resolve => {
    const box = document.createElement('div'); box.className = 'up';
    box.innerHTML = '<div class="uhead"><span class="ico"></span><span class="nm" dir="auto"></span><span class="pct">0%</span></div><div class="bar"><i></i></div><small>در حال شروع…</small>';
    box.querySelector('.ico').textContent = icon(file.name);
    box.querySelector('.nm').textContent = file.name;
    $('ups').prepend(box);
    const bar = box.querySelector('i'), info = box.querySelector('small'), pct = box.querySelector('.pct');
    const total = file.size, t0 = performance.now();
    const chunks = [];
    for (let o = 0; o < total; o += CH) chunks.push([o, Math.min(CH, total - o)]);
    if (!chunks.length) chunks.push([0, 0]);
    const loaded = new Array(chunks.length).fill(0);
    let active = 0, finished = 0, failed = false;
    const upd = () => {
      const l = loaded.reduce((a, b) => a + b, 0), dt = (performance.now() - t0) / 1000 || 1;
      const p = total ? l / total * 100 : 100;
      bar.style.width = p + '%'; pct.textContent = p.toFixed(0) + '%';
      info.textContent = fmt(l) + ' / ' + fmt(total) + '  |  ' + (l / dt / 1048576).toFixed(0) + ' MB/s (' + (l * 8 / dt / 1e6).toFixed(0) + ' Mbps)';
    };
    const fin = () => {
      const dt = (performance.now() - t0) / 1000 || 1;
      bar.style.width = '100%'; bar.style.background = 'var(--ok)'; pct.textContent = '✓';
      info.textContent = fmt(total) + '  |  avg ' + (total / dt / 1048576).toFixed(0) + ' MB/s (' + (total * 8 / dt / 1e6).toFixed(0) + ' Mbps)';
      load(); resolve();
    };
    const queue = chunks.map((_, i) => i), tries = new Array(chunks.length).fill(0);
    const run = i => {
      const o = chunks[i][0], l = chunks[i][1];
      const x = new XMLHttpRequest();
      const retry = msg => {
        active--; loaded[i] = 0; upd();
        if (++tries[i] > 8) { failed = true; info.textContent = msg; resolve(); return; }
        info.textContent = 'اتصال قطع شد؛ تلاش دوباره…';
        setTimeout(() => { queue.unshift(i); launch(); }, 2000);
      };
      x.open('PUT', q('/uploadc/' + encodeURIComponent(file.name) + '?off=' + o + '&total=' + total));
      x.upload.onprogress = e => { loaded[i] = e.loaded; upd(); };
      x.onload = () => {
        if (x.status === 200) { active--; loaded[i] = l; finished++; upd(); if (finished === chunks.length) fin(); else launch(); }
        else retry('خطا: ' + x.status);
      };
      x.onerror = () => retry('خطای شبکه');
      x.send(file.slice(o, o + l));
    };
    const launch = () => {
      while (active < PAR && queue.length && !failed) { active++; run(queue.shift()); }
    };
    launch();
  });
}

async function speed(dir){
  const n = par, MB = 100, big = $('spBig'), sub = $('spSub');
  big.textContent = '…'; sub.textContent = 'در حال تست';
  const t0 = performance.now(); let tot = 0;
  const label = (dir === 'down' ? 'دانلود' : 'آپلود') + ' با ' + n + ' اتصال';
  const show = () => {
    const dt = (performance.now() - t0) / 1000 || 1;
    big.textContent = (tot / dt / 1048576).toFixed(0);
    sub.textContent = label + '  |  ' + (tot * 8 / dt / 1e6).toFixed(0) + ' Mbps';
  };
  const blob = dir === 'up' ? new Blob([new Uint8Array(MB * 1048576)]) : null;
  const one = async () => {
    if (dir === 'down') {
      const r = await fetch(q('/api/speed?mb=' + MB)); const rd = r.body.getReader();
      for (;;) { const s = await rd.read(); if (s.done) break; tot += s.value.length; show(); }
    } else {
      await new Promise((res, rej) => {
        const x = new XMLHttpRequest(); x.open('PUT', q('/api/sink')); let last = 0;
        x.upload.onprogress = e => { tot += e.loaded - last; last = e.loaded; show(); };
        x.onload = res; x.onerror = rej; x.send(blob);
      });
    }
  };
  try { await Promise.all(Array.from({length: n}, one)); sub.textContent += '  ✓'; }
  catch (e) { big.textContent = '—'; sub.textContent = 'خطا: ' + e; }
}

async function load(){
  const r = await fetch(q('/api/list')); const d = await r.json();
  const el = $('list');
  if (!d.length) { el.innerHTML = '<div class="empty">هنوز فایلی نیست.<br>فایل‌ها را در پوشه‌ی shared روی لپ‌تاپ بگذارید.</div>'; return; }
  el.innerHTML = '';
  d.forEach(f => {
    const row = document.createElement('div'); row.className = 'row';
    const ic = document.createElement('span'); ic.className = 'ico'; ic.textContent = icon(f.name);
    const meta = document.createElement('div'); meta.className = 'meta';
    const nm = document.createElement('div'); nm.className = 'nm'; nm.dir = 'auto'; nm.textContent = f.name;
    const sz = document.createElement('div'); sz.className = 'sz'; sz.textContent = fmt(f.size);
    meta.append(nm, sz);
    const dl = document.createElement('a'); dl.className = 'btn s'; dl.textContent = '⬇ دانلود';
    dl.href = q('/files/' + encodeURIComponent(f.name)); dl.setAttribute('download', f.name);
    const rm = document.createElement('button'); rm.className = 'btn g s'; rm.textContent = '🗑';
    rm.onclick = async () => { if (confirm('حذف شود؟ ' + f.name)) { await fetch(q('/files/' + encodeURIComponent(f.name)), {method: 'DELETE'}); load(); } };
    row.append(ic, meta, dl, rm); el.append(row);
  });
}
load();
</script>
</body>
</html>
"""


CHUNKED = {}
CLOCK = threading.Lock()


def safe_name(raw):
    name = os.path.basename(urllib.parse.unquote(raw).replace("\\", "/"))
    name = name.strip().strip(".")
    return name or "file"


def unique_path(name):
    base, ext = os.path.splitext(name)
    p = os.path.join(ROOT, name)
    i = 1
    while os.path.exists(p):
        p = os.path.join(ROOT, f"{base} ({i}){ext}")
        i += 1
    return p


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "FastShare"

    def log_message(self, fmt, *args):
        pass

    def setup(self):
        super().setup()
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 * 1024 * 1024)
            self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        except OSError:
            pass

    # ---------- helpers ----------
    def _auth(self):
        qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        return qs.get("k", [""])[0] == TOKEN

    def _path(self):
        return urllib.parse.urlsplit(self.path).path

    def _reply(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)

    def _deny(self):
        self._reply(403, "لینک نامعتبر است. آدرس کامل (همراه با k=...) را باز کنید.".encode("utf-8"))

    # ---------- methods ----------
    def do_GET(self):
        if not self._auth():
            return self._deny()
        p = self._path()
        if p == "/":
            return self._reply(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        if p == "/api/speed":
            qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            mb = max(1, min(int(qs.get("mb", ["300"])[0]), 4000))
            total = mb * 1024 * 1024
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(total))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            blk = os.urandom(CHUNK)
            try:
                left = total
                while left > 0:
                    self.wfile.write(blk[: min(CHUNK, left)])
                    left -= CHUNK
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            return
        if p == "/api/list":
            items = []
            for n in sorted(os.listdir(ROOT)):
                fp = os.path.join(ROOT, n)
                if os.path.isfile(fp) and not n.endswith(".part"):
                    items.append({"name": n, "size": os.path.getsize(fp)})
            return self._reply(200, json.dumps(items).encode("utf-8"), "application/json")
        if p.startswith("/files/"):
            return self._send_file(safe_name(p[len("/files/"):]))
        self._reply(404, b"not found")

    do_HEAD = do_GET

    def _send_file(self, name):
        fp = os.path.join(ROOT, name)
        if not os.path.isfile(fp):
            return self._reply(404, b"not found")
        size = os.path.getsize(fp)
        start, end, code = 0, size - 1, 200
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            try:
                a, b = rng[6:].split("-", 1)
                if a == "":
                    start = max(0, size - int(b))
                else:
                    start = int(a)
                    if b:
                        end = min(int(b), size - 1)
                if start > end or start >= size:
                    raise ValueError
                code = 206
            except ValueError:
                return self._reply(416, b"", extra={"Content-Range": f"bytes */{size}"})
        length = end - start + 1
        self.send_response(code)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        quoted = urllib.parse.quote(name)
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quoted}")
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with open(fp, "rb", buffering=0) as f:
                f.seek(start)
                left = length
                while left > 0:
                    buf = f.read(min(CHUNK, left))
                    if not buf:
                        break
                    self.wfile.write(buf)
                    left -= len(buf)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_PUT(self):
        if not self._auth():
            return self._deny()
        p = self._path()
        if p == "/api/sink":
            left = int(self.headers.get("Content-Length", "0"))
            buf = bytearray(CHUNK)
            view = memoryview(buf)
            try:
                while left > 0:
                    n = self.rfile.readinto(view[: min(CHUNK, left)])
                    if not n:
                        break
                    left -= n
            except (ConnectionResetError, ConnectionAbortedError, OSError):
                self.close_connection = True
                return
            return self._reply(200, b"ok")
        if p.startswith("/uploadc/"):
            qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            name = safe_name(p[len("/uploadc/"):])
            off = int(qs["off"][0])
            total = int(qs["total"][0])
            length = int(self.headers.get("Content-Length", "0"))
            key = (name, total)
            with CLOCK:
                st = CHUNKED.get(key)
                if st is None:
                    dest = unique_path(name)
                    part = dest + ".part"
                    open(part, "wb").close()
                    st = CHUNKED[key] = {"dest": dest, "part": part, "got": 0, "offs": set()}
            buf = bytearray(CHUNK)
            view = memoryview(buf)
            got = 0
            try:
                with open(st["part"], "r+b", buffering=0) as f:
                    f.seek(off)
                    while got < length:
                        n = self.rfile.readinto(view[: min(CHUNK, length - got)])
                        if not n:
                            raise ConnectionError("short body")
                        f.write(view[:n])
                        got += n
            except (ConnectionError, OSError):
                self.close_connection = True
                return
            with CLOCK:
                if off not in st["offs"]:
                    st["offs"].add(off)
                    st["got"] += length
                if st["got"] >= total:
                    os.replace(st["part"], st["dest"])
                    CHUNKED.pop(key, None)
            return self._reply(200, b"ok")
        if not p.startswith("/upload/"):
            return self._reply(404, b"not found")
        try:
            total = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            total = -1
        if total < 0:
            return self._reply(411, b"length required")
        dest = unique_path(safe_name(p[len("/upload/"):]))
        part = dest + ".part"
        got = 0
        buf = bytearray(CHUNK)
        view = memoryview(buf)
        try:
            with open(part, "wb", buffering=0) as f:
                while got < total:
                    n = self.rfile.readinto(view[: min(CHUNK, total - got)])
                    if not n:
                        break
                    f.write(view[:n])
                    got += n
            if got != total:
                os.remove(part)
                self.close_connection = True
                return
            os.replace(part, dest)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            try:
                os.remove(part)
            except OSError:
                pass
            self.close_connection = True
            return
        self._reply(200, b"ok")

    def do_DELETE(self):
        if not self._auth():
            return self._deny()
        p = self._path()
        if p.startswith("/files/"):
            fp = os.path.join(ROOT, safe_name(p[len("/files/"):]))
            if os.path.isfile(fp):
                os.remove(fp)
                return self._reply(200, b"ok")
        self._reply(404, b"not found")



# ---------------------------------------------------------------- QR code (pure Python, versions 1-6, ECC level L)
_QR_BLOCKS = {  # version: (data codewords per block, number of blocks, EC codewords per block)
    1: (19, 1, 7), 2: (34, 1, 10), 3: (55, 1, 15), 4: (80, 1, 20), 5: (108, 1, 26), 6: (68, 2, 18),
}
_QR_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}


def _gf_mul(x, y):
    z = 0
    for i in range(7, -1, -1):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def _rs_divisor(degree):
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = _gf_mul(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = _gf_mul(root, 2)
    return result


def _rs_remainder(data, divisor):
    result = [0] * len(divisor)
    for b in data:
        factor = b ^ result.pop(0)
        result.append(0)
        for i, coef in enumerate(divisor):
            result[i] ^= _gf_mul(coef, factor)
    return result


def make_qr(text):
    """Returns a list of rows (lists of bools, True = dark module)."""
    raw = text.encode("utf-8")
    version = None
    for v in range(1, 7):
        dcw, nb, _ = _QR_BLOCKS[v]
        if len(raw) <= dcw * nb - 2:
            version = v
            break
    if version is None:
        raise ValueError("text too long for the built-in QR generator")
    dcw, nb, ecn = _QR_BLOCKS[version]
    size = version * 4 + 17

    # data bits
    bits = []

    def put(val, n):
        for i in range(n - 1, -1, -1):
            bits.append((val >> i) & 1)
    put(0b0100, 4)
    put(len(raw), 8)
    for b in raw:
        put(b, 8)
    cap = dcw * nb * 8
    put(0, min(4, cap - len(bits)))
    while len(bits) % 8:
        bits.append(0)
    data = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(data) < dcw * nb:
        data.append(pad)
        pad ^= 0xEC ^ 0x11

    # error correction + interleave
    blocks = [data[i * dcw:(i + 1) * dcw] for i in range(nb)]
    div = _rs_divisor(ecn)
    ecs = [_rs_remainder(b, div) for b in blocks]
    final = []
    for i in range(dcw):
        for b in blocks:
            final.append(b[i])
    for i in range(ecn):
        for e in ecs:
            final.append(e[i])

    # matrix with function patterns
    mod = [[False] * size for _ in range(size)]
    func = [[False] * size for _ in range(size)]

    def setf(x, y, dark):
        mod[y][x] = dark
        func[y][x] = True

    for i in range(size):
        setf(6, i, i % 2 == 0)
        setf(i, 6, i % 2 == 0)

    def finder(cx, cy):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                d = max(abs(dx), abs(dy))
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    setf(x, y, d != 2 and d != 4)
    finder(3, 3)
    finder(size - 4, 3)
    finder(3, size - 4)
    pos = _QR_ALIGN[version]
    for i in range(len(pos)):
        for j in range(len(pos)):
            if (i == 0 and j == 0) or (i == 0 and j == len(pos) - 1) or (i == len(pos) - 1 and j == 0):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    setf(pos[i] + dx, pos[j] + dy, max(abs(dx), abs(dy)) != 1)

    def draw_format(mask):
        d = (1 << 3) | mask  # ECC level L = 01
        rem = d
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        fb = ((d << 10) | rem) ^ 0x5412
        g = lambda i: ((fb >> i) & 1) != 0
        for i in range(6):
            setf(8, i, g(i))
        setf(8, 7, g(6))
        setf(8, 8, g(7))
        setf(7, 8, g(8))
        for i in range(9, 15):
            setf(14 - i, 8, g(i))
        for i in range(8):
            setf(size - 1 - i, 8, g(i))
        for i in range(8, 15):
            setf(8, size - 15 + i, g(i))
        setf(8, size - 8, True)
    draw_format(0)  # reserves the format areas

    # place data
    i = 0
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        for vert in range(size):
            for j in range(2):
                x = right - j
                upward = ((right + 1) & 2) == 0
                y = size - 1 - vert if upward else vert
                if not func[y][x] and i < len(final) * 8:
                    mod[y][x] = ((final[i >> 3] >> (7 - (i & 7))) & 1) != 0
                    i += 1
        right -= 2

    def apply_mask(m):
        for y in range(size):
            for x in range(size):
                if func[y][x]:
                    continue
                inv = [(x + y) % 2 == 0, y % 2 == 0, x % 3 == 0, (x + y) % 3 == 0,
                       (x // 3 + y // 2) % 2 == 0, x * y % 2 + x * y % 3 == 0,
                       (x * y % 2 + x * y % 3) % 2 == 0, ((x + y) % 2 + x * y % 3) % 2 == 0][m]
                mod[y][x] ^= inv

    def penalty():
        score = 0
        for grid in (mod, [list(r) for r in zip(*mod)]):
            for row in grid:
                run = 1
                for k in range(1, size):
                    if row[k] == row[k - 1]:
                        run += 1
                    else:
                        if run >= 5:
                            score += 3 + run - 5
                        run = 1
                if run >= 5:
                    score += 3 + run - 5
                line = "".join("1" if c else "0" for c in row)
                score += 40 * (line.count("10111010000") + line.count("00001011101"))
        for y in range(size - 1):
            for x in range(size - 1):
                if mod[y][x] == mod[y][x + 1] == mod[y + 1][x] == mod[y + 1][x + 1]:
                    score += 3
        dark = sum(sum(r) for r in mod)
        total = size * size
        k = (abs(dark * 20 - total * 10) + total - 1) // total - 1
        return score + max(k, 0) * 10

    best_mask, best_score = 0, None
    for m in range(8):
        apply_mask(m)
        draw_format(m)
        sc = penalty()
        if best_score is None or sc < best_score:
            best_mask, best_score = m, sc
        apply_mask(m)  # undo
    apply_mask(best_mask)
    draw_format(best_mask)
    return mod


def print_qr(text):
    """Prints a QR code in the terminal (black modules on a white background)."""
    try:
        m = make_qr(text)
    except ValueError:
        return False
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if os.name == "nt":
            os.system("")  # enables ANSI colors in the Windows console
    except Exception:
        pass
    q = 3
    n = len(m)
    rows = [[False] * (n + 2 * q) for _ in range(q)]
    rows += [[False] * q + r + [False] * q for r in m]
    rows += [[False] * (n + 2 * q) for _ in range(q)]
    if len(rows) % 2:
        rows.append([False] * (n + 2 * q))
    lines = []
    for y in range(0, len(rows), 2):
        out = []
        for x in range(len(rows[0])):
            t, b = rows[y][x], rows[y + 1][x]
            out.append("\u2588" if t and b else "\u2580" if t else "\u2584" if b else " ")
        lines.append("    \x1b[30;47m" + "".join(out) + "\x1b[0m")
    try:
        print("\n".join(lines))
    except UnicodeEncodeError:
        return False
    return True


KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fastshare_key.txt")


def load_token(new=False):
    """The access key is saved next to the script so the link stays the same every run."""
    if not new:
        try:
            with open(KEY_FILE, encoding="utf-8") as f:
                t = f.read().strip()
            if t:
                return t
        except OSError:
            pass
    t = secrets.token_urlsafe(6)
    try:
        with open(KEY_FILE, "w", encoding="utf-8") as f:
            f.write(t)
    except OSError:
        pass
    return t


def local_ips():
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    for probe in ("192.168.137.1", "192.168.49.1", "10.255.255.255", "8.8.8.8"):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect((probe, 9))
            ips.add(s.getsockname()[0])
            s.close()
        except OSError:
            pass
    return sorted(i for i in ips if not i.startswith("127.") and not i.startswith("169.254."))


def main():
    global ROOT, TOKEN
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--dir", default=ROOT, help="shared folder")
    ap.add_argument("--token", default=None, help="access key (default: saved key, created on first run)")
    ap.add_argument("--ip", default=None, help="laptop IP to put in the QR code (default: auto)")
    ap.add_argument("--new-key", action="store_true", help="generate and save a new access key")
    a = ap.parse_args()
    ROOT = os.path.abspath(a.dir)
    os.makedirs(ROOT, exist_ok=True)
    TOKEN = a.token or load_token(a.new_key)

    srv = ThreadingHTTPServer(("0.0.0.0", a.port), Handler)
    srv.daemon_threads = True

    print("=" * 60)
    print(" FastShare is running  |  shared folder:", ROOT)
    print(" Open one of these addresses in your phone's browser:\n")
    ips = local_ips() or ["LAPTOP-IP"]
    for ip in ips:
        print(f"    http://{ip}:{a.port}/?k={TOKEN}")
    qr_ip = a.ip
    if not qr_ip:
        for prefix in ("192.168.137.", "192.168.49.", "192.168.", "10.", "172."):
            qr_ip = next((i for i in ips if i.startswith(prefix)), None)
            if qr_ip:
                break
    if qr_ip and ips != ["LAPTOP-IP"]:
        print(f"\n Scan with your phone camera ({qr_ip}):\n")
        if not print_qr(f"http://{qr_ip}:{a.port}/?k={TOKEN}"):
            print("    (could not draw the QR code in this terminal; use the address above)")
        print("\n If the QR does not open, use one of the other addresses above or run with --ip YOUR_IP")
    print("\n Tip: bookmark the address on your phone once (Chrome menu > Add to Home screen).")
    print(" The key stays the same every run, so the same link keeps working.")
    print(" Press Ctrl+C to stop")
    print("=" * 60)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
