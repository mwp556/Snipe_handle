#!/usr/bin/env python3
"""snipe.py — التقاط handles بشكل مستمر"""
import os, sys, time, urllib.error, urllib.request
from datetime import datetime

TARGETS = ["Qween", "Moon", "NullMoon", "Angel", "Really"]
SPEED = 1.0
STOP_ON_SUCCESS = True

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(SCRIPT_DIR, "token.txt")
ENDPOINT = "https://profiles.dnull.xyz/update"
IMAGE_REF = "0e47a1e8-461f-4b59-a0a6-5d525a34dd62"
BLOCK_FRIENDS = "false"
USER_AGENT = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36"
BACKOFF_429 = 900
BACKOFF_ERR = 10

def load_token():
    if not os.path.isfile(TOKEN_FILE):
        print(f"❌ ملف التوكن غير موجود: {TOKEN_FILE}")
        sys.exit(1)
    tok = open(TOKEN_FILE).read().strip()
    if len(tok) < 100:
        print(f"❌ التوكن قصير ({len(tok)} حرف)")
        sys.exit(1)
    return tok

def load_targets():
    seen = set(); clean = []
    for t in TARGETS:
        t = (t or "").strip()
        if t and t not in seen and len(t) <= 30:
            clean.append(t); seen.add(t)
    return clean

def try_claim(token, handle):
    url = f"{ENDPOINT}?handle={handle}&image_ref={IMAGE_REF}&block_friends={BLOCK_FRIENDS}"
    req = urllib.request.Request(url, method="POST", headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except Exception as e:
        return -1, str(e)

def write_success_file(target, attempts, elapsed_seconds, total_targets, remaining):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    filename = f"SUCCESS_{target}_{ts.replace(':', '-').replace(' ', '_')}.txt"
    filepath = os.path.join(SCRIPT_DIR, filename)
    remaining_str = ", ".join(remaining) if remaining else "(لا شيء)"
    content = f"""╔══════════════════════════════════════════╗
║       🎉  تم التقاط الـ handle  🎉      ║
╚══════════════════════════════════════════╝

  الـ handle:        {target}
  وقت النجاح:       {ts}
  عدد المحاولات:    {attempts}
  الوقت الكلي:      {elapsed_seconds}s  ({elapsed_seconds // 60}m {elapsed_seconds % 60}s)
  إجمالي الأهداف:   {total_targets}
  أهداف متبقية:     {remaining_str}
  الـ endpoint:      {ENDPOINT}
  الـ image_ref:     {IMAGE_REF}
  الـ block_friends: {BLOCK_FRIENDS}

════════════════════════════════════════════
  للتحقق:
    GET https://profiles.dnull.xyz/laser/{target}?lookup_type=Handle
════════════════════════════════════════════
"""
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return filepath
    except Exception as e:
        print(f"⚠️  فشل إنشاء ملف النجاح: {e}")
        return None

def main():
    targets = load_targets()
    if not targets:
        print("❌ لا توجد handles في TARGETS")
        sys.exit(1)
    token = load_token()
    n = len(targets)
    rate = round(60 / SPEED, 1) if SPEED > 0 else 0
    print(f"[{datetime.now().strftime('%H:%M:%S')}] ▶ بدء snipe: {n} هدف/أهداف  ({rate} req/min)")
    for t in targets:
        print(f"   • {t}")
    if n > 1:
        print(f"   دورة كاملة كل {round(n * SPEED, 1)}s")
    print()
    active = list(targets); attempt = 0; start = time.time()
    try:
        while active:
            for target in list(active):
                attempt += 1
                code, body = try_claim(token, target)
                if code == 200:
                    elapsed = int(time.time() - start)
                    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print()
                    print("╔══════════════════════════════════════════╗")
                    print("║  ✅ تم التقاط الـ handle بنجاح           ║")
                    print("╚══════════════════════════════════════════╝")
                    print(f"  الـ handle:  {target}")
                    print(f"  المحاولات:   {attempt}")
                    print(f"  الوقت:       {elapsed}s  ({elapsed // 60}m {elapsed % 60}s)")
                    print(f"  الوقت:       {ts}")
                    remaining = [t for t in active if t != target] if not STOP_ON_SUCCESS else []
                    success_file = write_success_file(target, attempt, elapsed, n, remaining)
                    if success_file:
                        print(f"  📄 الملف:   {success_file}")
                    if STOP_ON_SUCCESS:
                        print(); print("  👋 توقف (STOP_ON_SUCCESS=True)")
                        return
                    else:
                        active.remove(target)
                        if not active:
                            print(); print("  🏁 لا أهداف متبقية — توقف")
                            return
                        print()
                        print(f"  ⏳ متابعة — أهداف متبقية: {len(active)} ({', '.join(active)})")
                        print()
                elif code == 418:
                    pass
                elif code == 400:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️  400 — '{target}' غير صالح — سيُزال", flush=True)
                    active.remove(target)
                    if not active:
                        print("🏁 لا أهداف متبقية — توقف"); return
                    continue
                elif code == 429:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] 🚫 429 — انتظار 15 دقيقة (900s)  ({target})", flush=True)
                    time.sleep(BACKOFF_429)
                elif code == 403:
                    print()
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] ⛔ 403 — توقف (محاولة {attempt})")
                    print(f"   الـ handle: {target}")
                    print(f"   السبب المحتمل: التوكن تغيّر / حجب من السيرفر")
                    print(f"   الحل: جدّد التوكن في Secret (SNIPE_TOKEN_B64)")
                    return
                elif code == 401:
                    print()
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] 🔑 401 — التوكن غير صالح (محاولة {attempt})")
                    print("   جدّد التوكن في token.txt")
                    return
                elif code == -1:
                    if attempt % 100 == 0:
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️  خطأ شبكي ({body[:60]}) — محاولة {attempt}", flush=True)
                    time.sleep(BACKOFF_ERR); continue
                else:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] ❓ {code} — {target} — محاولة {attempt}  | {body[:60]}", flush=True)
                time.sleep(SPEED)
    except KeyboardInterrupt:
        elapsed = int(time.time() - start)
        print()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 👋 إيقاف يدوي")
        print(f"   المحاولات: {attempt}")
        print(f"   الوقت: {elapsed}s  ({elapsed // 60}m {elapsed % 60}s)")
        print(f"   الحالة: أهداف لا تزال مأخوذة: {', '.join(active)}")

if __name__ == "__main__":
    main()
