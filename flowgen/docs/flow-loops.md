# ฉากหลังขยับด้วย Google Flow (ฉากวน) — ใช้ทุกคลิปสายแปะตา

**ผู้ใช้ 2026-11-15 (snapturtle):** "คลิปนี้ดีขึ้นมาก" ให้ 8.2 และสั่งบันทึกการใช้ Google Flow เพราะ "มันดีขึ้นมาก"
ก่อนหน้านี้ผู้ใช้ก็ชมฉากวนในคลิปงู (snakeref ทะเลทราย) · **คลิปละ 1 ฉากวนเท่านั้น = ฉากที่อยู่บนจอรวมนานสุด** (ผู้ใช้ 2026-11-16 barnowl "คลิป 1 ฉากพอ เอาที่อยู่นานสุด" · แทนกฎเดิม "ทุกฉาก ≥3 ช็อต") · นับเวลาจาก SCENES ในโค้ด ไม่ใช่จำนวนช็อต · ฉากเบลอหนักไม่นับ
**เครดิต:** 50 เครดิต/วัน รีเฟรชทุกวัน 09:38 (ผู้ใช้แจ้ง 2026-11-16) · 1 ฉาก = 10 เครดิต

## ได้อะไร
- ภาพนิ่ง + ซูมช้า = ดูเป็นสไลด์ · ฉากวน = แสงระยิบ ตะกอนลอย สาหร่ายโยก คลื่นผิวน้ำ ทั้งที่กล้องยังนิ่ง ตัวละครเลยดูอยู่ในที่จริง
- ซ้อนกับโค้ดเดิมได้หมด: `cam()` ซูม/เบลอ · `dcam()` ระยะชัด · `tone()` จับสีจากภาพนิ่งตัวเดิม

## ขั้นตอน
**ทางหลัก (2026-11-26): `./flowgen.py loop <ภาพ916.png> assets/eyes-animals/bg/<ชื่อ>_loop.mp4 --prompt "<แม่แบบข้างล่าง>"`** = ทำข้อ 2–7 เองแบบ headless (ไม่เด้งจอ) Veo 3.1 Lite 10 เครดิต · `--dry` ใส่เฟรม+พรอมต์แต่ไม่กดสร้าง · แล้วทำข้อ 8 ตรวจต่อ · ข้างล่าง = ลำดับคลิกมือ (ใช้เมื่อ flowgen พัง exit 5 ดู `state/flowgen-debug.png`)
1. ทำภาพเฟรมแรก 9:16 จากภาพฉากในคลัง: `python3 -c "from eyeclip import bg; bg('<ชื่อ>').convert('RGB').save('<งาน>/flow/<ชื่อ>_916.png')"`
2. Chrome → `https://labs.google/fx/tools/flow` (ล็อกอินบัญชีผู้ใช้อยู่แล้ว) → ปุ่ม "+ โปรเจ็กต์ใหม่"
3. ปุ่ม **"เริ่ม"** ในช่องพรอมต์ → หน้าต่างเลือกรูปภาพ → ปุ่ม "อัปโหลดสื่อ" จะเปิดหน้าต่างไฟล์ของเครื่องที่ agent คุมไม่ได้
   **ก่อนกด** รัน JS แพตช์ให้ input ไฟล์ค้างใน DOM แทนการเปิดหน้าต่าง:
   ```js
   const o=HTMLInputElement.prototype.click;HTMLInputElement.prototype.click=function(){if(this.type==='file'){if(!this.isConnected){this.style.display='none';document.body.appendChild(this);}return;}return o.call(this);}
   ```
   กด "อัปโหลดสื่อ" → `find "hidden file-input"` → `file_upload` ใส่ path ภาพ → รอโหลด ~5 วิ → **"เพิ่มไปยังพรอมต์"**
