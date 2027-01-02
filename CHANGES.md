# nova-g100d, modified

Base: SodaPromise/nova-on-g100d V0.913, MIT + Commons Clause. The untouched sources are staged in git, so `git diff` shows every change.

- `sh port/developer/build.sh [standard] [cache16]` builds `port/developer/s9_bridge/arm/<target>/G100DLDR.BIN` (`PYTHON` = a Python 3 with numpy; toolchain in `../.toolchain`).
- `python port/developer/tests/run.py [target] [-k word]` runs the built file in an emulated camera (needs unicorn, numpy, Pillow). `tests/shots.py` makes screenshots.
- `python tools/make_luts.py` makes `MYLUTS.BIN`; the format is described in `s9_bridge/sim/my_luts.inc`. `python tools/make_sound.py` makes `SHUTTER.SND`, see `s9_bridge/sound_g100d.c`.

New files: `src/key_scan.inc` (keys), `s9_bridge/sim/quick_g100d.inc` (quick bar), `lut_math.h`, `lut_bake.h`, `vlog_g100d.inc` (colour), `my_luts.inc`, `gate_box.inc` (real 35mm film-box fronts), `gate_films.inc` / `gate_stage.inc` / `gate_cam.inc` / `gate_theme.inc` (the interface since Gate 1.2).

## V0.914 mod 15 / Gate 1.3 + Gate Toolbox 1.8 (2027-01-02, `standard` and `english`)

What was worth taking over from upstream V0.930 Preview, a library without duplicates, and new documentation. Checked in the emulated camera:
**184 / 184 automated tests** (127 firmware, 38 toolbox, 19 installer). **Not yet tried on a real camera**; the boot, the hooks and the installer
are those of Gate 1.2, except for the repair of the restart below.

From upstream:

- **V-Log L (`sim/vlog_tables.h`, `tools/vlog_tables.py`):** with the camera on the Photo Style V-Log L a look no longer lands on the flat picture.
  The step from V-Log L to Standard, as the camera itself makes it, goes into the table first. Mean difference from the same look on Standard:
  films 14.9 -> 5.4, LUTs 13.2 -> 4.2 (ΔE, calculated). A LUT of a pack that was made for V-Log footage keeps its own second table.
- **Soft light / 柔光 (`gate_soft`, pocket Picture):** the soft filter of the camera in five strengths, 25 to 75 %, in the JPEG only. It takes the place of
  grain and makes a burst slower. This is the HDF of upstream without its hook.
- **Battery in figures / 电量数字 (`gate_batt`, `sim/gate_batt.inc`, pocket Display):** 100, 75, 50, 20 or 5 % below the battery sign of the camera, on screen and finder.
- **Gate starts again after off and on** with the 96-byte loader of older installations; before, only the 92-byte one was recognised.
- **Fn3 works with both of its key codes**, **4K Photo is left alone**, and the box, the frame guides and the figures are drawn **only over the live picture**,
  never over menus or playback.
- Open gate and LiveND were in Gate already; their explanations now say what has to be done for them.
- **Not taken over:** halation (needs the hook at `0x04DBD87E` that froze the shutdown, see AGENTS.md), LUMIX Lab (another write to flash), Live Photo (writes to the
  card during playback), higher bitrates (withdrawn by upstream), the S9 menu.

New in Gate:

- **The library is sorted anew: 102 LUTs in 14 series, together with the built-in films 145 looks, each of them once.** 国民胶卷 and 传奇胶卷 are gone; the series are
  LUMIX, 柯达, 富士胶卷, 富士直出, 小众胶卷, 拍立得, 黑白, 电影, 徕卡, 哈苏, 理光 GR, 相机直出, 摄影师, 日系. Built-in films and LUTs of the same kind stand in one series.
  Ten LUTs that were also built in were removed; who had chosen one gets the built-in film of that name. Four built-in films give way to the better LUT of
  the pack (Kodachrome 64, Velvia 50, Provia 100F, CineStill 800T) as long as the pack is on the card. The maker is not repeated in front of a name when
  the series says it.
- **No motion** when Gate opens, the menu is entered, a theme or a series is changed. Only the chosen box still goes to its corner.
- **The finder has a layout of its own** in both modes (full and half height), on both levels.
- **Every LUT has a description** of what it looks like, in both languages (`docs/luts.md`).
- **Documentation:** README as an overview; installation, user guide, film library and development as pages of their own in `docs/`, English and Chinese;
  CONTRIBUTING and templates for issues. `toolbox/make_screen.py --docs` draws all pictures from the finished firmware.
- **Memory:** about 7 KB of the image area are free.

## V0.914 mod 14 / Gate 1.2 + Gate Toolbox 1.7 (2027-01-01, `standard` only)

