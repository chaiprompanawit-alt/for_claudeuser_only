# flowgen — เจนภาพ/ฉากวนบน Google Flow อัตโนมัติ

Playwright ต่อ Chrome โปรไฟล์แยก (`~/.config/flowgen-chrome` พอร์ต 9333) ผ่าน CDP แบบ headless ไม่แตะ Chrome หลัก

## ติดตั้ง
```bash
pip install -r requirements.txt
```
ต้องมี `google-chrome` ในเครื่อง (ใช้ Chrome ตัวจริงผ่าน CDP ไม่ต้อง `playwright install`)

## ใช้
```bash
./flowgen.py login                                   # ครั้งแรก: เปิดหน้าต่างให้ล็อกอิน Google เอง
./flowgen.py "<prompt>" out.png [--ref a.png ...]    # ภาพ Nano Banana 9:16 x1 (0 เครดิต) ดาวน์โหลด 1K
./flowgen.py --batch jobs.json -j 2                  # [{"prompt":..,"out":..,"ref":[..]}]
./flowgen.py loop img916.png out.mp4 --prompt "..."  # ฉากวน Veo 3.1 Lite เฟรมเริ่ม=จบ 10 เครดิต 720p
```
Python: `from flowgen import gen, loop`

exit code: 0 สำเร็จ · 1 บางงานไม่ผ่าน · 2 อาร์กิวเมนต์ผิด · 3 ต้องล็อกอิน · 4 เจอหน้าจ่ายเงิน/เครดิตไม่พอ (หยุดทันที) · 5 หน้าเว็บเปลี่ยน (ดู `state/flowgen-debug.png`)

log อยู่ `state/flowgen-log.jsonl` ข้างสคริปต์ · ปุ่มอิงหน้า Flow ภาษาไทย (UI 2026-11) · Google เปลี่ยนหน้าแล้วพังได้
รายละเอียดลำดับคลิก/แม่แบบพรอมต์ฉากวน/กับดัก: [docs/flow-loops.md](docs/flow-loops.md)
