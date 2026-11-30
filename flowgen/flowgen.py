#!/usr/bin/env python3
"""เจนภาพ/ฉากวนบน Google Flow อัตโนมัติ (Playwright ต่อ Chrome โปรไฟล์แยกผ่าน CDP) — ใช้แทน gptimg.py ตอน GPT โควตาเต็ม

  ./flowgen.py "<prompt>" out.png [--ref a.png ...]     1 รูป Nano Banana 2.1 · 9:16 · x1 = 0 เครดิต (~25 วิ · ดาวน์โหลด 1K)
  ./flowgen.py --batch jobs.json [-j 2]                  [{"prompt":..,"out":..,"ref":[..]}] ข้ามที่มีไฟล์แล้ว (-j = จำนวนแท็บขนาน ≤3)
  ./flowgen.py loop <ภาพ916.png> <out_loop.mp4> --prompt "<พรอมต์ฉากวน>"   Veo 3.1 Lite · เฟรมเริ่ม=จบ = ภาพเดียวกัน · 10 เครดิต · 720p 8 วิ
  ./flowgen.py login                                     เปิดหน้าต่าง Chrome โปรไฟล์ flowgen ให้ผู้ใช้ล็อกอิน Google เอง (ครั้งแรกครั้งเดียว)
  python: from flowgen import gen, loop; gen(prompt, out, refs=[])

ภาพได้ 1K (ผู้ใช้ 2026-11-27 "1k พอ" · `--size 2K` = 1536×2752 แบบเดิม · ไม่กด 4K) แปลงเป็นนามสกุลของ out ให้ · พรอมต์เซฟคู่ <out>.prompt.txt · log ทุกใบ state/flowgen-log.jsonl
--ref ใส่หลัง prompt out เสมอ (เหมือน gptimg) · พรอมต์ GPT เดิมใช้ได้ทั้งท่อน "Isolated on a solid flat pure green #00FF00…"
--keep = ไม่ปิดแท็บโปรเจ็กต์หลังเสร็จ (ดูผลในหน้าเว็บ) · --dry (loop) = ใส่เฟรม+พรอมต์ครบแต่ไม่กดสร้าง (ไม่เสียเครดิต)

Chrome: โปรไฟล์ ~/.config/flowgen-chrome พอร์ต 9333 · เปิดเองแบบ headless ไม่มีหน้าต่างเด้งกวนจอ (ไม่แตะ Chrome หลักของผู้ใช้)
  ถ้าหน้าต่าง login ยังเปิดค้าง flowgen จะใช้หน้าต่างนั้น (แท็บใหม่โผล่) → ปิดหน้าต่าง login หลังล็อกอินเสร็จ
  agent ห้ามกรอกรหัสผ่าน/แตะคุกกี้ — ขึ้น exit 3 = บอกผู้ใช้รัน ./flowgen.py login แล้วล็อกอินเอง
exit code: 0 สำเร็จ · 1 บางงานเจนไม่ผ่าน (นโยบาย/หมดเวลา) · 2 อาร์กิวเมนต์ผิด · 3 ต้องล็อกอิน
           4 เจอปุ่มอัปเกรด/เครดิตไม่พอ/ค่าเครดิตไม่ตรงที่คาด (หยุดทันที ไม่กดอะไรต่อ) · 5 หน้าเว็บเปลี่ยน หาปุ่มไม่เจอ (ดู state/flowgen-debug.png)
ข้อควรรู้: เป็นการคุมหน้าเว็บ (UI automation) Google เปลี่ยนหน้าแล้วพังได้ และอาจขัดเงื่อนไขการใช้งาน Flow
  ทางเลือกเสถียรกว่า = Gemini API image (Nano Banana) ตรง ๆ แต่เสียเงินต่อรูป · ลำดับคลิก/กับดักอยู่ docs/eyes/flow-loops.md
"""
import argparse, json, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "state/flowgen-log.jsonl"
DEBUG_PNG = ROOT / "state/flowgen-debug.png"
PORT = 9333
SIZE = "1K"   # image download size (user 2026-11-27 giraffe3: "เจนรูปด้วย flow ให้เอารูป 1k พอ" · 2K renders 2× slower) · --size 2K = old
PROFILE = Path.home() / ".config/flowgen-chrome"
HOME_URL = "https://flow.google.com/"
CHROME = shutil.which("google-chrome") or "google-chrome"