4. ปุ่ม **"สิ้นสุด"** → เลือกภาพเดียวกัน (เฟรมแรก = เฟรมจบ วนได้ไม่สะดุด)
5. ชิปตั้งค่าขวาล่าง: วิดีโอ · เฟรม · **9:16** · Veo 3.1 Lite · x1 (**10 เครดิต/คลิป** ได้ 8 วิ 720p 24 fps)
6. พิมพ์พรอมต์ (แม่แบบข้างล่าง) → ลูกศรส่ง → เสร็จใน ~1–2 นาที (ส่งฉากที่ 2 ต่อได้เลยระหว่างรอ)
7. คลิกการ์ดวิดีโอ → ไอคอนดาวน์โหลดบนขวา → **720p** → ไฟล์ลง `~/ดาวน์โหลด/` → ย้ายเป็น `assets/eyes-animals/bg/<ชื่อ>_loop.mp4` + เติมหมายเหตุใน INDEX bg
8. ตรวจ: `ffmpeg -i <loop> -vf "fps=1,scale=160:-1,tile=8x1" -frames:v 1 strip.jpg` → Read ต้องกล้องนิ่ง ไม่มีสัตว์/คนโผล่ ของในฉากไม่เปลี่ยนรูป · ปิดแท็บที่เปิด

## แม่แบบพรอมต์ (อังกฤษ · เปลี่ยนแค่ประโยคบรรยายฉากกับการเคลื่อนไหว)
```
Seamless looping video. Locked-off tripod camera, absolutely no camera movement, no zoom, no pan.
The same <scene description> as the input image: <key elements>.
Subtle natural motion only: <2–4 small motions>.
Calm, slow, realistic. Colors and lighting exactly match the input image.
No animals, no fish, no turtles, no people, no text, no logos. The last frame matches the first frame so it loops perfectly.
```
การเคลื่อนไหวที่ได้ผลแล้ว:
| ฉาก | motion | ไฟล์ |
|---|---|---|
| ทะเลทราย (snakeref) | heat haze · sand wisps blowing · shrubs swaying | `output/_lab/eyes/snakeref/flow_prompt_bg_desert.txt` |
| ก้นแม่น้ำขุ่น (bg_st_A) | sunbeams shimmering · silt particles drifting · distant haze · weeds swaying | `assets/eyes-animals/bg/bg_st_A_loop.mp4` |
| เสาไม้+โรงนา คืนจันทร์เต็ม (barnowl bg_bo_post_barn) | tall grass swaying · thin clouds drifting past the moon · faint low mist · "fence post and barn stay perfectly still" → เสาตรงตำแหน่งเดิม (ต่างจากภาพนิ่งเฉลี่ย 5/255) นกยืนบนเสาได้ | `assets/eyes-animals/bg/bg_bo_post_barn_loop.mp4` |
| ป่าเฟิร์น+เนินดินโล่ง (lyrebird bg_lb_A) | fern fronds swaying · dappled light flickering on the mound · haze/dust motes in shafts · "dirt mound and tree trunks stay perfectly still" → เนินอยู่ที่เดิม (ต่างภาพนิ่ง 5 · โซนเนิน 7.6 จากแสงระยิบ) | `assets/eyes-animals/bg/bg_lb_A_loop.mp4` |
| ยอดหินแกรนิต คืนจันทร์เต็ม (hyrax bg_hy_B) | thin clouds past the moon · stars twinkling · bushes/grass swaying · faint mist between rocks · "The rocks stay perfectly still" + เติม "no insects, no birds" → หินนิ่ง ตัวยืนบนยอดหินได้ · ฉากมีซอกหิน = ครอปซอกดู 6 fps ตามกับดักรู (`output/_lab/eyes/hyrax/flow/rocks6fps.jpg`) ไม่พบสัตว์โผล่ | `assets/eyes-animals/bg/bg_hy_B_loop.mp4` |
| ใต้ผิวน้ำตื้นแดดจัด (bg_st_C) | surface ripples · caustic light dancing on sand · water plants swaying · particles | `assets/eyes-animals/bg/bg_st_C_loop.mp4` |