A new interface on both levels, 16 famous film stocks more, and materials for the menu from the card. Checked in the emulated camera:
**173 / 173 automated tests** (116 firmware, 38 toolbox, 19 installer). **Not yet tried on a real camera**; the boot, the hooks and the
installer are those of Gate 1.1.

- **An English edition (2027-01-02, `dist/gate-1.2-en/`):** the same Gate, built with `-DGATE_ENGLISH`, that starts in English, with English names for the
  14 series and 112 LUTs and for the shutter sounds. `tools/english.py` holds the names and makes the folder; the colour tables and boxes are the same
  bytes. The edition keeps its language in `NOVA.CFG` under a key of its own (`language=`), so a card that was used with the Chinese edition starts
  in English, and the other way round. Favourites and values of the pack are stored by name and start again after a change of edition.
- **Two LUTs with the same name:** after a restart, and in the case, Gate now finds the one of the user's pack. Before, `CineStill 800T` of the pack
  could come back as the built-in film of that name.
- **Toolbox:** "Words on the camera" chooses the edition; until then it follows the language of the window. Our own names are written in that language.
- **README** in English and Chinese, one file each.
- **Choosing a film happens on the picture itself (`gate_films.inc`, `gate_g100d.inc`, `gate_main.c`):** no gradient, no panel, no frame round
  the name. One narrow line of series names along the top (the one in use in the middle and larger), the films of the series on the left, the
  parameters along the lower edge in the same letters. About 13 % of the picture is covered (56 % in 1.1).
- **Only the box stays:** SET sends the box of the chosen film to the lower right corner (48 x 64) and everything else leaves. If the camera
  writes something there, the box moves aside.
- **Values are bare upright ticks** on the lower edge, without a box. The front dial chooses the value, the rear dial or ◀ ▶ turns it.
- **The menu is a stand (`gate_stage.inc`, `gate_cam.inc`, `gate_menu.inc`, `gate_can.c`):** full screen. On the left a line drawing of the camera
  says what the camera knows of itself: battery in five steps, shutter count, lens on or off, power-ons, clock. On the right five pockets with
  the settings; each says what was changed inside. An open pocket joins every setting to the part of the camera it concerns with a thin line.
  Hold DISP inside a pocket to look at the picture.
- **The drawing is new (`gate_camera.py`):** front and back of the DC-G100D after straight photographs, four strengths of line, the word LUMIX on
  the front, and the keys where they really are (Fn1, Fn3 and Fn4 stood in the wrong places before).
- **The camera turns round:** the front dial on the stand, or a tap on the drawing. Gate remembers the side (`side=` in `NOVA.CFG`). A setting that
  lives on the other side still turns the camera while it is chosen. On the back the drawn screen is a window to the live picture with the film in it.
  It shows the part behind it at its real size: a way to shrink the whole picture is not known on this camera.
- **Creative shots / 创意拍法 (`sim/gate_recipes.inc`, `design/shots/scenes.py`, `tools/gate_shots.py`), first row of the pocket Shoot:** light trails,
  silky water, one stands still, empty square, panning, star trails, painting with light, zoom burst. Each has the scene as one moment and as the
  long exposure, four steps, mode, shutter, aperture and ISO, and what Gate sets. SET sets the film, its values and LiveND and goes back to the live
  view, where the four numbers stay for 9 seconds. SET again on the same recipe brings back what was there before (until the camera is switched off).
  - **Not set by Gate:** mode dial, shutter, aperture, ISO. Where this camera keeps them is not known, so they are only shown.
  - **Not tried on a camera:** the numbers are starting points. Three steps for Live View Composite follow the manual of another LUMIX (DC-G9M2).
  - The 16 pictures are simulations drawn for this project. They are in `GATESKIN.BIN`; without them the camera drawing stands there and SET works.
- **Eight themes, each with its own hand (`gate_theme.inc`, `gate_charms.inc`, `tools/gate_skin.py`):** ground, strap, handle, drawing, objects and
  letters. New: **Leica red**, after the palette of upstream NOVA. Lime stays the default and the plainest.
- **`GATESKIN.BIN`, a new file on the card (889,324 bytes):** the materials and the pictures of the recipes, read piece by piece. Without it, or if it is damaged, or if the card
  is pulled half-way, the menu draws a plain ground; the drawing, the pockets and every setting are still there.