# ข้อความที่แปลว่าต้องจ่าย/เครดิตหมด → หยุด (exit 4)
WALL_RE = re.compile(r"เครดิตไม่เพียงพอ|เครดิตไม่พอ|เครดิตหมด|ซื้อเครดิต|อัปเกรดเป็น|Upgrade to|Not enough credits|out of credits|Buy credits", re.I)
FAIL_RE = re.compile(r"ไม่สำเร็จ|ล้มเหลว|เกิดข้อผิดพลาด|ไม่สามารถสร้าง|ละเมิดนโยบาย|Failed|couldn.t generate|Something went wrong", re.I)


class FlowError(RuntimeError):
    code = 1


class LoginNeeded(FlowError):
    code = 3


class PaywallHit(FlowError):
    code = 4


class UIChanged(FlowError):
    code = 5


# ---------------------------------------------------------------- browser
def _cdp_up():
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=2).read()
        return True
    except Exception:
        return False


def _headless_running():
    try:
        v = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=2).read())
        return "Headless" in v.get("User-Agent", "")
    except Exception:
        return False


def stop_chrome():
    """ปิด Chrome โปรไฟล์ flowgen (เฉพาะโปรเซสที่ใช้ --user-data-dir ของเรา ไม่แตะ Chrome หลัก)"""
    subprocess.run(["pkill", "-f", "--", f"--user-data-dir={PROFILE}"], check=False)
    for _ in range(20):
        if not _cdp_up():
            break
        time.sleep(0.5)
    time.sleep(1)