## ในโค้ด
- แค่วางไฟล์ `<ชื่อ>_loop.mp4` ข้างภาพนิ่ง → `cam(name, t, …)` และ `dcam(name, y_floor, t, …)` ใช้วิดีโอเองอัตโนมัติ (eyeclip `_plate`)
- อ่านครึ่งความละเอียด 540×960 24 fps แล้วขยาย (ฉากหลังเบลออยู่แล้ว ไม่เห็นต่าง) · เล่นไปกลับ (ping-pong) ไม่มีรอยต่อแม้เฟรมจบไม่ตรงเฟรมแรกเป๊ะ
- ต้นทุน: ~+0.1 วิ/เฟรม (เรนเดอร์ 40 วิ นานขึ้น ~1.5 นาที) · แรม ~300MB/ฉาก/โปรเซส (3 โปรเซส × 2 ฉาก ≈ 1.8GB บนเครื่อง 11.4GB ได้)
- `bg(name)` ภาพนิ่งยังใช้ต่อสำหรับ `tone()` (จับสี) และฉากที่ไม่มีวิดีโอ

## กับดัก
- ไม่ตั้งเฟรมจบ = วิดีโอไหลไปที่อื่น ต่อวนไม่ได้
- ลืมแพตช์ JS ก่อนกดอัปโหลด = หน้าต่างไฟล์ของระบบเปิดค้าง ต้องให้ผู้ใช้ปิดเอง
- ดาวน์โหลดได้ชื่อไฟล์ตามที่ Flow ตั้ง (เช่น `Underwater_river_scene_looping_v…_99c44d8f.mp4`) → ใช้ `ls -t ~/ดาวน์โหลด/*.mp4 | head -1` หาไฟล์ล่าสุด
- ฉากที่โดนเบลอ σ≥10 (โคลสอัปปาก) แทบไม่เห็นการขยับ ไม่ต้องเสียเครดิตทำ
- **พรอมต์ "sand grains trickling down the pit walls" → Veo ทำทรายไหลเป็นสายจากฟ้าลงหลุมเหมือนนาฬิกาทราย 4 วิแรก** (antlion bg_al_A 2026-11-15) · ตรวจแผ่น fps=1 ทุกครั้ง · เจอของแปลกช่วงเดียว = ตัดเอาช่วงที่สะอาด `ffmpeg -ss 4.6 -i <loop> -an -c:v libx264 -crf 18` (เล่นไปกลับอยู่แล้ว ไม่ต้องเริ่ม=จบ) ไม่ต้องเสียเครดิตเจนใหม่
- เลือกภาพในหน้าต่าง "เลือกรูปภาพเฟรม" รายการเรียงล่าสุดก่อนและสลับลำดับได้ → ซูมดูภาพตัวอย่างขวาก่อนกด "เพิ่มไปยังพรอมต์" ทุกครั้ง (antlion เผลอได้เริ่ม A จบ B)

- **ฉากที่ตัวละครยืนบนของในฉาก (เสา/กิ่ง/หิน)** ต้องเช็กว่าของนั้นไม่เลื่อนในวิดีโอ: `np.abs(bg - _plate(name, 3.0)).mean()` ≲6 = ตรง (barnowl 5.2) · เลื่อน = นกลอย ต้องแก้พิกัดตามวิดีโอ
- **Veo แอบใส่แมลงออกจากรู แม้พรอมต์ "No insects, no termites" (assassinbait bg_ab_hole 2026-11-16 · ผู้ใช้จับได้ "มีแมลงออกจากรู ที่ไม่ใช่ปลวก ให้ใช้ภาพนิ่งแทน")** · แผ่น fps=1 ย่อทั้งภาพมองไม่เห็น (ตัวเล็ก โผล่ <1 วิ) และ `np.abs` ต่างภาพนิ่งแค่ ~5.5 ก็ยังผ่าน → **ฉากที่มีรู/ช่อง/ปากถ้ำ ต้องครอปเฉพาะบริเวณรูแล้วดู 4–8 fps ทั้ง 8 วิ** · เจอ = ทิ้งใช้ภาพนิ่ง (ไฟล์ตกเก็บ `output/_lab/eyes/assassinbait/flow/REJECTED_*`) · ฉากที่ตัวละครโผล่จากรูเองอยู่แล้ว เลี่ยงทำฉากวนตั้งแต่แรก