- **112 LUTs, 14 series:** new are 国民胶卷 (Kodak ColorPlus 200 "CP200", Fuji C200, Pro Image 100, Premium 400, Lucky C200, Konica Centuria,
  Agfa Ultra 100, Lomo 800) and 传奇胶卷 (Fortia SP, E100VS, 160NS, Instax, Plus-X 125, Lucky SHD 100, Delta 3200, Rollei IR 400). These are
  styles made for this camera after the looks those films are known for, not measurements of the films. The first 96 keep their places, and the
  camera finds your film again by its name. Packs hold up to **128 LUTs**; packs with more than 96 need Gate 1.2.
- **Larger box art:** `MYLUTS.BIN` carries a 96 x 128 picture beside the small one. Packs without it still work.
- **Keys that changed:** Fn2 while choosing goes back to the film from before; hold SET to put a film into the case; while a value is open the
  rear dial turns it (1.1: next value). A setting in the menu is one SET further away than in 1.1.
- **Size:** image 369,348 B (362,824 in 1.1), 4,480 B free after the scratch buffers; longest stretch of work on a click below 6.0 M instructions.
- **Toolbox 1.7:** writes, backs up and restores `GATESKIN.BIN` with the rest, packs up to 128 LUTs with both box sizes, new key guide. Who never packed anything but the 96 LUTs of
  Gate 1.1 gets the 112 by itself; a pack of your own stays as it is.
- **Not in this version:** sending photos with one key. The functions of the hotspot are known for the DC-G100 V1.3 only, not for the
  DC-G100D V1.5. Focal length, mode dial and shutter type are not shown either, because nobody knows yet where this camera keeps them.

## V0.914 mod 13 / Gate 1.1 + Gate Toolbox 1.6 (2026-12-30, `standard` only)

Upstream `SodaPromise/nova-on-g100d` V0.914 (`cb248b6f`) parity + EVF 3-mode alignment fix + single-session RAM boot + unobstructed center LUT scrim — verified across **147 / 147 automated tests** (94 ARM Unicorn Cortex-A7 emulation + 34 Gate Toolbox 1.6 + 19 Installer).

- **3-Mode Authoritative EVF/LCD Alignment + Live Hot-Switch (`gate_port.py`, `gate_main.c`, `gate_text.inc`, `gate_bag.inc`, `gate_box.inc`, `gate_g100d.inc`, `gate_menu.inc`, `hud_g100d.h`):**
  - Replaced pixel heuristics with hardware display register `0x084753F4`: `0` = LCD `960×640`, `1` = EVF `1024×768`, `12` = EVF half-height `1024×384` (hardware 2× vertical stretch).
  - Polls live while either 1st-level Film Picker or 2nd-level Studio Menu is open, renders exact 2:1 vertical scaling (`g_half_y`) in mode `12`, extends all 7 themes edge-to-edge, and restores all `768` rows cleanly on close.
- **Single-Session RAM & `flash-key` Injection (`port/installer/service.py`, `g100d_installer.py`, `toolbox/`):**
  - Added `setup_delay = 0.03` pre-`_setup(1)` and raised per-session caps (`62` RAM / `32` flash-key) so injection completes in **1 USB session** while keeping automatic resume if interrupted.
- **Lighter, Feather-Smooth LUT Scrim & Minimalist LUT List (version unchanged, `gate_text.inc`, `gate_g100d.inc`, `gate_box.inc`):**
  - Removed the green vertical scrollbar (`Z_BAR`) on series with `> 7` LUTs.
  - Removed horizontal `BORDER` row hairlines above/below both selected and unselected rows and removed the 2-row black drop shadow beneath mini film-boxes, leaving only the left-edge selection mark.
  - Fixed the `SIDE_FLAT` / `!halo` slope seam bug across both dark and daylight themes and replaced the scrim with a lighter, wider 7-knot horizontal / 9-knot vertical feather-smooth gradient keeping the center focus zone completely clear (`alpha=0` at `x >= 388, y = 74..542` on Film Picker; `y = 0..376` on Adjust). Raised dark-theme text halo slightly (`150 → 165`) for razor-sharp legibility over bright skies.
- **Studio Menu Right Preview Window (Item 4):**
  - Relabeled right pill to `取景窗口 · 长按 DISP 全屏` / `LIVE · Hold DISP full` (MC3231 Video Layer 0 and OSD Layer 1 are separate hardware planes with no mapped AVIO scaler/DMA address; unverified MMIO writes avoided). Added read-only `DM=` and `AVIO=` telemetry to `probe_g100d.c`.