def ensure_chrome(url=HOME_URL, visible=False):
    """ค่าเริ่มต้น = headless เงียบ ไม่เด้งหน้าต่างกวนจอ (ผู้ใช้สั่ง 2026-11-26) · visible=True เฉพาะ login"""
    if _cdp_up():
        if visible and _headless_running():
            stop_chrome()
        else:
            return
    PROFILE.mkdir(parents=True, exist_ok=True)
    args = [CHROME, f"--user-data-dir={PROFILE}", f"--remote-debugging-port={PORT}",
            "--no-first-run", "--no-default-browser-check"]
    if not visible:
        # UA ไม่มีคำว่า HeadlessChrome (บางหน้าของ Google ปฏิเสธ) · จอกว้างพอให้ป๊อปอัปตั้งค่าไม่ล้น
        ver = subprocess.run([CHROME, "--version"], capture_output=True, text=True).stdout.split()[-1]
        args += ["--headless=new", "--window-size=1366,900", "--mute-audio",
                 f"--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                 f"Chrome/{ver.split('.')[0]}.0.0.0 Safari/537.36"]
    subprocess.Popen(args + [url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(40):
        if _cdp_up():
            return
        time.sleep(0.5)
    raise UIChanged(f"เปิด Chrome พอร์ต {PORT} ไม่ขึ้น")


def _shot(pg):
    try:
        pg.screenshot(path=str(DEBUG_PNG))
    except Exception:
        pass


class Tab:
    """1 แท็บ = 1 โปรเจ็กต์ Flow ใหม่"""

    def _decline_promo(self):
        """Bonus-credit popup ("รับเครดิต Flow … เครดิต") hides the home page → press the DECLINE button only
        (user 2026-11-29: "ปิดป๊อปอัปทิ้ง" · never press "รับเครดิตโบนัส" = accepting terms is the user's call)."""
        pg = self.pg
        for _ in range(6):
            no = pg.get_by_role("button", name="ไม่เป็นไร")
            if no.count():
                no.first.click()
                pg.wait_for_timeout(1000)
                return
            pg.wait_for_timeout(500)

    def __init__(self, ctx):
        self.pg = ctx.new_page()
        pg = self.pg
        pg.goto(HOME_URL, wait_until="domcontentloaded")
        self._check_login()
        self._decline_promo()
        btn = pg.get_by_role("button", name="โปรเจ็กต์ใหม่")
        try:
            btn.wait_for(timeout=30000)
        except Exception:
            self._check_login()
            _shot(pg)
            raise UIChanged("ไม่เจอปุ่ม 'โปรเจ็กต์ใหม่' ในหน้าแรก Flow")
        btn.click()
        pg.wait_for_url(re.compile(r"/project/"), timeout=30000)
        self.box().wait_for(timeout=30000)
        self.mode = None

    def _check_login(self):
        pg = self.pg
        pg.wait_for_timeout(1500)
        if "accounts.google.com" in pg.url or pg.get_by_role("button", name=re.compile("ลงชื่อเข้าใช้|Sign in")).count():
            raise LoginNeeded("ยังไม่ได้ล็อกอิน Google ในโปรไฟล์ flowgen → ผู้ใช้รัน ./flowgen.py login แล้วล็อกอินเอง")

    def clear(self):
        b = self.pg.get_by_role("button", name="ล้างพรอมต์")
        if b.count() and b.first.is_visible():
            b.first.click()
            self.pg.wait_for_timeout(300)

    def box(self):
        return self.pg.get_by_role("textbox", name="คุณต้องการสร้างอะไร")

    def ov(self):
        return self.pg.locator(".cdk-overlay-container")

    def wall_check(self):
        t = self.ov().inner_text() if self.ov().count() else ""
        m = WALL_RE.search(t)
        if m:
            _shot(self.pg)
            raise PaywallHit(f"Flow ขึ้น '{m.group(0)}' → หยุด ไม่กดต่อ (ห้ามอัปเกรด/ซื้อเครดิต)")

    def settings(self, kind, max_credit):
        """kind = image|video · ตั้ง 9:16 · x1 (+ เฟรม/Veo 3.1 Lite สำหรับวิดีโอ) แล้วเช็กค่าเครดิต"""
        pg, ov = self.pg, self.ov()
        try:
            pg.get_by_role("button", name="ทริกเกอร์การตั้งค่า").click()
            ov.get_by_text("การสร้างจะใช้").wait_for(timeout=10000)
            ov.get_by_role("radio").filter(has_text="รูปภาพ" if kind == "image" else "วิดีโอ").first.click()
            pg.wait_for_timeout(400)
            if kind == "video":
                ov.get_by_role("radio").filter(has_text="เฟรม").first.click()
                pg.wait_for_timeout(300)
                model = ov.locator("button").filter(has_text=re.compile(r"Veo|Omni")).first
                if "Veo 3.1 - Lite" not in model.inner_text():
                    model.click()
                    pg.wait_for_timeout(500)
                    ov.get_by_role("menuitem").filter(has_text="Veo 3.1 - Lite").first.click()
                    pg.wait_for_timeout(400)
            else:
                model = ov.locator("button").filter(has_text=re.compile(r"Nano Banana|Imagen")).first
                if "Nano Banana" not in model.inner_text():
                    model.click()
                    pg.wait_for_timeout(500)
                    ov.get_by_role("menuitem").filter(has_text="Nano Banana").first.click()
                    pg.wait_for_timeout(400)
            for t in ("9:16", "x1"):
                ov.get_by_role("radio").filter(has_text=t).first.click()
                pg.wait_for_timeout(250)
            cost_txt = ov.get_by_text("การสร้างจะใช้").inner_text()
        except PaywallHit:
            raise
        except Exception as e:
            _shot(pg)
            raise UIChanged(f"ตั้งค่าโหมด {kind} ไม่สำเร็จ: {str(e).splitlines()[0]}")
        self.wall_check()
        m = re.search(r"(\d+)\s*เครดิต", cost_txt)
        cost = int(m.group(1)) if m else None
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(400)
        if cost is None or cost > max_credit:
            raise PaywallHit(f"ค่าเครดิตต่อการสร้าง = {cost} (คาด ≤{max_credit}) → ไม่สร้าง")
        self.mode = kind
        return cost

    # คีย์การ์ดที่ "เสร็จแล้ว": การ์ดรูปมี data-media-id · การ์ดวิดีโอไม่มี ใช้ src ภาพปก (alt "ภาพปกวิดีโอที่สร้างขึ้น")
    # การ์ดที่ยังเจนอยู่ยังไม่มีภาพ → ไม่นับ
    KEYS_JS = """()=>[...document.querySelectorAll('flow-grid-tile-container')].map(t=>{
        const m=t.querySelector('[data-media-id]');
        if(m){ if(m.tagName==='IMG'&&!(m.complete&&m.naturalWidth>0)) return null; return m.dataset.mediaId; }
        const i=t.querySelector('img'); return i&&i.complete&&i.naturalWidth>0 ? 'src:'+i.src.split('=')[0] : null; })"""

    def tile_keys(self):
        return self.pg.evaluate(self.KEYS_JS)

    def media_ids(self):
        return set(k for k in self.tile_keys() if k)

    def tile_text(self):
        return self.pg.evaluate("()=>[...document.querySelectorAll('flow-grid-tile-container')].map(e=>e.innerText).join('\\n')")

    def chips(self):
        return self.pg.locator("flow-base-prompt-box img").count()

    def _pick_from_picker(self, path, upload=True):
        """picker เปิดอยู่ → (อัปโหลดไฟล์ชื่อไม่ซ้ำ) → เลือกรายการชื่อนั้น → เพิ่มไปยังพรอมต์
        บางครั้ง Flow ใส่ไฟล์ที่เพิ่งอัปลงพรอมต์แล้วปิด picker เอง → นับชิปในช่องพรอมต์เป็นตัวตัดสิน"""
        pg, ov = self.pg, self.ov()
        name = Path(path).name
        n0 = self.chips()
        if upload:
            with pg.expect_file_chooser(timeout=15000) as fc:
                ov.get_by_role("button").filter(has_text="อัปโหลดสื่อ").first.click()
            fc.value.set_files(str(path))
        t0 = time.time()
        while time.time() - t0 < 90:
            pg.wait_for_timeout(500)
            if self.chips() > n0:
                pg.wait_for_timeout(500)
                return
            item = ov.get_by_role("option").filter(has_text=name).first
            add = ov.get_by_role("button").filter(has_text="เพิ่มไปยังพรอมต์").first
            if not (item.count() and item.is_visible()) or item.locator("[role=progressbar]").count():
                continue  # ยังอัปโหลดไม่เสร็จ
            try:
                item.click(timeout=3000)
                pg.wait_for_timeout(300)
                if add.count() and add.is_visible():
                    add.click(timeout=3000)
            except Exception:
                pass
        raise UIChanged(f"ใส่ {name} ลงช่องพรอมต์ไม่สำเร็จใน 90 วิ")

    def _uniq_copy(self, src, tmpdir):
        # ชื่อไม่ซ้ำ → เลือกใน picker ด้วยชื่อได้แน่นอน (รายการเรียงล่าสุดก่อนและสลับได้)
        src = Path(src)
        dst = Path(tmpdir) / f"fg{int(time.time()*1000) % 10**9}_{src.stem[:30]}{src.suffix.lower() or '.png'}"
        shutil.copy(src, dst)
        return dst

    def add_refs(self, refs, tmpdir):
        pg = self.pg
        for r in refs:
            try:
                pg.get_by_role("button", name="เพิ่มองค์ประกอบลงในช่องพรอมต์").click()
                self._pick_from_picker(self._uniq_copy(r, tmpdir))
            except Exception as e:
                _shot(pg)
                raise UIChanged(f"แนบ ref {r} ไม่สำเร็จ: {str(e).splitlines()[0]}")

    def set_frames(self, img, tmpdir):
        pg = self.pg
        f = self._uniq_copy(img, tmpdir)
        try:
            pg.get_by_role("button", name="เริ่ม", exact=True).click()
            self._pick_from_picker(f)
            pg.get_by_role("button", name="สิ้นสุด", exact=True).click()
            pg.wait_for_timeout(800)
            self._pick_from_picker(f, upload=False)  # ไฟล์อัปไปแล้ว → เลือกจากรายการเดิม ไม่อัปซ้ำ
        except Exception as e:
            _shot(pg)
            raise UIChanged(f"ใส่เฟรมเริ่ม/จบไม่สำเร็จ: {str(e).splitlines()[0]}")
        n = pg.locator("flow-base-prompt-box img").count()
        if n < 2:
            _shot(pg)
            raise UIChanged(f"เฟรมในช่องพรอมต์มี {n} ภาพ (ต้อง 2: เริ่ม+จบ)")

    def submit(self, prompt):
        pg = self.pg
        box = self.box()
        box.click()
        pg.keyboard.press("Control+A")
        pg.keyboard.press("Delete")
        pg.keyboard.insert_text(prompt)
        pg.wait_for_timeout(300)
        before = self.media_ids()
        fails_before = len(FAIL_RE.findall(self.tile_text()))
        pg.get_by_role("button", name="เริ่มสร้าง").click()
        pg.wait_for_timeout(1500)
        self.wall_check()
        return before, fails_before

    def poll(self, before, fails_before):
        """None = ยังไม่เสร็จ · คีย์การ์ด = เสร็จ"""
        new = self.media_ids() - before
        if new:
            return sorted(new)[0]
        self.wall_check()
        if len(FAIL_RE.findall(self.tile_text())) > fails_before:
            _shot(self.pg)
            raise FlowError("Flow แจ้งสร้างไม่สำเร็จ (อาจติดนโยบายเนื้อหา) — ดู state/flowgen-debug.png")
        return None

    def download(self, mid, out, prefer):
        """เมนู ⋮ ของการ์ด → ดาวน์โหลด → ขนาดที่ต้องการ (2K / 720p) · ห้ามกด 4K/1080p ที่ต้องอัปเกรด"""
        pg = self.pg
        try:
            tile = pg.locator("flow-grid-tile-container").nth(self.tile_keys().index(mid))
            tile.hover()
            pg.wait_for_timeout(500)
            tile.get_by_role("button", name="ตัวเลือกเพิ่มเติม").click()
            pg.get_by_role("menuitem").filter(has_text="ดาวน์โหลด").first.hover()
            item = pg.get_by_role("menuitem").filter(has_text=prefer).first
            item.wait_for(timeout=10000)
        except Exception as e:
            _shot(pg)
            raise UIChanged(f"เปิดเมนูดาวน์โหลดไม่สำเร็จ: {str(e).splitlines()[0]}")
        if re.search(r"อัปเกรด|Upgrade|lock", item.inner_text(), re.I):
            raise PaywallHit(f"ตัวเลือก {prefer} ต้องอัปเกรด → หยุด")
        with pg.expect_download(timeout=180000) as d:
            item.click()
        dl = d.value
        tmp = Path(out).with_name(".fg_" + dl.suggested_filename)
        dl.save_as(str(tmp))
        return tmp, dl.suggested_filename

    def close(self):
        try:
            self.pg.close()
        except Exception:
            pass


# ---------------------------------------------------------------- jobs
def _log(**kw):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **kw}, ensure_ascii=False) + "\n")