## เจนภาพนิ่งด้วย Flow (ใช้เมื่อ GPT โควตาเต็ม · ผู้ใช้ 2026-11-26 shark3)
- **ใช้ `./flowgen.py "<prompt>" out.png [--ref a.png]` / `--batch jobs.json -j 2` แทนการคลิกมือ** (Playwright → Chrome headless โปรไฟล์ `~/.config/flowgen-chrome` พอร์ต 9333 · ล็อกอินครั้งแรก `./flowgen.py login` ผู้ใช้ทำเอง) · ข้อล่างคือหน้าตา UI ที่สคริปต์อิง
- UI 2026-11-26: โปรเจ็กต์ใหม่ → ชิป "ทริกเกอร์การตั้งค่า" → radio รูปภาพ/วิดีโอ · เฟรม · 9:16 · x1 · ข้อความ "การสร้างจะใช้ N เครดิต" · ref = ปุ่ม + "เพิ่มองค์ประกอบ" → อัปโหลดสื่อ (Playwright file chooser ไม่ต้องแพตช์ JS · บางทีใส่ชิปเองแล้วปิด picker) · การ์ดรูปมี `data-media-id` การ์ดวิดีโอไม่มี (ใช้ src ภาพปก) · ดาวน์โหลดวิดีโอ: 270p GIF / **720p ขนาดดั้งเดิม** / 1080p / 4K
- โปรเจ็กต์ใหม่ → ชิปโมเดลข้างช่องพรอมต์ → แท็บ **รูปภาพ** · 9:16 · Nano Banana 2.1 · x1 = **0 เครดิต** (ฟรี)
- พิมพ์พรอมต์ทีละอัน Enter ต่อกันได้เลย (คิวขนานในหน้าเดียว ~20–30 วิ/ใบ) · พรอมต์ GPT เดิมใช้ได้ทั้งท่อน "Isolated on a solid flat pure green #00FF00…" → ได้พื้นเขียวจริง (เขียวอาจเข้ม/อ่อนต่างกันต่อใบ)
- แก้ภาพเดิม (เช่น ฉากเดิมไม่มีต้นไม้) = เมนู ⋮ การ์ด → "เพิ่มไปยังพรอมต์" แล้วพิมพ์ "Edit the reference image: keep exactly the same composition…"
- ดาวน์โหลด = เมนู ⋮ → ดาวน์โหลด → **1K** ค่าเริ่มต้น (ผู้ใช้ 2026-11-27 · `--size 2K` = ขนาดเดิม) (ขยายฟรี · 4K ต้องอัปเกรด ห้ามกด) → `~/ดาวน์โหลด/<ชื่อที่ Flow ตั้ง>_2K.jpg` 1536×2752 · รอด้วย `find -newer` ห้าม sleep ยาว · ใบหนึ่งพลาดโหลดได้ เช็กจำนวนไฟล์ทุกครั้ง
- การ์ดใหม่ขึ้นซ้ายสุด ดันการ์ดเก่าไปขวา (พิกัดเปลี่ยนหลังเจนเพิ่ม)
- ผลผ่านด่านเดียวกับ GPT (B ตรวจ/วัดตา/INDEX) · เครดิตใน INDEX "สร้างด้วย Google Flow (Nano Banana)"