- **Upstream V0.914 Parity (`task_port.py`, `key_scan.inc`, `feat_g100d.c`, `gate_rows.inc`, `lut_bake.h`, `sd_probe.py`, `arm.py`, `bitmap.inc`):**
  - Descending `cre_tsk` (`0x04BA50B4`, ceiling `0x06A4C51C`) with `acre_tsk` fallback; shutdown guard (`0x06A41D94 == 6`); `Fn1 / Fn2 / Fn3 (LVF) / Fn4 (AF/AE)` entry keys + Hold / Short-press trigger (`< 380 ms` open, `≥ 380 ms` or combo hands off to stock); `1024`-wide `scale_row`; grain re-arm guard on `cfg_load_result > 0`.
  - Moved `*can_g100d_generated.o(.bss.cols)` into `.bss` and tuned RLE cache (`48` slots / `8 KiB`) + `ENOUGH=22000`: image `362,824 B`, **`11,008 B` free after scratch/sound**, `.bss` `16,128 B` free, `FARPOOL` `5,504 B` free, peak stretch **`5.0 M` instructions** (< 6.0 M).
- **Brand Identity (`tools/gen_brand_assets.py`, `toolbox/make_icon.py`):**
  - Added reproducible font-independent `<path>` SVGs (`docs/images/logo-dark.svg`, `docs/images/logo-light.svg`) and refreshed Dark EVF `片门 GATE` toolbox icon.
- **Repository Cleanup:**
  - Removed legacy `dist/gate-{0.6,0.9,1.0}/` and upstream `port/dist/firmware-v0.913/`; updated `flash_manifest.json` `app_assets`, `camera.py`, `gate_toolbox.py`, and `test_installer.py` to point exclusively to `dist/gate-1.1/` (`packages` Flash container hashes preserved untouched).

## V0.913 mod 12 / Gate 1.0 + Gate Toolbox 1.5 (2026-12-29, `standard` only)

Community 1.0 milestone incorporating real-user camera ergonomics feedback, EVF `1024×768` fullscreen & LCD bottom-dock anti-loss fix, 96/96 global master LUT catalog (incl. Velvia 50, Provia 100F & LUMIX Lab), toggleable built-in film shelves, silent `GATE_LOG.TXT` shot logging + lossless tagged export for 「片门 GATE」 auto-recognition, and companion mobile USB-C transfer — verified across **141 / 141 automated tests** (90 ARM Unicorn Cortex-A7 emulation + 34 Gate Toolbox 1.5 + 17 Installer).

- **EVF `1024×768` Full-Screen Adaptation + LCD Bottom-Dock Anti-Loss Fix (`gate_port.py`, `gate_main.c`, `gate_g100d.inc`, `gate_rows.inc`, `hud_g100d.h`, `probe_g100d.c`):**
  - Automatically detects EVF (`1024×768`) vs LCD (`960×640`) from the shared OSD surface with **LCD bottom exposure-bar priority (`y=596..636`)**, horizontal transition filtering, and atomic single-pass dock painting so stale EVF pixels in `y=644..764` can NEVER lock LCD into EVF offset and push the bottom dock off-screen.
  - Added manual **`DISP → Display → EVF layout`** (`EVF 居中`: `Auto / Off (LCD) / On (EVF)`, `evf_ui=0/1/2` in `NOVA.CFG`), centers Gate cleanly at `(32, 64)` in EVF, extends all 7 tactile themes edge-to-edge across `1024×768`, adapts live-view frame guides and toast chips, and restores all `768` rows cleanly on close.
- **Toggleable Built-In Film Shelves (`gate_main.c`, `gate_g100d.inc`, `gate_rows.inc`, `feat_g100d.c`, `toolbox/luts.py`):**
  - Added 7-bit `builtin=<0..127>` mask in `NOVA.CFG` controlling all 7 built-in `NOVALUTS.BIN` shelves (`彩色负片 / 反转片 / 电影卷 / 黑白 / LUMIX 格调 / 创意 / 内置经典 LUT`), toggleable individually from Gate Toolbox 1.5 (with verified FNV-1a checksum) or in-camera via `DISP → Display → Built-in films` (`全部显示 / 仅留 LUMIX / 全部隐藏`).