def _finish_image(tmp, out):
    from PIL import Image
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() in (".jpg", ".jpeg"):
        tmp.replace(out)
    else:
        Image.open(tmp).convert("RGB").save(out)
        tmp.unlink()
    return out


def run_images(jobs, workers=1, keep=False, timeout=240):
    """jobs = [{"prompt","out","ref":[..]}] · คืน (ok, fail) · ยกเว้น Login/Paywall/UIChanged หยุดทั้งชุด"""
    from playwright.sync_api import sync_playwright
    ensure_chrome()
    queue = list(jobs)
    ok = fail = 0
    with sync_playwright() as p, tempfile.TemporaryDirectory(prefix="flowgen_") as tmpdir:
        ctx = p.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}").contexts[0]
        tabs = []
        try:
            for _ in range(max(1, min(workers, 3, len(queue)))):
                t = Tab(ctx)
                t.settings("image", max_credit=0)
                t.job = None
                tabs.append(t)
            while queue or any(t.job for t in tabs):
                for t in tabs:
                    if t.job is None and queue:
                        j = queue.pop(0)
                        t.clear()
                        if j.get("ref"):
                            t.add_refs(j["ref"], tmpdir)
                        t.before, t.fb = t.submit(j["prompt"])
                        t.job, t.t0 = j, time.time()
                        print(f"→ ส่งแล้ว {j['out']}", flush=True)
                    if t.job is None:
                        continue
                    j = t.job
                    try:
                        mid = t.poll(t.before, t.fb)
                        if mid is None and time.time() - t.t0 > timeout:
                            _shot(t.pg)
                            raise FlowError(f"รอเกิน {timeout} วิ")
                    except FlowError as e:
                        if type(e) is not FlowError:
                            raise
                        fail += 1
                        _log(kind="image", out=j["out"], prompt=j["prompt"][:300], ok=False, err=str(e))
                        print(f"✗ {j['out']}: {e}", flush=True)
                        t.job = None
                        continue
                    if mid:
                        tmp, fname = t.download(mid, j["out"], SIZE)
                        out = _finish_image(tmp, j["out"])
                        Path(out).with_suffix(".prompt.txt").write_text(j["prompt"])
                        secs = round(time.time() - t.t0)
                        _log(kind="image", out=str(out), prompt=j["prompt"][:300], ref=j.get("ref") or [],
                             ok=True, secs=secs, media_id=mid, flow_name=fname)
                        print(f"✓ {out} ({secs} วิ)", flush=True)
                        ok += 1
                        t.job = None
                tabs[0].pg.wait_for_timeout(1000)
        finally:
            if not keep:
                for t in tabs:
                    t.close()
    return ok, fail


def gen(prompt, out, refs=(), keep=False):
    ok, fail = run_images([{"prompt": prompt, "out": str(out), "ref": list(refs)}], keep=keep)
    if not ok:
        raise FlowError(f"เจน {out} ไม่สำเร็จ (ดู state/flowgen-log.jsonl)")
    return Path(out)


def loop(img, out, prompt, keep=False, dry=False, timeout=420):
    """ฉากวน Veo 3.1 Lite: เฟรมเริ่ม = เฟรมจบ = img (9:16) → out.mp4 720p"""
    from playwright.sync_api import sync_playwright
    ensure_chrome()
    out = Path(out)
    with sync_playwright() as p, tempfile.TemporaryDirectory(prefix="flowgen_") as tmpdir:
        ctx = p.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}").contexts[0]
        t = Tab(ctx)
        try:
            cost = t.settings("video", max_credit=10)
            t.set_frames(img, tmpdir)
            if dry:
                t.box().click()
                t.pg.keyboard.insert_text(prompt)
                _shot(t.pg)
                print(f"dry: ใส่เฟรมเริ่ม/จบ + พรอมต์แล้ว ไม่กดสร้าง (จะใช้ {cost} เครดิต) · ภาพหน้าจอ {DEBUG_PNG}")
                keep = False
                return None
            before, fb = t.submit(prompt)
            print(f"→ ส่งแล้ว ({cost} เครดิต) รอ Veo ~1–2 นาที", flush=True)
            t0 = time.time()
            while True:
                mid = t.poll(before, fb)
                if mid:
                    break
                if time.time() - t0 > timeout:
                    _shot(t.pg)
                    raise FlowError(f"วิดีโอรอเกิน {timeout} วิ")
                t.pg.wait_for_timeout(2000)
            tmp, fname = t.download(mid, out, "720p")
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp.replace(out)
            out.with_suffix(".prompt.txt").write_text(prompt)
            secs = round(time.time() - t0)
            _log(kind="loop", out=str(out), src=str(img), prompt=prompt[:300], ok=True, secs=secs,
                 credits=cost, media_id=mid, flow_name=fname)
            print(f"✓ {out} ({secs} วิ · {cost} เครดิต) → ตรวจแผ่น fps=1 ตาม docs/eyes/flow-loops.md ข้อ 8")
            return out
        except FlowError as e:
            _log(kind="loop", out=str(out), src=str(img), prompt=prompt[:300], ok=False, err=str(e))
            raise
        finally:
            if not keep:
                t.close()