- **Silent LUT Shot Logger (`A:\GATE_LOG.TXT`) + Lossless Tagged Photo Export + 「片门 GATE」 Auto-Recognition (`gate_port.py`, `gate_main.c`, `key_scan.inc`, `toolbox/luts.py`, `toolbox/gate_toolbox.py`, `toolbox/web/app.js`):**
  - Zero-impact Scheme A: shooting with an active Gate film/LUT pushes a compact record (`YYYY-MM-DD HH:MM:SS,shutter,group,name,strength`) into a 16-slot `.bss` ring (`< 0.5 µs`, zero SD I/O during burst, skips Original, deduplicates shutter + JPEG triggers) and flushes `A:\GATE_LOG.TXT` (rolling 32 KiB cap) strictly when `nova_fs_ok()` and `>= 3 s` idle — NEVER modifies `SD:\DCIM\`.
  - Gate Toolbox 1.5 matches `SD:\DCIM\` photos (`.JPG` + paired `.RW2`) by pure-Python EXIF `DateTimeOriginal` (`±4 s`), displays recent matched shots, and 1-click exports PC copies named `P1000123 [富士 Velvia 50].JPG` with a lossless JPEG `COM` (`0xFFFE`) marker `GATE_LUT=<name>|<strength>|<series>` (preserving EXIF and scan data byte-for-byte).
  - Companion Android app **「片门 GATE」** (`GateShotTagParser.kt`) automatically recognizes the camera-baked LUT from JPEG `COM`, exported filename `[LUT]`, or `SD:\GATE_LOG.TXT` so print frames and watermarks carry the exact camera film name automatically without double-grading pixels.
- **Global Grain Master Switch for Fast Burst Shooting (`gate_rows.inc`, `feat_g100d.c`, `gate_g100d.inc`):**
  - Added `DISP → 画面 → 全局颗粒` (`Global grain`: `按胶片 / 全部关闭 / 全部弱 / 全部中 / 全部强`, saved as `grain_all=` in `NOVA.CFG`). Setting **`全部关闭`** overrides all per-film and built-in OEM grain unconditionally so continuous burst shooting never slows down.
- **Unified `Fn2` Back Key + Dedicated Touch Favorite Pill (`gate_g100d.inc`, `gate_menu.inc`):**
  - `Fn2` is now strictly unified **Back / Close** across every single level (`Mixer → Studio Menu → Film Picker → Close`, and `Adjust → Film Picker` without resetting values); favoriting into **My Case (片匣)** uses a dedicated bottom-right **touch pill (`+ 放进片匣` / `已在片匣`)** (`FAV_X=616..780, FAV_Y=510..552`).
- **96/96 Global Master LUT Library (incl. Fuji Velvia 50, Provia 100F & LUMIX Lab) (`tools/gen_world_luts.py`, `toolbox/films/world-luts.zip`, `dist/gate-1.0/MYLUTS.BIN`):**
  - Expanded to **96 / 96 zero-duplicate LUTs across 12 clean series** with 96 bespoke `48×64` retro covers (`0.94 ΔE` avg fit, 0 highlight reversals, pairwise Lab RMS `min=1.18, median=8.97`): `LUMIX 精选 (10)`, `哈苏影调 (6)`, `徕卡色彩 (6)`, `富士胶片 (15, incl. Velvia 50 & Provia 100F)`, `柯达胶卷 (7)`, `理光 GR (6)`, `森山大道 (4)`, `机型色彩 (7)`, `电影色调 (11)`, `摄影大师 (8)`, `日系清透 (7)`, `经典胶卷 (9)` — bundled as default `MYLUTS.BIN` inside Toolbox 1.5!
- **Gate Toolbox 1.5 — Live SD Card LUT Manager & Foolproof Walkthroughs (`toolbox/luts.py`, `toolbox/gate_toolbox.py`, `toolbox/web/app.js`, `toolbox/web/app.css`):**
  - Lossless `MYLUTS.BIN` round-trip (`parse_raw` / `build_raw`), live SD card inventory (`/api/card/luts`, `/api/card/builtin`, `/api/card/shots/export`, `/api/card/luts/remove`, `/api/card/luts/add`), and collapsible native `<details>` beginner tutorials.
- **Companion Android 「片门 GATE」 USB-C OTG / Card-Reader LUT Transfer (`G100dCardLutTransfer.kt`):**
  - Direct USB-C / SD card reader LUT export writing `17³` FAT 8.3 `.CUB` files straight to `SD:\LUTS\` with UTF-8 `TITLE` and V-Log marker preservation.
- Image `356,196 B`, `128 B` free after scratch/sound buffers, `24,640 B` `.bss` free; longest tick stretch **`5.8 M` instructions** (< 6.0 M); 0 missing CJK glyphs across all UI strings + 96 world LUTs + 29 GATE films.

## V0.913 mod 11 / Gate 0.9 + Gate Toolbox 1.4 (2026-12-29, `standard` only)

Major leap over Gate 0.6 (`v0.6.0`), verified across **132 automated tests** (84 ARM Unicorn Cortex-A7 emulation + 31 Gate Toolbox 1.4 + 17 RAM/Flash Installer).

- **G100D 9×9×9 Anti-Banding & Anti-Cast Color Engine (`tools/lut_fit.py`, `tools/gen_world_luts.py`, `core/developer/src/cube.c`):**
  - Added in-gamut 3D second-order curvature regularization + monotonic neutral-deadband grey-axis optimization in `lut_fit.py`, slashing smooth-gradient banding kinks by **31% overall / ~70% on blue skies** while maintaining **0.95 ΔE** mean hardware accuracy and eliminating **100% (`0 / 65`)** of highlight `Y=224→255` chroma reversals.
  - Replaced piecewise HSV shaping with a **C²-smooth linear-light + perceptual OKLab** recipe engine featuring bell-tapered film-paper highlight roll-off and G100D `Standard` Venus-Engine skin-tone cleanliness.
  - Added grey-axis neutral deadband (`±1.3` code) to in-camera direct `.CUB`/`.VLT` conversion (`cube.c`).
- **10 Categories · 65 Masterpiece Calibrated LUTs Built Into Gate 0.9 (`toolbox/films/world-luts.zip` & `dist/gate-0.9/MYLUTS.BIN`):**
  - Expanded from 0 → 32 → 42 → **65 zero-duplicate curated LUTs** across **10 clear categories**: **哈苏中画幅 (6: HNCS / Portrait / XPan Color / XPan Orange-Filter B&W / Vivid / Phase One IQ4)**, **徕卡德味 (6: M9 CCD / Classic / Eternal / Contemporary / Brass / Selenium Monochrom)**, **富士神配方 (8: NC / NN / CC / Reala Ace / Classic Cuban / Pacific Blues / Bright Summer / Pastel Blossom)**, **理光 GR (5)**, **森山大道 (4: B&W + Color)**, **相机直出色 (6: Sony S-Cinetone & FL / Nikon × RED CineBias / Canon EOS Portrait / Lumix S9 Street / Sigma fp Powder Blue)**, **电影工业 (8: Kodak 2383 D55/D65 / 2393 / ARRI Reveal / CinePrint16 / WKW / Wes Anderson)**, **大师摄影 (7: Saul Leiter / Eggleston / Stephen Shore / Ernst Haas / Todd Hido / Greg Girard / Fan Ho)**, **日系空气 (6: Hamada / Kawauchi / Kamakura / Tokyo Night / Okuyama / Kyoto Mist)**, and **传奇胶卷 (9: Pro 400H / Natura / SX-70 / Lomo Purple / SantaColor 100 / Harman Phoenix 200 / Metropolis / ORWO NC500 / Ferrania P30)** — every LUT carries a bespoke `48×64` 16-colour retro film-box cover (`GBOX`) and precomputed anti-banding 9×9×9 table.
- **Ruthless Built-in Curation (`gate_main.c`):** Cut filler duplicates from built-in films (96 → **43 undisputed classics**) and `NOVALUTS.BIN` pack LUTs (65 → **7 unique gems**); legacy `NOVA.CFG` film IDs remain 100% backward-compatible.
- **6 Authentic Tactile 「片门 GATE」 Pixel-Art Camera-Bag Themes (`gate_bag.inc`, `gate_bag_art.inc`, `tools/gen_bag_themes.py`):**
  - 7 themes live-switchable in `DISP → Display → Theme skin` (`NOVA.CFG` persisted): **经典青柠 (Gate Lime)** + 6 tactile pixel-art material worlds extracted directly from 「片门 GATE」 assets (`4,944 B` ROM, zero static RAM): **皮口袋 (Leather + brass stud)**, **摄影包 (Ballistic nylon + orange pull)**, **点阵 (Midnight OLED + Bayer warm-gold pixel light field + 3×3 lit cells)**, **首饰盒 (Diamond-quilted blush velvet + pearl strand + gold pearl)**, **草编篮 (Woven wicker + blue gingham lace + white daisy)**, and **小蛋糕 (Fluted pistachio icing + whipped-cream rosettes + sugar dragees + red cherry)**.
- **Full-Screen Studio `DISP` Menu + 3:2 Live View Cutout & `65:24 XPan` Frame Guide (`gate_menu.inc`, `feat_g100d.c`, `gate_rows.inc`):**
  - Full `960×640` studio console with toggle pills, numeric progress bars, help card, and a **100% unobstructed 3:2 real-time LUT live-view cutout** (`VP_X=608, VP_Y=104, VP_W=320, VP_H=213`).
  - Added **`65:24 XPan`** Hasselblad panoramic frame guide (`cfg.guides == 9`) with smart auto-dim (80% / Black) on cinema aspect guides.
- **Authentic Retail 35mm Film Boxes + Solo Canister w/ 35mm Sprocket Leader (`gate_box.inc`, `gate_g100d.inc`, `tools/lut_box.py`):**
  - Left picker rows render 15 brand-accurate flat 35mm cardboard retail box fronts (or user-uploaded `48×64` `GBOX` covers in Gate Toolbox); bottom-right displays the solo 35mm canister with protruding film leader (`can_label_leader`).
  - **Ergonomics:** tap bottom-right canister for instant A/B original comparison, tap right-edge pin badge to favorite/unfavorite into 「片匣」, `sel/cnt` counter, and machined lens-ring dial tape.
- **Direct SD Root `.CUB` & Panasonic `.VLT` Auto-Read (`cube.c`, `cube.h`, `feat_g100d.c`):**
  - Drop 8.3 `.CUB` or 12-bit integer Panasonic `.VLT` files directly into SD root (or `\LUTS\`) for automatic background conversion and `TITLE` display without repacking `MYLUTS.BIN`.
- **Gate Toolbox 1.4:** Bundled 65-LUT calibrated collection + 29 GATE films (all 94 tables precomputed with anti-banding `lut_fit.py`), custom `GBOX` cover uploader, pre-built `Gate0.9-世界大师精选65款完整包.zip` (4.41 MB, dual camera + mobile 「片门 GATE」 import).
- Image `346,488 B`, `9,856 B` free after scratch/sound buffers; longest tick stretch **`5.8 M` instructions** (< 6.0 M); 0 missing CJK glyphs across all UI strings + 65 world LUTs + 29 GATE films.

## V0.913 mod 8 / Gate 0.6 (2026-12-28, `standard` only)

Verified on real DC-G100D V1.5 hardware (`PROBE.TXT` confirms `HK=01FF` and `SND=050300C0` sound table located), plus 78 tests on `standard`, 39 on `cache16`, and 30 tests on Gate Toolbox 1.1.

- **The film page is a list again, with canisters**: the series as tabs along the top, seven films on the left with a small canister each, the loaded film as a large one at the lower right. The right half of the picture stays clear. Up, down and the rear dial choose the film, left and right the series (the other way round in mod 7). The shade behind the list fades to the right as well (`side[]` in `gate_text.inc`).
- **Real recordings for the shutter** (`tools/shutter/`, CC0): four built-in (Leica M11 single & short, Hasselblad 500C, Fujifilm X100S leaf shutter) plus six more ready to add in the toolbox (Fujifilm X-T3, Nikon Z f, Sony A7 IV, Sony A7 III, Canon EOS R10, Olympus E-PL1). `tools/make_sound.py` prepares a recording for the small speaker (`voice()`); the synthesised sounds are gone.
- **Gate Toolbox 1.1**, `toolbox/`: a window for updates, sounds, LUTs, shareable **firmware packages** (`packs.py`: bundle Gate + chosen LUTs + shutter sounds, safely inspect/install third-party packages without ever writing untrusted firmware binaries, optionally include raw LUT files + `gate-pack.json` for direct import into the companion Android app GATE), the bundled 29 films of GATE (`films/gate-films.zip` with precomputed tables), the companion **GATE app** page, the first setup and the way back, with 30 automated tests. `python toolbox/make_release.py <folder>` makes a portable version. It uses `port/installer` as it is.
- Image 317,916 B, 38,400 B free after the scratch and sound buffers. Longest stretch without a look at the keys 5.2 M instructions.

## V0.913 mod 7 / Gate 0.5 (2026-12-28, `standard` only)

Tested in the emulated camera only (77 tests on `standard`, 39 on `cache16`), not on a real one yet. `cache16` draws and behaves as before.

- **The five rolls are gone.** Every film and LUT keeps its own values (`tune=` in `NOVA.CFG`, at most 40), and the first series on the shelf is the user's case (`film=`, at most 11, Fn2 puts a film in or takes it out). `roll0=` ... `roll4=` of older versions are taken over once.
- **New panel**, `sim/gate_g100d.inc`: six canisters at the foot of the whole picture instead of the drawer; up and down change the series, the dock has eight words and the menu. `hint=0` hides the line that explains the keys.
- **Canisters for LUTs**: a colour for each series, the name, and three bands with the colours that the LUT gives to sky, leaves and skin. `tools/lut_tone.py` measures them and the words below the name; `tools/make_luts.py` appends the result to `MYLUTS.BIN` (older versions ignore it), `s9_bridge/gate_tables.py` makes `sim/gate_tables.inc` for the pack.
- **Another sound for the electronic shutter**, `s9_bridge/sound_g100d.c`: finds the camera's table of sounds by its form and points twelve entries at samples from `SHUTTER.SND` (`tools/make_sound.py`). Off by default, in memory only, no hook. Where the table is was derived from the G100; whether it is found on V1.5 is unknown until `PROBE.TXT` shows a line `SND=`.
- A LUT that cannot be read leaves the film that was there. The near edge of a canister's lid has no dark dots any more.
- Image 316,456 B, 39,872 B free after the scratch and sound buffers. Longest stretch without a look at the keys 4.7 M instructions (5.6 M in mod 6).
- Tests: `tests/test_gate.py` rewritten, `tests/test_sound.py` new.

## V0.913 mod 5 and mod 6 / Gate 0.3 and 0.4 (2026-12-28)

Verified on real DC-G100D V1.5 hardware (both Temporary RAM and Persistent Flash 1.51 -> 1.52 routes).

- A 92-byte loader in the flash starts `G100DLDR.BIN` from the card; updates need only new files on the card.
- Removed after tests on the camera: the hook at `0x04DBD87E` (soft light, halation; froze the camera when it was switched off after a photo), 17-point tables for stills (12 to 15 s a photo), `gate_view.inc` (flickered with the camera's own icons; a short DISP is the camera's own again).
- The panel opened with a list of films and LUTs on the left; the user's LUTs come first; fewer black-and-white films and duplicates in the lists.
- Nothing but the menu works outside the shooting screen or while recording (`gd_card_ok()`).

## V0.913 mod 4 / Gate 0.2 (2026-12-28, `standard` only)

Tested in the emulated camera only (80 tests on `standard`, 39 on `cache16`), not on a real one yet. `cache16` is byte for byte the mod 3 file and still says mod 3.

- **The old menu is gone from `standard`.** `sim/gate_main.c` with `gate_menu.inc` and `gate_rows.inc` replaces `ui.c` and `menu_g100d_port.c`: five pages of at most eight rows and the eight colours. No row for film variants, accent colour, touch, start-up line; old values of these in `NOVA.CFG` are read and written, not used, except the film variant. `gate_i18n.c` holds the messages. Of the bitmap fonts only the can lettering is packed (`asset_pack.keep_fonts`).
- **Three amounts of display in the live view**, `sim/gate_view.inc`: full (the camera's own, no code per frame), compact (exposure row, film, battery), picture (nothing until a dial or the half press). It works on the camera's own pixels at the buffer swap. Where the icons are is measured in 32x16 cells when the mode is chosen, nothing is hard-coded; what was not there then is shown. Always full while recording, outside shooting, in the EVF, or if the NOVA task stops. `view=` and `view_key=` in `NOVA.CFG`.
- `gate_port.py` applies all of this to the generated `plat` after `task_port.py`.
- **Fixed:** a tap of DISP was sometimes taken as a hold; the start-up line could stay switched off by an old setting.
- With `PROBE.REQ` on the card the camera's display is saved once as `OSD.BIN`; `python tools/osd_view.py OSD.BIN` makes a picture of it.
- Image 237,752 B (325,388 B in mod 3), 149,312 B left. After changing a text run `s9_bridge/gate_font.py` again: it collects the characters by itself.
- Tests: `tests/test_view.py`; the menu tests are in `tests/test_gate.py`.

## V0.913 mod 3 / Gate 0.1 (2026-12-28)

Tested in the emulated camera only (47 tests on `standard`, 39 on `cache16`), not on a real one yet.

Both editions:

- **Card.** Files are opened, read and written only while the camera shows its shooting screen (`0x06A41D8C == 1`), checked again before every block; the start waits for that screen without a time limit, so the settings are never replaced by defaults. Settings are saved after 5 s without input. A setting changed with a dial is saved too (the change used to be missed until another key was pressed).
- **Speed.** Nothing is drawn or baked while nothing changes, a film is baked once after the dial rests, bands above the menu are skipped. A film click takes about 1/8 of the instructions, an open menu at rest about 1/40 in the Gate panel. All times are estimates from instruction counts.

`standard` only (`-DGATE_UI`), called Gate on the screen:

- `s9_bridge/sim/gate_g100d.inc` replaces the quick bar: five rolls (a film or LUT with all its adjustments, kept as `roll0=` ... `roll4=` and `rollnow=` in `NOVA.CFG`; older versions ignore these lines), one fixed row of eleven words, drawn at 960x640 directly. DISP is decided when it is released: tap = full menu, held 300 ms = the picture without film. Opens after 400 ms.
- `s9_bridge/sim/gate_text.inc`, `s9_bridge/gate_font.py` -> `sim/gate_font.inc`: text from outlines (Barlow, Glow Sans SC; see `port/THIRD_PARTY_NOTICES.md`).
- `s9_bridge/sim/pick_g100d.inc`: choosing films and LUTs, shared with the quick bar of `cache16`.
- Tests: `tests/test_gate.py`, `tests/test_card.py`; `tests/test_quick.py` now runs on `cache16`.
- Room left in the image: 10,240 B (`standard`), 416 B (`cache16`).
- `design/ui2/` is the prototype of the whole interface (`build.py` makes one HTML file).