def login():
    ensure_chrome(visible=True)
    print(f"เปิด Chrome โปรไฟล์ {PROFILE} แล้ว → ผู้ใช้ล็อกอิน Google เองในหน้าต่างนั้น แล้วเปิด {HOME_URL} ให้เห็นหน้าโปรเจ็กต์")
    print("(agent ห้ามกรอกรหัสผ่านแทน) · ล็อกอินครั้งเดียว โปรไฟล์จำไว้ · ปิดหน้าต่างได้ flowgen จะเปิดใหม่เอง")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "loop":
        ap = argparse.ArgumentParser(prog="flowgen.py loop")
        ap.add_argument("img")
        ap.add_argument("out")
        ap.add_argument("--prompt", required=True)
        ap.add_argument("--keep", action="store_true")
        ap.add_argument("--dry", action="store_true")
        a = ap.parse_args(sys.argv[2:])
        if not Path(a.img).exists():
            ap.error(f"ไม่เจอภาพ {a.img}")
        loop(a.img, a.out, a.prompt, keep=a.keep, dry=a.dry)
        return 0
    if len(sys.argv) > 1 and sys.argv[1] == "login":
        login()
        return 0
    ap = argparse.ArgumentParser(description="Google Flow image/loop generator")
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--ref", nargs="*", default=[])
    ap.add_argument("--batch")
    ap.add_argument("-j", type=int, default=1)
    ap.add_argument("--size", default=SIZE, help="1K (default) | 2K")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    globals()["SIZE"] = a.size
    if a.batch:
        jobs = [j for j in json.loads(Path(a.batch).read_text()) if a.force or not Path(j["out"]).exists()]
        if not jobs:
            print("ทุกใบมีไฟล์แล้ว")
            return 0
    elif a.prompt and a.out:
        jobs = [{"prompt": a.prompt, "out": a.out, "ref": a.ref}]
    else:
        ap.error("ใส่ prompt out หรือ --batch (หรือ loop / login)")
    for j in jobs:
        for r in j.get("ref") or []:
            if not Path(r).exists():
                ap.error(f"ไม่เจอ ref {r}")
    ok, fail = run_images(jobs, workers=a.j, keep=a.keep)
    print(f"สรุป: สำเร็จ {ok} · ไม่สำเร็จ {fail} · log {LOG.relative_to(ROOT)}")
    return 0 if not fail else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except FlowError as e:
        print(f"⛔ {e}", file=sys.stderr)
        sys.exit(e.code)
