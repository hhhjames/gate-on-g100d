'use strict'
/* The window of the toolbox. It talks to gate_toolbox.py on this computer and to nothing else. */
const KEY = location.hash.slice(1), $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)]
let lang = navigator.language.startsWith('zh') ? 'zh' : 'en', page = 'gate', st = null, root = '', busy = false
const t = (zh, en) => lang === 'zh' ? zh : en
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt()};`)

async function call(path, query = {}, { body, raw, get } = {}) {
  let r
  try {
    r = await fetch(`/api/${path}?` + new URLSearchParams(query), { method: get ? 'GET' : 'POST', headers: { 'X-Gate': KEY }, body })
  } catch {
    throw Error(t('工具箱已经关掉了，请重新打开。', 'The toolbox has been closed. Please open it again.'))
  }
  if (r.status === 403) throw Error(t('请从工具箱的图标打开这个窗口。', 'Please open this window from the toolbox itself.'))
  if (raw && r.headers.get('Content-Type').startsWith('audio')) return r.arrayBuffer()
  const j = await r.json()
  if (!j.ok) throw Error(j[lang] || j.zh || 'error')
  return j
}
const ask = (path, query) => call(path, query, { get: true })

let gone
function toast(text, bad) {
  const e = $('#toast')
  e.textContent = text
  e.className = 'show' + (bad ? ' bad' : '')
  clearTimeout(gone)
  gone = setTimeout(() => e.className = '', bad ? 6000 : 2600)
}
/** Runs what a button does; an error becomes a line at the bottom. */
const run = f => async (...a) => { try { await f(...a) } catch (e) { toast(e.message, true) } }

const card = () => st?.cards.find(c => c.root === root)
const ready = () => card()?.camera
const size = b => b >= 1e9 ? `${(b / 1e9).toFixed(1)} GB` : `${Math.round(b / 1e6)} MB`
const working = () => st?.job?.state === 'running'

// ---- the left side ----

const PAGES = { gate: ['更新', 'Update'], sounds: ['快门声', 'Shutter sounds'], luts: ['LUT', 'LUTs'], packs: ['固件包', 'Packages'], install: ['首次安装', 'First setup'], help: ['恢复与诊断', 'Restore and check'], app: ['片门 GATE', 'GATE, the app'] }

function rail() {
  $('#sub').textContent = t('工具箱', 'Toolbox')
  document.title = t('Gate 工具箱', 'Gate Toolbox')
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en'
  $('#nav').innerHTML = Object.entries(PAGES).map(([k, v]) => `<button data-page="${k}"${k === page ? ' aria-current="page"' : ''}>${t(...v)}</button>`).join('')
  $('#lang').textContent = t('English', '中文')
  side()
}
function side() {
  const c = card(), all = st?.cards || []
  const pick = all.length > 1 ? `<select aria-label="${t('SD 卡', 'SD card')}">${all.map(x => `<option value="${esc(x.root)}"${x.root === root ? ' selected' : ''}>${esc(x.root)} ${esc(x.label)}</option>`).join('')}</select>` : ''
  const html = !c ? `<b>${t('没有 SD 卡', 'No SD card')}</b>${t('用读卡器插上相机的卡', 'Insert the card with a card reader')}`
    : `${pick}<b>${c.gate ? esc(c.gate.name) : c.paused ? t('Gate 已停用', 'Gate is off') : t('没有 Gate', 'Gate is not on it')}</b>${esc(c.root)} ${esc(c.label)}${t('　剩余 ', ' · free ')}${size(c.free)}
      <div class="row"><button class="quiet" data-eject ${working() ? 'disabled' : ''}>${t('弹出', 'Eject')}</button></div>`
  if ($('#card').dataset.html !== html) $('#card').innerHTML = $('#card').dataset.html = html
}

// ---- pages ----

const logs = (kind, extra = '') => {
  const j = st?.job
  if (!j || !(Array.isArray(kind) ? kind : [kind]).includes(j.kind)) return '<div class="job"></div>'
  const p = j.part || {}
  const share = p.of && !p.wait ? Math.max(4, Math.round(p.at / p.of * 100)) : p.wait ? Math.round((1 - p.wait / p.of) * 100) : 0
  return `<div class="job">${j.state === 'running' ? `<div class="bar${share && !(p.of && p.at === 0 && !p.wait) ? '' : ' busy'}"><i style="width:${share || 30}%"></i></div>` : ''}
    <ul class="log">${j.lines.map(l => `<li class="${esc(l.kind)}">${esc(l[lang])}</li>`).join('')}</ul>${j.state === 'done' ? extra : ''}</div>`
}
const tick = (id, on, text, small = '', off = false) => `<label class="tick"><input type="checkbox" id="${id}"${on ? ' checked' : ''}${off ? ' disabled' : ''}><span>${text}${small ? `<small>${small}</small>` : ''}</span></label>`
const want = { luts: true, sounds: true, probe: false }

const VIEW = {
  gate() {
    const c = card(), fw = st.firmware, on = c?.gate, other = on && on.words !== fw.words, same = on && !other && on.name === fw.name && on.size === fw.size && on.inner === fw.inner
    const done = st.job?.kind === 'update' && st.job.state === 'done'
    const head = !c ? t('插入相机的 SD 卡', 'Insert the SD card of the camera') : !c.camera ? t('这张卡还没在相机里用过', 'This card has not been used in the camera yet') : done ? t('写好了', 'Done')
      : same ? t(`已经是 ${fw.name}`, `${fw.name} is on the card`) : other && on.name === fw.name ? (fw.words === 'en' ? t(`换成英文版 ${fw.name}`, `Change to the English edition of ${fw.name}`) : t(`换成中文版 ${fw.name}`, `Change to the Chinese edition of ${fw.name}`)) : on ? t(`更新到 ${fw.name}`, `Update to ${fw.name}`) : t(`把 ${fw.name} 写进卡里`, `Put ${fw.name} on the card`)
    const text = !c ? t('关机取卡，插进读卡器。这里会自己认出来。', 'Switch the camera off, take the card out and put it in a card reader. It shows up here by itself.')
      : !c.camera ? t('先在相机里格式化，拍一张照片，再插回来。', 'Format it in the camera, take a photo, then bring it back.')
        : done ? t('弹出卡，插回相机开机，顶部会显示“Gate 已就绪”。', 'Eject the card, put it back and switch the camera on. The top of the screen says that Gate is ready.')
          : t('照片不会动。换下来的版本和设置会备份在卡里，随时可以换回去。', 'Your photos stay as they are. The version and the settings that are replaced are kept on the card, so you can go back at any time.')
    return `<div class="hero"><div><h1>${head}</h1><p>${text}</p>
      ${c?.camera && !on && !done ? `<div class="note">${t('相机第一次用 Gate 时，只写卡还不够。', 'The first time, writing the card is not enough.')} <button class="act" data-page="install">${t('看首次安装', 'See first setup')}</button></div>` : ''}
      ${st.pack && c?.camera && !done ? `<p>${t(`上次写的是固件包“${esc(st.pack)}”。勾上下面两项，会换成你自己的。`, `The package “${esc(st.pack)}” was written last. Tick the first two to use your own instead.`)}</p>` : ''}
      <ul class="with">
        <li>${tick('w-luts', want.luts && st.luts, st.ownLuts ? t('我的 LUT', 'My LUTs') : t('自带的 112 款精选 LUT', 'The 112 LUTs that come with Gate'), st.ownLuts ? '' : st.defaultLuts ? t('柯达 CP200、富士 C200、Velvia 50、LUMIX 精选、哈苏、徕卡等 14 个系列，都有盒面', 'Kodak CP200, Fuji C200, Velvia 50, LUMIX Lab, Hasselblad, Leica and more: 14 series, each LUT with its box') : t('还没有打包过，在 LUT 页添加并打包', 'Not packed yet: add and pack them on the LUTs page'), !st.luts)}</li>
        <li>${tick('w-sounds', want.sounds, t('我的快门声', 'My shutter sounds'))}</li>
        <li>${tick('w-probe', want.probe, t('下次开机写一份诊断', 'Write a report at the next start'), t('开机会多等几秒，写进 PROBE.TXT', 'The start takes a few seconds longer; it goes to PROBE.TXT'))}</li>
      </ul>
      <div class="line words"><span>${t('相机上的文字', 'Words on the camera')}</span><div class="chips"><button data-words="zh" aria-pressed="${st.words === 'zh'}">中文</button><button data-words="en" aria-pressed="${st.words === 'en'}">English</button></div></div>
      ${other && !done ? `<p>${t('换语言版本后，自带 LUT 的名字也跟着换：收进片匣的和调过数值的那几款，要重新设一次。', 'The LUTs that come with Gate are called differently in the two editions: those in your case, and the values you gave them, have to be set once more.')}</p>` : ''}
      <div class="line"><button class="go" data-do="update" ${ready() && !working() ? '' : 'disabled'}>${same || done ? t('重新写入', 'Write again') : t('写入 SD 卡', 'Write to the card')}</button>
      ${done && c ? `<button class="act" data-eject>${t('弹出 SD 卡', 'Eject the card')}</button>` : ''}</div>
      ${logs('update')}</div><figure><img src="${t('screen.jpg', 'screen_en.jpg')}" alt="${t('Gate 在相机上的选片页', 'The film page of Gate on the camera')}"></figure></div>
      <section class="guides" aria-label="${t('操作教程与按键速查', 'Quick walkthrough and camera keys')}">
        <details class="guide"${!on ? ' open' : ''}>
          <summary>${t('小白 3 步快速上手（第一次用看这里）', '3-step beginner walkthrough (read first)')}</summary>
          <div class="guide-body"><ol>
            <li><b>${t('① 确认固件已激活：', '1. Activate Gate once: ')}</b>${t('同一台 G100D 只要在左侧「首次安装」激活一次（选「装进相机」固化后拔电池不掉；或选「先试一次」免刷闪存体验）。以后每次升级、换 LUT 都只需在本页点「写入 SD 卡」。', 'Run First setup once per camera (Flash keeps Gate across battery swaps; RAM try-mode reverts on battery removal). After that, only SD card files change.')}</li>
            <li><b>${t('② 相机内两项基础设置：', '2. Two camera settings: ')}</b>${t('插卡开机前或开机后，进松下原厂菜单把「照片格调」设为 <b>标准（Standard）</b>（否则色彩会叠双层曲线），并把 <b>Fn4</b> 保持为 <b>AF/AE LOCK</b>。', 'Set Panasonic Photo Style to <b>Standard</b> so colors stay calibrated, and keep <b>Fn4</b> on <b>AF/AE LOCK</b>.')}</li>
            <li><b>${t('③ 呼出 Gate 拍照：', '3. Open Gate and shoot: ')}</b>${t('正常开机 1 秒内屏幕顶部会轻闪「Gate 已就绪」。随时 <b>长按 DISP 键 0.4 秒</b> 即可弹出复古胶片库，实时取景直出！', 'At power-on the top chip confirms Gate is ready. <b>Hold DISP for 0.4 s</b> anytime to open the film shelf with live preview.')}</li>
          </ol></div>
        </details>
        <details class="guide">
          <summary>${t('G100D 机身按键速查（Gate 1.2）', 'Camera button cheat sheet (Gate 1.2)')}</summary>
          <div class="guide-body"><div class="cheat">
            <div><b>${t('长按 DISP：打开 Gate', 'Hold DISP: open Gate')}</b>${t('按住 0.4 秒。也可以在「显示 → 打开 Gate / 触发方式」改成别的键或短按', 'For 0.4 s. Another key or a short press can be chosen under Display')}</div>
            <div><b>${t('后拨轮、上下：换胶片', 'Rear dial, up and down: the next film')}</b>${t('左右键换系列，当前系列在顶部正中。停下来画面就跟着变', 'Left and right change the series; the one in use stands in the middle of the top line. The picture follows as soon as you rest')}</div>
            <div><b>${t('SET：就用这一款', 'SET: take this one')}</b>${t('胶片盒飞到右下角，其余都收起来。按住 SET 是放进或拿出「片匣」', 'Its box flies to the lower right corner and everything else leaves. Hold SET to put it into your case or take it out')}</div>
            <div><b>${t('前拨轮：调浓度、冷暖、对比……', 'Front dial: amount, warmth, contrast …')}</b>${t('屏幕下方那一行字。选中后用后拨轮或左右键调，刻度直接立在画面上', 'The words along the lower edge. Turn the value with the rear dial or left and right; the scale stands on the picture itself')}</div>
            <div><b>${t('短按 DISP：主菜单', 'Tap DISP: the menu')}</b>${t('左边是相机和它现在的状态，右边五个口袋是画面、拍摄、录像、显示、关于。在口袋里按住 DISP 可以看一眼实时画面', 'The camera and its state on the left, five pockets with the settings on the right. Inside a pocket, hold DISP to look at the picture')}</div>
            <div><b>${t('展示台上拨前拨轮：把相机转过来', 'Front dial on the stand: turn the camera round')}</b>${t('点一下线稿也行。背面的屏幕里是带着胶片的实时画面', 'Or tap the drawing. The screen on its back shows the live picture with the film in it')}</div>
            <div><b>${t('拍摄 → 创意拍法', 'Shoot → Creative shots')}</b>${t('车流、流水、星轨等八种，有对照图和步骤。按 SET 一次设好胶片、参数和实时减光；模式、快门、光圈、ISO 按提示自己拨', 'Eight recipes from light trails to star trails, with pictures and steps. SET sets the film, its values and LiveND; mode, shutter, aperture and ISO you dial as shown')}</div>
            <div><b>${t('Fn2：退一步', 'Fn2: one step back')}</b>${t('选片时是换回原来那款并关闭。Fn1 是和原图对比，在设置里是恢复默认', 'While choosing, back to the film from before. Fn1 compares with the original picture; in a setting it restores the default')}</div>
            <div><b>${t('触屏', 'Touch')}</b>${t('点系列名、点胶片、点下面的字都可以；手指停在一款胶片上就是收进片匣', 'Tap a series, a film or a word. Rest the finger on a film to put it into your case')}</div>
          </div></div>
        </details>
      </section>`
  },

  sounds() {
    return `<h1>${t('快门声', 'Shutter sounds')}</h1><p>${t('最多 8 个，在相机的 Gate 设置里切换。只替换电子快门的声音。', 'Up to 8, chosen in the settings of Gate. They replace the sound of the electronic shutter only.')}</p>
      <div id="list"></div><div id="more"></div><div id="cut"></div>
      <button class="drop" id="drop"><b>${t('添加自己的快门声', 'Add your own')}</b>${t('把录音拖到这里，或点一下选文件。mp3、wav、m4a、flac、ogg 都可以', 'Drop a recording here, or click to choose one: mp3, wav, m4a, flac, ogg')}</button>
      <input type="file" id="file" accept="audio/*,video/mp4,.m4a,.flac,.ogg,.opus" hidden>
      <div class="line" style="margin-top:26px"><button class="go" data-do="sounds" ${ready() && !working() ? '' : 'disabled'}>${t('写入 SD 卡', 'Write to the card')}</button><button class="act" data-do="own" hidden>${t('恢复自带的声音', 'Bring back the built-in ones')}</button></div>${logs('update')}`
  },

  luts() {
    return `<h1>${t('LUT 管理与打包', 'LUT Manager & Packer')}</h1><p>${t('插上相机 SD 卡后，上方会直接列出卡里现有的全部 LUT 与胶卷，支持一键移出或追加新 LUT（不丢失原卡内容）；下方是电脑本地 LUT 整理架，支持拖拽 .cube/.vlt/.3dl/ZIP 胶片包，以及上传图片制作复古低像素胶片盒面。', 'When a camera SD card is inserted, the top card shows every LUT currently on the card so you can inspect, remove, or append new ones without wiping existing LUTs. Below is your local PC LUT shelf with drag-and-drop and retro film-box cover art.')}</p>
      <div id="card-luts"></div>
      <section class="guides" aria-label="${t('LUT 管理教程', 'LUT walkthrough')}">
        <details class="guide">
          <summary>${t('傻瓜式教程：给 G100D 加 / 删 LUT 的 3 种最省心方法', 'Step-by-step guide: 3 easy ways to manage LUTs on G100D')}</summary>
          <div class="guide-body"><ol>
            <li><b>${t('方法 1 · 在本页直接增删 SD 卡里的 LUT（最推荐）：', 'Method 1 · Manage your SD card directly here (recommended): ')}</b>${t('插入 SD 卡后，上方「SD 卡里现有的 LUT」会自动读出卡中 MYLUTS.BIN 和根目录直读文件。点「×」或「移出整组」可随时清理不需要的胶片；从下方电脑架点「＋加到卡」或「追加到 SD 卡」即可把新 LUT 合并进卡（原卡旧版本自动备份到 BACKUP_LDR）。', 'Insert the SD card: the card panel above reads MYLUTS.BIN and direct-read root files automatically. Remove single LUTs or whole series in one click, or append new LUTs from the PC shelf below without losing what is already on the card.')}</li>
            <li><b>${t('方法 2 · 整包重打（最多 128 款 / 16 个系列）：', 'Method 2 · Full pack rebuild (up to 128 LUTs / 16 series): ')}</b>${t('把 .cube / .vlt / 文件夹 / ZIP 拖进下方虚线框，文件夹名就是相机里的系列名，文件名就是胶片名。点任意 LUT 的「盒面」可传图做复古胶片盒。最后点「用电脑库完整写入 SD 卡」。', 'Drop .cube / .vlt / folders / ZIP packs below. Subfolder names become camera series, filenames become LUT names. Click Box to set retro cover art, then click Pack & write to card.')}</li>
            <li><b>${t('方法 3 · 免打包直读 / 手机直传：', 'Method 3 · Zero-repack direct read / Phone OTG transfer: ')}</b>${t('出门没带电脑？把 8 字符短英文名的 .CUB 或 .VLT 文件（如 KODAK200.CUB）直接放进 SD 卡根目录或 \\LUTS\\ 文件夹，开机自动识别！安卓「片门 GATE」App 也支持用 USB-C 读卡器直接写卡。', 'Away from a PC? Drop an 8.3-named .CUB or .VLT file (e.g. KODAK200.CUB) straight into SD root or \\LUTS\\ and Gate auto-loads it on boot. The Android GATE app also writes directly via USB-C card reader.')}</li>
          </ol></div>
        </details>
      </section>
      <h2>${t('电脑本地 LUT 整理架', 'Local PC LUT Shelf')}</h2>
      <button class="drop" id="drop"><b>${t('添加 LUT 到电脑架', 'Add LUTs to PC shelf')}</b>${t('拖进来，或点一下选。.cube、.vlt、.3dl、文件夹、ZIP 胶片包都可以', 'Drop them here, or click to choose: .cube, .vlt, .3dl, folders, film packs (ZIP)')}</button>
      <input type="file" id="file" accept=".cube,.cub,.vlt,.3dl,.zip" multiple hidden>
      <input type="file" id="box-file" accept="image/*" hidden>
      <div id="gift"></div>
      <div class="line" style="margin:16px 0 20px"><label>${t('单个文件放进系列', 'Single files go to the series')}${t('　', ' ')}<input class="field" id="group" maxlength="20" value="${esc(group)}"></label><button class="quiet" data-folder="luts">${t('打开 LUT 文件夹', 'Open the LUT folder')}</button></div>
      <div class="line" style="margin-bottom:14px">
        ${ready() && cardLuts?.hasPack ? `<button class="go" data-do="cardadd" ${luts?.count && !working() ? '' : 'disabled'}>${t('追加到 SD 卡（保留卡内原有）', 'Append to SD card (keep existing)')}</button>` : ''}
        <button class="${ready() && cardLuts?.hasPack ? 'act' : 'go'}" data-do="pack" ${luts?.count && !working() ? '' : 'disabled'}>${ready() ? (cardLuts?.hasPack ? t('用下方电脑库完整覆盖 SD 卡', 'Overwrite SD card with PC shelf') : t('打包并写入 SD 卡', 'Pack and write to the card')) : t('打包为 MYLUTS.BIN', 'Pack MYLUTS.BIN')}</button>
      </div>
      ${logs(['luts', 'cardluts'])}<div id="list"></div>`
  },

  install() {
    return `<h1>${t('首次安装', 'First setup')}</h1><p>${t('每台相机只做一次。只适用于 <b>DC-G100D，机身固件 V1.5</b>。', 'Once per camera. Only for the <b>DC-G100D with firmware V1.5</b>.')}</p>
      <div class="ways">
        <button class="way" data-way="try" aria-pressed="${way === 'try'}"><b>${t('先试一次', 'Try it first')}</b>${t('只写内存，拔电池就恢复原样', 'Only in memory: gone when the battery is taken out')}</button>
        <button class="way" data-way="flash" aria-pressed="${way === 'flash'}"><b>${t('装进相机', 'Install')}</b>${t('写入一段 92 字节的引导程序，以后只换卡里的文件', 'Writes a 92 byte loader into the camera; after that only files on the card change')}</button>
      </div>${way === 'flash' ? `<div class="note">${t('写入时断电、拔卡，相机可能再也开不了机，目前没有别的办法救回来。请用充满的电池，不要赶时间。', 'If the power or the card goes away while the camera writes, it may never start again, and there is no other way to repair it. Use a full battery and take your time.')}</div>` : ''}
      ${way === 'flash' && !st.assets ? `<div class="note">${t('还缺三个升级文件（每个约 100 MB）。到本项目的 GitHub Release 页面（或上游 nova-on-g100d）下载 <b>flash-assets-v1.5.zip</b>，把里面的 key、loader、restore 三个文件夹放进：', 'Three updater files (about 100 MB each) are missing. Download <b>flash-assets-v1.5.zip</b> from the GitHub Releases page of this project (or upstream nova-on-g100d), and put its folders key, loader and restore into:')}<br>${esc(st.assetsFolder)}　<button class="act" data-folder="assets">${t('打开文件夹', 'Open the folder')}</button></div>` : ''}
      <ol class="steps">${steps().map((s, i) => `<li class="${i === step ? 'on' : i < step ? 'past' : ''}"><h3><button data-step="${i}">${s[0]}</button></h3>${i === step ? s[1]() : ''}</li>`).join('')}</ol>`
  },

  help() {
    const c = card()
    const row = (title, text, button) => `<div class="pair"><p><b>${title}</b>${text}</p>${button}</div>`
    return `<h1>${t('恢复与诊断', 'Restore and check')}</h1><p>${t('除了“彻底恢复原厂”，都只动卡里的文件，随时可以再换回来。', 'Except for the factory firmware, these only change files on the card and can be undone at any time.')}</p>
      ${row(t('换回上一版', 'Go back one version'), c?.previous ? t(`卡里备份着 ${esc(c.previous.name)}，连同当时的设置一起换回来。`, `${esc(c.previous.name)} is kept on the card, with the settings it had.`) : t('更新过一次后，卡里才会有上一版。', 'There is an earlier version on the card after the first update.'),
      `<button class="act" data-do="swap" ${c?.previous && !working() ? '' : 'disabled'}>${t('换回去', 'Go back')}</button>`)}
      ${c?.before?.length ? row(t('换回原来的 LUT 和快门声', 'Go back to the earlier LUTs and sounds'), t('上次写入时换下来的，还在卡里。', 'What was replaced last is still on the card.'), `<button class="act" data-do="looks" ${working() ? 'disabled' : ''}>${t('换回去', 'Go back')}</button>`) : ''}
      ${c?.paused ? row(t('重新启用 Gate', 'Switch Gate on again'), t('卡里的 Gate 现在是停用的。', 'Gate is on the card, but switched off.'), `<button class="act" data-do="resume">${t('启用', 'Switch on')}</button>`)
        : row(t('暂时用原厂系统', 'Use the camera without Gate'), t('卡里的 Gate 改个名字，相机开机就是原厂的样子。', 'The file is renamed, and the camera starts as it left the factory.'), `<button class="act" data-do="pause" ${c?.gate && !working() ? '' : 'disabled'}>${t('停用', 'Switch off')}</button>`)}
      ${row(t('彻底恢复原厂', 'Restore the factory firmware'), t('把相机里的引导程序也去掉，机身写回松下 V1.5。会改写相机，请用充满的电池。', 'Removes the loader from the camera as well and writes Panasonic V1.5 back. This writes to the camera: use a full battery.'),
      `<button class="act" data-sure="restore" ${ready() && st.assets && !working() ? '' : 'disabled'}>${t('准备恢复卡', 'Prepare the card')}</button>`)}
      ${st.job?.kind === 'flash' ? logs('flash', `<div class="note">${t('弹出卡，插回相机，正常开机，按回放键，屏幕问要不要更新到 1.53 时选“是”。等它自己重启，中途不要碰相机。完成后删掉卡里的 G100DV15.bin。', 'Eject the card, put it in the camera, switch on, press the playback key and confirm the update to 1.53. Wait until it restarts by itself and do not touch the camera. Then delete G100DV15.bin from the card.')}</div>`) : ''}
      ${row(t('诊断', 'Report'), c?.probe ? t('卡里有一份诊断。', 'There is a report on the card.') : t('在“更新”页勾选写诊断，相机开一次机，再把卡插回来。', 'Tick the report on the update page, start the camera once, then bring the card back.'),
      `<button class="act" data-do="probe" ${c?.probe ? '' : 'disabled'}>${t('查看', 'Show')}</button>`)}<div id="probe"></div>`
  },

  packs() {
    if (pk.view === 'make') return makeView()
    if (pk.view === 'open') return packView()
    return `<h1>${t('固件包', 'Packages')}</h1><p>${t('把 Gate、你挑的 LUT 和快门声合成一个文件。发给别人，或者做几套自己换着用。', 'Gate, the LUTs and the sounds you choose, in one file. Give it to others, or make a few sets for yourself.')}</p>
      <button class="go" data-pk="make">${t('做一个固件包', 'Make a package')}</button>
      <button class="drop" id="drop"><b>${t('打开别人做的包', 'Open a package')}</b>${t('把 ZIP 拖到这里，或点一下选文件。先看里面有什么，再决定装不装', 'Drop the ZIP here, or click to choose it. You see what is in it before anything is written')}</button>
      <input type="file" id="file" accept=".zip" hidden><div id="list"></div><div class="job"></div>`
  },

  app() {
    return `<div class="hero app"><div><h1>${t('片门 GATE', 'GATE, the app')}</h1><p>${t('和这个工具箱同一位作者做的安卓应用。修 RAW、装胶片、写相机手帐。', 'An Android app by the author of this toolbox: RAW developing, films, and a diary for your camera. In Chinese.')}</p>
      <ul class="points"><li><b>${t('同一套胶片', 'The same films')}</b>${t('片门自带的 29 款已经放进工具箱。相机里看着它拍，回到手机用同一款冲 RAW。', 'Its 29 films are in this toolbox. See them in the camera while you shoot, and develop the RAW with the same film on the phone.')}</li>
      <li><b>${t('一个文件，两头都能用', 'One file for both')}</b>${t('做固件包时附上 LUT 原文件，手机上的片门在胶片库里点“导入”，就能收进去。', 'Put the LUT files into a package, and the film library of the app can import the same ZIP.')}</li>
      <li><b>${t('手机直传 LUT 到 G100D', 'Send LUTs straight from phone to G100D')}</b>${t('出门不带电脑，在片门胶片库选「传给 G100D 相机」，插上 USB-C 读卡器或相机 PC 存储模式，一键写出免打包 .CUB 到 SD 卡根目录。', 'No laptop needed: choose “Send to G100D” in GATE’s film library and write ready-to-load 17³ .CUB files straight to the SD card via USB-C.')}</li>
      <li><b>${t('你的 G100D 也在里面', 'Your G100D is in it')}</b>${t('一台能转着看的三维机身，还能印成这样的海报。', 'As a body in 3D that you can turn, and as a poster like this one.')}</li></ul>
      <div class="line"><button class="go" data-do="films" ${luts && !luts.films ? 'disabled' : ''}>${luts && !luts.films ? t('29 款胶片已经在我的 LUT 里', 'The 29 films are in my LUTs') : t('把 29 款胶片加进我的 LUT', 'Add the 29 films to my LUTs')}</button>${luts && !luts.films ? `<button class="act" data-page="luts">${t('去 LUT 页看看', 'Open LUTs')}</button>` : ''}${st.appLink ? `<button class="act" data-do="app">${t('去看片门', 'See the app')}</button>` : ''}</div>
      <p class="fine">${t('需要 Android 11 以上。品牌与型号仅作客观说明，片门与各厂商无关。', 'Needs Android 11 or later. Brands and models are named for description only; the app has no connection with the makers.')}</p></div>
      <figure><img src="poster.jpg" alt="${t('片门印的 DC-G100D 海报', 'A poster of the DC-G100D, printed by the app')}"></figure></div>`
  },
}

// ---- packages ----

const pk = { view: 'list', list: null, open: null, name: '', author: null, note: '', off: new Set(), quiet: new Set(), share: false, sure: false, files: true }
const back = () => `<button class="quiet back" data-pk="list">← ${t('全部固件包', 'All packages')}</button>`
const sep = () => t('　', ' · ')
const counts = p => [p.nLuts && t(`${p.nLuts} 个 LUT`, `${p.nLuts} LUTs`), p.nSounds && t(`${p.nSounds} 个快门声`, `${p.nSounds} sounds`), size(p.size)].filter(Boolean).join(sep())
const whose = p => p.shareable ? t('可以分享', 'May be shared') : t('自己用', 'Private')
function drawPacks() {
  const e = $('#list')
  if (!e || !pk.list || pk.view !== 'list') return
  e.innerHTML = pk.list.length ? `<ol class="packs">${pk.list.map(p => `<li><button data-open="${esc(p.file)}"><span class="strip">${(p.bands.length ? p.bands.slice(0, 6) : [[]]).map(b => can(b)).join('')}</span><span><b>${esc(p.name)}</b><small>${[esc(p.author), esc(p.gate), counts(p)].filter(Boolean).join(sep())}</small></span><em>${whose(p)}</em></button></li>`).join('')}</ol>` : ''
}
const fitOf = g => g.luts.filter(l => !l.unfit)
const chosen = () => (luts?.groups || []).flatMap(fitOf).filter(l => !pk.off.has(l.file))
function makeView() {
  if (!luts || !sound) return ''
  const n = chosen(), usable = luts.groups.map(g => ({ name: g.name, luts: fitOf(g) })).filter(g => g.luts.length)
  const series = usable.filter(g => g.luts.some(l => !pk.off.has(l.file))).length, own = n.filter(l => l.private).length, snd = sound.items.filter(s => !pk.quiet.has(s.id)).length
  const many = n.length > luts.most || series > luts.mostGroups
  return `${back()}<h1>${t('做一个固件包', 'Make a package')}</h1>
    <div class="form"><label>${t('名字', 'Name')}<input class="field" id="pk-name" maxlength="30" value="${esc(pk.name)}"></label><label>${t('作者', 'Author')}<input class="field" id="pk-author" maxlength="30" value="${esc(pk.author ?? st.author)}"></label>
    <label class="wide">${t('一句话说明', 'One line about it')}<input class="field" id="pk-note" maxlength="80" value="${esc(pk.note)}"></label></div>
    <h2>LUT<small>${t(`选了 ${n.length} 个`, `${n.length} chosen`)}</small>${luts.world ? `<button class="quiet" data-do="world">${t('加入精选 112 款 LUT', 'Add the 112 selected LUTs')}</button>` : ''}${luts.films ? `<button class="quiet" data-do="films">${t('加入片门的 29 款胶片', 'Add the 29 films of GATE')}</button>` : ''}</h2>
    ${many ? `<div class="note">${t(`相机里最多放 ${luts.most} 个 LUT、${luts.mostGroups} 个系列，请去掉一些。`, `The camera has room for ${luts.most} LUTs in ${luts.mostGroups} series. Please leave some out.`)}</div>` : ''}
    ${usable.map(g => { const on = g.luts.filter(l => !pk.off.has(l.file)).length; return `<div class="series"><button data-group="${esc(g.name)}" title="${on === g.luts.length ? t('全不选', 'Choose none') : t('全选', 'Choose all')}">${esc(g.name || t('没有分组', 'No series'))}<small>${on}/${g.luts.length}</small></button><div>${g.luts.map(l => `<button class="pick" data-pick="${esc(l.file)}" aria-pressed="${!pk.off.has(l.file)}">${boxThumb(l.box, measured(g.name, l)?.bands)}<span>${esc(l.name)}</span></button>`).join('')}</div></div>` }).join('')}
    <button class="drop slim" id="drop">${luts.count ? t('还想加别的？把 LUT 文件、文件夹或胶片包拖到这里', 'Something else? Drop LUT files, folders or film packs here') : t('还没有 LUT。把 LUT 文件、文件夹或胶片包拖到这里', 'There are no LUTs yet. Drop LUT files, folders or film packs here')}</button><input type="file" id="file" accept=".cube,.cub,.vlt,.3dl,.zip" multiple hidden>
    <h2>${t('快门声', 'Shutter sounds')}<small>${t(`选了 ${snd} 个`, `${snd} chosen`)}</small><button class="quiet" data-page="sounds">${t('去添加和修改', 'Add or change')}</button></h2>
    <div class="chips">${sound.items.map(s => `<button data-quiet="${esc(s.id)}" aria-pressed="${!pk.quiet.has(s.id)}">${esc(s.name)}</button>`).join('')}</div>
    <h2>${t('给谁用', 'Who is it for')}</h2>
    <div class="ways"><button class="way" data-share="0" aria-pressed="${!pk.share}"><b>${t('自己用', 'For me')}</b>${t('包上会写明“自己用”', 'The package says that it is private')}</button>
    <button class="way" data-share="1" aria-pressed="${pk.share}"><b>${t('分享给别人', 'For others')}</b>${t('可以原样转给别人，不能出售', 'It may be passed on as it is, but not sold')}</button></div>
    ${pk.share ? `<div class="note">${own ? t(`选中的 LUT 里有 ${own} 个来自写着“自用”的胶片包，不能转给别人。`, `${own} of the chosen LUTs come from a pack marked “private” and cannot be passed on.`) + ` <button class="act" data-do="unpick">${t('去掉它们', 'Leave them out')}</button>` : t('厂商官网下载的 LUT 一般只许自己用。放进来的应该是你自己做的，或者写明可以转给别人的。', 'LUTs from the makers of cameras are usually for your own use only. What goes in should be your own work, or say that it may be passed on.')}</div>${tick('pk-sure', pk.sure, t('里面的 LUT 和录音，我可以转给别人', 'I may pass on the LUTs and recordings in it'))}` : ''}
    ${n.length ? `<div style="margin:14px 0 24px">${tick('pk-files', pk.files, t('附上 LUT 原文件', 'Put the LUT files in as well'), t('手机上的片门 GATE 能直接导入，别的软件也能用', 'The phone app GATE can import the package, and other programs can use them'))}</div>` : '<div style="margin-bottom:24px"></div>'}
    <button class="go" data-do="make" ${(n.length || snd) && !many && !(pk.share && (own || !pk.sure)) && !working() ? '' : 'disabled'}>${t('做成固件包', 'Make it')}</button>${logs('pack')}`
}
function packView() {
  const p = pk.open, c = card(), done = st.job?.kind === 'packcard' && st.job.state === 'done' && st.job.result.file === p?.file
  if (!p) return back()
  const groups = [...new Set(p.luts.map(l => l.group))]
  return `${back()}<h1>${esc(p.name)}</h1><p>${[p.author && esc(p.author), esc(p.made), whose(p)].filter(Boolean).join(sep())}${p.note ? `<br>${esc(p.note)}` : ''}</p>
    <p><b>${esc(st.firmware.name)}</b>${sep()}${counts(p)}</p>
    ${p.same ? '' : `<div class="note">${t(`包里的固件（${esc(p.gate)}）和工具箱自带的不一样，不会用它。写进卡里的是工具箱自带的 ${esc(st.firmware.name)}，加上包里的 LUT 和快门声。`, `The firmware in this package (${esc(p.gate)}) is not the one of this toolbox and will not be used. The card gets ${esc(st.firmware.name)} from the toolbox, with the LUTs and sounds of the package.`)}</div>`}
    ${c?.camera && !c.gate && !done ? `<div class="note">${t('相机第一次用 Gate 时，只写卡还不够。', 'The first time, writing the card is not enough.')} <button class="act" data-page="install">${t('看首次安装', 'See first setup')}</button></div>` : ''}
    <div class="line"><button class="go" data-do="putpack" ${ready() && !working() ? '' : 'disabled'}>${t('写入 SD 卡', 'Write to the card')}</button>${p.files || p.nSounds ? `<button class="act" data-do="takepack">${!p.files ? t('收进我的快门声', 'Add to my sounds') : !p.nSounds ? t('收进我的 LUT', 'Add to my LUTs') : t('收进我的 LUT 和快门声', 'Add to my LUTs and sounds')}</button>` : ''}<button class="act" data-folder="packs">${t('打开所在文件夹', 'Open its folder')}</button><button class="quiet" data-drop="${esc(p.file)}">${t('移走', 'Remove')}</button></div>
    ${logs('packcard', `<div class="note good">${t('写好了。弹出卡，插回相机。LUT 在胶片页的新系列里，快门声在 Gate 设置里选。', 'Done. Eject the card and put it back. The LUTs are new series on the film page; the sound is chosen in the settings of Gate.')} <button class="act" data-eject>${t('弹出 SD 卡', 'Eject the card')}</button></div>`)}
    ${p.files ? `<p class="phone">${t('手机上也能用：把这个 ZIP 存到手机，在片门 GATE 的胶片库点“导入”，选它。', 'For the phone too: save this ZIP there and import it in the film library of the app GATE.')} <button class="quiet" data-page="app">${t('片门是什么', 'What is GATE?')}</button></p>` : ''}
    ${groups.map(g => `<h2>${esc(g)}</h2><div class="luts">${p.luts.filter(l => l.group === g).map(l => `<article class="lut">${boxThumb(l.box, l.bands)}<span>${esc(l.name)}<small>${words(l.code)}</small></span></article>`).join('')}</div>`).join('')}
    ${p.sounds.length ? `<h2>${t('快门声', 'Shutter sounds')}</h2><ol class="sounds heard">${p.sounds.map((s, i) => `<li><span class="n">${i + 1}</span><span>${esc(s.name)}</span><canvas data-wave="${i}"></canvas><small>${s.ms} ms</small><span class="play"><button data-hear="${i}" data-part="whole">${t('单张', 'Single')}</button><button data-hear="${i}" data-part="burst">${t('连拍', 'Burst')}</button></span></li>`).join('')}</ol>` : ''}`
}
async function openPack(p) {
  pk.open = p
  pk.view = 'open'
  pk.list = null
  if (page !== 'packs') { page = 'packs'; rail() }
  show()
}
async function readPack(file) {
  if (!file) return
  small(file)
  if (!/\.zip$/i.test(file.name)) throw Error(t('固件包是一个 ZIP 文件。', 'A package is a ZIP file.'))
  await openPack(await call('packs/open', {}, { body: await file.arrayBuffer() }))
}

// ---- first setup ----

let way = 'try', step = 0
const keys = '<span class="keys">Fn4</span> + <span class="keys">WB</span> + <span class="keys">DISP</span>'
const next = (text = t('下一步', 'Next'), off = false) => `<button class="act" data-step="${step + 1}"${off ? ' disabled' : ''}>${text}</button>`
const list = (...a) => `<ul>${a.map(x => `<li>${x}</li>`).join('')}</ul>`
const jobDone = (kind, test = () => true) => st.job?.kind === kind && st.job.state === 'done' && st.job.at === step && test(st.job.result)

function steps() {
  const service = [t('进入工程模式，连上电脑', 'Start the service mode and connect the camera'), () => list(
    t('把相机电源拨到 <b>OFF</b>，用数据线把相机 USB-C 口接到电脑（建议接主板后置 USB 口，避免劣质集线器掉线）。', 'Switch the camera <b>OFF</b> and plug the USB-C cable directly into the PC.'),
    t(`用左手同时按住 ${keys} 三个键不放，右手把电源开关拨到 <b>ON</b>，等 1 秒松手。此时相机屏幕会保持黑屏或亮绿灯，这正是正常的工程模式。`, `Hold ${keys} together, switch power <b>ON</b>, wait 1 s and release. A blank screen / green LED is normal in service mode.`),
    t('<b>电脑首次连接需装驱动（仅做一次）：</b>打开 Zadig → 顶部 Options 勾 <i>List All Devices</i> → 下拉选 <b>04DA:2370</b>（注意：切勿选 04DA:2372，那是读卡器模式）→ 右侧选 <b>WinUSB</b> → 点 Install Driver。下方小点变绿并显示「看到相机了」即可下一步。', '<b>First time on Windows only:</b> open Zadig → Options → <i>List All Devices</i> → pick <b>04DA:2370</b> (never 04DA:2372) → choose <b>WinUSB</b> → Install Driver. Proceed once the dot below turns green.'))
    + `<p><i class="dot" id="usb"></i><span id="usb-text">${t('还没看到相机', 'The camera is not there yet')}</span></p>${next()}`]
  const write = (what) => () => {
    const r = st.job?.kind === 'usb' && st.job.at === step ? st.job : null, wait = r?.part?.wait, more = r?.state === 'done' && r.result.state === 'reboot_required', ok = r?.state === 'done' && r.result.state === 'installed'
    return list(t('新版已优化 USB 时序，<b>一次连接即可全部写入完成</b>（无需反复重启 4 轮 / 2 轮）；写入前会安静倒计时 90 秒让连接稳下来，若中途意外断开也支持自动断点续传。', 'Upgraded USB pacing finishes <b>all writes in one single session</b> (no multi-round reboots!). A 90 s settle countdown runs first, and interrupted sessions still resume automatically.'), t('这里只写临时内存（RAM），不碰闪存芯片；任何异常只需拔下电池就会 100% 恢复原厂。', 'This touches volatile RAM only, never Flash; removing the battery always restores factory state.'))
      + (more ? `<div class="note good">${t(`本轮完成！由于中途只写了一部分，请做这 3 步续传：① 电源拨到 OFF（<b>绝对不要拔电池</b>）；② 重新按住 ${keys} 不放把电源拨回 ON；③ 回到这里点「继续写入」。`, `Partial round saved! ① Switch OFF (<b>keep battery in</b>); ② hold ${keys} and switch ON again; ③ click Continue.`)}</div>` : '')
      + (r?.state === 'failed' ? `<div class="note">${t(`连接中断没关系，已写入的进度都还在！请把开关拨到 OFF（<b>不拔电池</b>），重新按住 ${keys} 拨到 ON，再点「重试」。`, `Safe to retry — progress is preserved! Switch OFF (<b>keep battery in</b>), hold ${keys} and switch ON, then click Try again.`)}</div>` : '')
      + `<div class="line">${ok ? next() : `<button class="go" data-usb="${what}" ${working() ? 'disabled' : ''}>${wait ? t(`等待 ${wait} 秒`, `Waiting ${wait} s`) : r?.state === 'running' ? t('正在写', 'Writing') : more ? t('继续写入', 'Continue') : r?.state === 'failed' ? t('重试', 'Try again') : t('开始一次写入', 'Write in one session')}</button>`}${wait ? `<button class="act" data-do="cancel">${t('取消', 'Cancel')}</button>` : ''}</div>` + (r ? logs('usb') : '')
  }
  const make = (id, version) => () => list(t('把相机的 SD 卡从机身取出，插进电脑读卡器（确保左侧卡片栏已显示你的 SD 卡盘符）。', 'Put the camera SD card into a PC card reader until it appears in the left sidebar.'), t('松下升级程序只认根目录里唯一的升级文件，工具箱会自动把原有的 .bin 暂存到 BACKUP_GATE，你的照片和录像绝对不会动。', 'Panasonic requires a single updater .bin in the root: other .bin files are safely moved to BACKUP_GATE. Photos are untouched.'))
    + `<div class="line"><button class="go" data-flash="${id}" ${ready() && st.assets && !working() ? '' : 'disabled'}>${t(`写入 ${version} 升级文件`, `Write the ${version} file`)}</button>${jobDone('flash') ? next() : ''}</div>${st.job?.kind === 'flash' && st.job.at === step ? logs('flash') : ''}`
  const gate = [t('写入 Gate 固件与 LUT', 'Put Gate on the card'), () => list(t('把 SD 卡插回电脑读卡器，点下方按钮把 Gate 1.2 固件（含 43 款内置经典胶片）写进 SD 卡。写完后点左下角「弹出」。', 'Insert the SD card into the card reader, click below to write Gate 1.2 (plus built-in films), then eject safely.'))
    + `<div class="line"><button class="go" data-do="update" ${ready() && !working() ? '' : 'disabled'}>${t('写入 SD 卡', 'Write to the card')}</button>${jobDone('update') ? next() : ''}</div>${st.job?.kind === 'update' && st.job.at === step ? logs('update') : ''}`]
  const ends = text => [t('完成！开始拍照', 'Done! Start shooting'), () => `<p>${text}</p>`]
  const prepare = (...more) => [t('第 1 步 · 核对相机状态', 'Step 1 · Check the camera'), () => list(t('开机进松下原厂菜单 → 扳手设置 → 版本显示，确认机身型号为 <b>DC-G100D</b> 且机身固件为 <b>Ver 1.5</b>。', 'Verify in Panasonic Menu → Wrench → Version Display: model <b>DC-G100D</b>, body firmware <b>Ver 1.5</b>.'), t('顺手改好 3 项原厂设置：① 照片格调选 <b>标准（Standard）</b>；② 自定义 → Fn 按钮设置 → <b>Fn4 设为 AF/AE LOCK</b>；③ 经济模式 / 休眠设为 <b>关闭</b>。', 'Set 3 stock options: ① Photo Style = <b>Standard</b>; ② Custom → Fn4 = <b>AF/AE LOCK</b>; ③ Economy / Sleep = <b>OFF</b>.'), ...more) + next()]
  if (way === 'try') return [prepare(), gate, service, [t('一次写入内存（免刷闪存）', 'Write to memory (1 session)'), write('ram')],
    ends(t('全部写完！请拔掉 USB 线，电源开关拨到 OFF 再拨回 ON（<b>不要拔电池</b>）。屏幕顶部闪出「Gate 已就绪」后，<b>长按 DISP 键 0.4 秒</b> 即可弹出胶片库！体验满意后可随时切到「装进相机」固化。', 'Unplug USB, switch OFF then ON (<b>keep battery in</b>). Once the top chip shows Gate is ready, <b>hold DISP 0.4 s</b> to open the film shelf!'))]
  const update = (version, start) => [t(`在相机里更新到 ${version}`, `Update the camera to ${version}`), () => list(...start, t(`屏幕会弹出「是否要将固件版本更新到 Ver.${version}？」，选 <b>是</b> 并按 MENU/SET 确认。`, `When prompted to update to Ver.${version}, select <b>Yes</b> and press MENU/SET.`), t('等待进度条走完并自动重启（约 1–2 分钟）。<b>期间绝对不要关机、拔电池或拔卡！</b>', 'Wait for the progress bar and automatic reboot (~1–2 min). <b>Never power off or pull battery/card!</b>'), t('<b>常见排查：按回放键没弹窗怎么办？</b>① 先半按一下快门退出提示再按回放；② 检查卡是否在相机里格式化过且根目录没有多余 .bin；③ 确认电池满格。', '<b>Troubleshooting: no prompt on Playback?</b> ① Half-press shutter once then press Playback again; ② ensure only G100DV15.bin is in SD root and card was formatted in-camera; ③ check full battery.')) + next(t('相机已经重启，一切正常', 'It has restarted and works'))]
  return [prepare(t('电池必须<b>满电 4 格</b>，SD 卡提前在相机内格式化并拍 1 张测试照片。', 'Battery must be <b>full (4 bars)</b>; format the SD card in-camera and take 1 test shot.'), tick('risk', risk, t('我已确认电量满格，并知晓刷写闪存期间断电可能导致相机无法开机', 'I confirmed a full battery and understand power loss during Flash write can brick the camera'))),
    [t('准备 SD 卡（1.51 钥匙包）', 'Prepare the card (1.51)'), make('key', '1.51')], service, [t('一次写入临时公钥', 'Write key to memory (1 session)'), write('key')],
    update('1.51', [t('先在电脑安全弹出（无需拔卡，卡本来就在相机里），然后拔掉 USB 线。<b>注意：不要关机，不要拔电池！</b>', 'Unplug the USB cable. <b>Do not switch off and do not remove the battery!</b>'), t('直接按机身背后的 <b>▶ 回放键</b>。', 'Press the <b>Playback (▶)</b> button directly.')]),
    [t('准备 SD 卡（1.52 引导包）', 'Prepare the card (1.52)'), make('loader', '1.52')],
    update('1.52', [t('把写好 1.52 的 SD 卡插回相机，<b>正常拨到 ON 开机</b>（这次不用按组合键进工程模式）。', 'Insert the 1.52 SD card and <b>power ON normally</b> (no service key combo).'), t('按机身背后的 <b>▶ 回放键</b>。', 'Press the <b>Playback (▶)</b> button.')]), gate,
    ends(t('大功告成！把写好 Gate 的 SD 卡插回相机正常开机，顶部闪出「Gate 已就绪」后<b>长按 DISP 0.4 秒</b>即可呼出胶片库！以后升级、换 LUT、换快门声只需在电脑改 SD 卡文件，永远不用再动机身。', 'All set! Put the card back and power on normally: hold DISP 0.4 s to open Gate. From now on, only SD card files ever change.'))]
}
let risk = false

// ---- sounds ----

let sound = null, clip = null, group = '我的 LUT', luts = null, cardLuts = null
const audio = { ctx: null, src: null }
async function play(data) {
  audio.ctx ||= new AudioContext({ sampleRate: 48000 })
  await audio.ctx.resume()
  let b = data
  if (data instanceof ArrayBuffer) b = await audio.ctx.decodeAudioData(data)
  else { b = audio.ctx.createBuffer(1, data.length, 48000); b.copyToChannel(data, 0) }
  try { audio.src?.stop() } catch { }
  audio.src = audio.ctx.createBufferSource()
  audio.src.buffer = b
  audio.src.connect(audio.ctx.destination)
  audio.src.start()
}
/** A canvas in the pixels of the screen. */
function paint(e) {
  const k = devicePixelRatio || 1, w = e.clientWidth, h = e.clientHeight
  e.width = w * k
  e.height = h * k
  const c = e.getContext('2d')
  c.scale(k, k)
  return [c, w, h]
}
const waves = () => $$('#list canvas').forEach((e, i) => bars(e, sound.items[i].peaks))
function bars(e, p) {
  const [c, w, h] = paint(e), n = Math.floor(w / 3)
  c.fillStyle = '#f3f4ef'
  for (let x = 0; x < n; x++) {
    const v = Math.max(...p.slice(Math.floor(x * p.length / n), Math.floor((x + 1) * p.length / n) + 1)), y = Math.max(1, v / 100 * h)
    c.globalAlpha = v ? .85 : .16
    c.fillRect(x * 3, (h - y) / 2, 2, y)
  }
}
function drawSounds() {
  const e = $('#list')
  if (!e || !sound) return
  const b = (part, text) => `<button data-play="${part}">${text}</button>`
  e.innerHTML = `<ol class="sounds">${sound.items.map((s, i) => `<li data-id="${esc(s.id)}"><span class="n">${i + 1}</span><input value="${esc(s.name)}" maxlength="19" aria-label="${t('名字', 'Name')}"><canvas></canvas><small>${s.ms.whole} ms</small>
    <span class="play">${b('whole', t('单张', 'Single'))}${b('burst', t('连拍', 'Burst'))}</span>
    <span class="edit"><button data-move="-1" title="${t('上移', 'Up')}" ${i ? '' : 'disabled'}>↑</button><button data-move="1" title="${t('下移', 'Down')}" ${i < sound.items.length - 1 ? '' : 'disabled'}>↓</button><button data-remove title="${t('删除', 'Remove')}">×</button></span></li>`).join('')}</ol>`
  $('[data-do=own]').hidden = sound.items.filter(s => s.own).length >= 4
  const full = sound.items.length >= sound.most
  $('#drop').hidden = !!clip || full
  $('#more').innerHTML = sound.more.length && !clip && !full ? `<div class="line chips"><span>${t('片门里的真机录音，点一下加入', 'Real cameras recorded for the app GATE: click to add')}</span>${sound.more.map(m => `<button data-more="${m.n}">${esc(m.name)}</button>`).join('')}</div>` : ''
  waves()
}

async function openClip(file) {
  if (sound.items.length >= sound.most) throw Error(t('已经有 8 个了，先删掉一个。', 'There are 8 already. Remove one first.'))
  if (file.size > 60e6) throw Error(t('文件太大，请先剪短。', 'The file is too large. Please cut it first.'))
  let b
  try { b = await new OfflineAudioContext(1, 1, 48000).decodeAudioData(await file.arrayBuffer()) } catch { throw Error(t('读不出这个文件里的声音。', 'There is no sound in this file that can be read.')) }
  const x = new Float32Array(b.length)
  for (let c = 0; c < b.numberOfChannels; c++) { const d = b.getChannelData(c); for (let i = 0; i < x.length; i++) x[i] += d[i] / b.numberOfChannels }
  const shots = onsets(x)
  clip = { x, shots, at: shots[0] ?? 0, name: file.name.replace(/\.[^.]*$/, '').replace(/^\d+\s*[-_. ]\s*/, '').trim(), speaker: true, span: 48000 * .5 }
  drawClip()
  drawSounds()
  $('#cut').scrollIntoView({ block: 'nearest' })
}
/** Where a shutter goes off: the level jumps far above what was there just before. */
function onsets(x) {
  const n = 240, e = new Float32Array(Math.floor(x.length / n)), out = []
  let top = 0
  for (let i = 0; i < e.length; i++) { let s = 0; for (let k = i * n; k < (i + 1) * n; k++) s += x[k] * x[k]; e[i] = Math.sqrt(s / n); top = Math.max(top, e[i]) }
  let last = -1e9
  for (let i = 0; i < e.length; i++) {
    let before = 0
    for (let k = Math.max(0, i - 8); k < i; k++) before += e[k] / 8
    if (e[i] > top * .16 && e[i] > before * 3.2 && i - last > 80) {
      let k = i, quiet = Infinity                       // back to where it rises out of the silence before it
      for (let j = Math.max(0, i - 60); j < i - 4; j++) quiet = Math.min(quiet, e[j])
      const floor = Math.max(top * .02, (quiet === Infinity ? 0 : quiet) * 2.5)
      while (k > 0 && i - k < 40 && e[k - 1] > floor) k--
      out.push(Math.max(0, k * n - 96))
      last = i
    }
    if (out.length >= 24) break
  }
  return out
}
const piece = () => clip.x.slice(Math.round(clip.at), Math.round(clip.at) + sound.longest)
function drawClip() {
  const e = $('#cut')
  if (!e) return
  if (!clip) return void (e.innerHTML = '')
  const time = s => `${Math.floor(s / 48000 / 60)}:${(s / 48000 % 60).toFixed(1).padStart(4, '0')}`
  e.innerHTML = `<div class="cut"><canvas class="all"></canvas><canvas class="near"></canvas>
    ${clip.shots.length > 1 ? `<div class="shots">${clip.shots.map((s, i) => `<button data-shot="${i}" aria-pressed="${Math.abs(s - clip.at) < 480}">${t(`第 ${i + 1} 声`, `Shot ${i + 1}`)}　${time(s)}</button>`).join('')}</div>` : ''}
    <p style="margin-top:12px">${t('左右拖动波形，让亮的一段从快门声开始的地方起。最长 0.21 秒，和相机原来的一样长。', 'Drag the wave so that the bright part begins where the shutter does. It can be 0.21 s long, like the sound of the camera.')}</p>
    <div class="line"><label>${t('名字', 'Name')}　<input class="field" id="clip-name" value="${esc(clip.name)}" maxlength="19"></label>
    ${tick('clip-speaker', clip.speaker, t('按相机的小喇叭处理', 'Prepare it for the small speaker'), t('低频换成小喇叭放得出的声音', 'Moves the low tones to where the camera can play them'))}</div>
    <div class="line" style="margin-top:18px"><button class="go" data-do="take">${t('加入', 'Add')}</button><button class="act" data-do="try">${t('试听', 'Listen')}</button><button class="act" data-do="raw">${t('听原声', 'The original')}</button><button class="quiet" data-do="drop">${t('取消', 'Cancel')}</button></div></div>`
  drawWave()
}
function drawWave() {
  if (!clip) return
  const { x, at, span } = clip
  const wave = (e, from, len, on) => {
    const [c, w, h] = paint(e)
    c.fillStyle = '#0e0f0d'
    c.fillRect(0, 0, w, h)
    if (on) { c.fillStyle = 'rgba(243,244,239,.07)'; c.fillRect((at - from) / len * w, 0, sound.longest / len * w, h) }
    for (let i = 0; i < w; i++) {
      const a = Math.floor(from + i / w * len), b = Math.max(a + 1, Math.floor(from + (i + 1) / w * len)), jump = Math.max(1, (b - a) >> 7)
      let v = 0
      for (let k = Math.max(0, a); k < b && k < x.length; k += jump) v = Math.max(v, Math.abs(x[k]))
      c.fillStyle = a >= at && a < at + sound.longest ? '#d7ff3e' : 'rgba(243,244,239,.34)'
      c.fillRect(i, h / 2 - Math.max(.5, v * h * .48), 1, Math.max(1, v * h * .96))
    }
  }
  wave($('.cut .all'), 0, x.length, false)
  wave($('.cut .near'), at - (span - sound.longest) / 2, span, true)
  $$('[data-shot]').forEach(b => b.setAttribute('aria-pressed', Math.abs(clip.shots[b.dataset.shot] - at) < 480))
}
const place = s => { clip.at = Math.max(0, Math.min(Math.max(0, clip.x.length - 2400), s)); drawWave() }

// ---- LUTs ----

let boxTarget = ''
const TINT = [['', ''], ['暖调', 'warm'], ['冷调', 'cool'], ['偏绿', 'green'], ['偏品红', 'magenta'], ['暗冷亮暖', 'cool shadows, warm lights']]
const COLOUR = [['黑白', 'black and white'], ['淡彩', 'muted'], ['自然色', 'natural'], ['浓彩', 'vivid']], CONTRAST = [['低反差', 'soft'], ['', ''], ['高反差', 'high contrast'], ['', '']]
const words = c => c === null || c === undefined ? '' : [TINT[c >> 2 & 7] || ['', ''], COLOUR[c >> 5 & 3], CONTRAST[c & 3]].map(w => t(...w)).filter(Boolean).slice(0, 2).join(t(' · ', ', '))
function drawCardLuts() {
  const e = $('#card-luts')
  if (!e) return
  if (!ready()) {
    e.innerHTML = `<div class="card-box"><div class="card-box-head"><h2>${t('SD 卡里现有的 LUT 与胶卷', 'LUTs & Films on SD Card')}</h2></div><p style="margin:0">${t('把相机 SD 卡插进读卡器，这里会自动识别卡里已经装好的全部 LUT、胶片系列和根目录直读文件，支持随时移除或追加，不需要每次重新打包。', 'Insert your camera SD card with a card reader to inspect, remove, or append LUTs directly on the card without repacking from scratch.')}</p></div>`
    return
  }
  if (!cardLuts || cardLuts.root !== root) {
    e.innerHTML = `<div class="card-box"><div class="card-box-head"><h2>${t('正在读取 SD 卡里的 LUT…', 'Reading LUTs on SD card…')}</h2></div></div>`
    return
  }
  const cl = cardLuts
  const pills = `<div class="pills">
    <span class="pill${cl.hasNovaluts ? (cl.builtinMask ? ' good' : '') : ' warn'}"><b>${t('固件内置胶卷', 'Built-in films')}</b>${!cl.hasNovaluts ? t('缺少 NOVALUTS.BIN（去「更新」页一键补齐）', 'NOVALUTS.BIN missing (use Update tab)') : cl.builtinMask ? t(`已启用 ${cl.builtInCount} 款`, `${cl.builtInCount} shown`) : t('已全部隐藏（仅看我的 LUT）', 'All hidden (your LUTs only)')}</span>
    <span class="pill${cl.count ? ' good' : ''}"><b>MYLUTS.BIN</b>${cl.count ? t(`${cl.count} / ${cl.most} 款 · ${cl.groupCount} / ${cl.mostGroups} 系列`, `${cl.count}/${cl.most} LUTs · ${cl.groupCount}/${cl.mostGroups} series`) : cl.packError ? t('文件损坏', 'Damaged') : t('未安装', 'None yet')}</span>
    ${cl.direct.length ? `<span class="pill good"><b>${t('卡上直读', 'Direct read')}</b>${t(`${cl.direct.length} 个 .CUB/.VLT`, `${cl.direct.length} .CUB/.VLT`)}</span>` : ''}
    ${cl.shots?.logCount ? `<span class="pill${cl.shots.matchedCount ? ' good' : ''}"><b>${t('拍摄日志', 'Shot log')}</b>${t(`${cl.shots.logCount} 条 · 匹配 ${cl.shots.matchedCount} 张`, `${cl.shots.logCount} logged · ${cl.shots.matchedCount} matched`)}</span>` : ''}
  </div>`
  const shotsHtml = cl.shots ? `<div class="card-grp shot-log">
    <div class="card-grp-head">
      <span>${t('套 LUT 照片记录 & 导出给片门 App 识别', 'LUT Shot Log & Export for GATE App')}</span>
      <span class="builtin-presets">
        <button type="button" class="act" data-do="exportshots" ${cl.shots.matchedCount ? '' : 'disabled'}>${t(cl.shots.matchedCount ? `一键导出带 LUT 名照片（${cl.shots.matchedCount} 张）` : '暂无可导出照片', cl.shots.matchedCount ? `Export LUT-Tagged Photos (${cl.shots.matchedCount})` : 'No matched photos yet')}</button>
        <button type="button" class="quiet" data-folder="exports">${t('打开导出目录', 'Open exports')}</button>
      </span>
    </div>
    <p class="builtin-hint">${cl.shots.matchedCount
      ? t('相机已在卡内静默记录每张照片所用的 LUT（GATE_LOG.TXT）。点击导出会复制到电脑并命名为「原名 [LUT名].JPG」且写入无损 GATE_LUT 标签，片门 App 打开即自动识别，绝不改动 SD 卡 DCIM 原片。', 'Gate silently recorded the active LUT for each shot in GATE_LOG.TXT. Exporting copies matched photos to your PC named "Original [LUT].JPG" with a lossless GATE_LUT marker so the GATE app recognizes them automatically — SD DCIM is never modified.')
      : t('用新版 Gate 固件套 LUT 拍照后，相机会在静止 3 秒后自动写入 SD:\\GATE_LOG.TXT（连拍零影响，原图不记录）。拍完插卡点「刷新读取」即可一键导出带 LUT 名的照片。', 'Shoot with any Gate film/LUT and the camera silently logs it to SD:\\GATE_LOG.TXT once idle (zero burst overhead). Insert the card afterwards to export LUT-tagged copies for the GATE app.')}</p>
    ${cl.shots.recent?.length ? `<ul class="shot-list" role="list">${cl.shots.recent.map(s => `<li><code>${esc(s.exportName)}</code><span>${esc(s.group)} · ${s.strength}%${s.hasRaw ? ' · +RW2' : ''}</span><small>${esc(s.ts)}</small></li>`).join('')}</ul>` : ''}
  </div>` : ''
  const builtinHtml = cl.builtinShelves?.length ? `<div class="card-grp builtin-ctl">
    <div class="card-grp-head">
      <span>${t('固件自带胶卷显示控制（彩色负片 / 反转片 / 电影卷 / 黑白等）', 'Built-in Firmware Film Shelves (Toggle Any Group)')}</span>
      <span class="builtin-presets">
        <button type="button" class="quiet" data-builtin-mask="127">${t('全选', 'All')}</button>
        <button type="button" class="quiet" data-builtin-mask="16">${t('仅留 LUMIX', 'LUMIX only')}</button>
        <button type="button" class="quiet" data-builtin-mask="0">${t('全部隐藏', 'Hide all')}</button>
      </span>
    </div>
    <p class="builtin-hint">${t('这些胶卷来自固件自带的 NOVALUTS.BIN，所以移出 MYLUTS.BIN 后仍会留在相机里。点下方标签即可按组开关（实时写入卡内 NOVA.CFG，也可在相机「菜单 → 显示 → 内置胶卷」随时改回）：', 'These rolls come from built-in NOVALUTS.BIN. Toggle any group below to show or hide it in camera (writes NOVA.CFG immediately; also adjustable in Camera Menu → Display → Built-in films):')}</p>
    <div class="chips" style="margin-top:8px">${cl.builtinShelves.map(s => `<button type="button" data-builtin-bit="${s.mask}" aria-pressed="${Boolean(cl.builtinMask & s.mask)}">${esc(t(s.zh, s.en))} <small>(${s.count})</small></button>`).join('')}</div>
  </div>` : ''
  const groupsHtml = cl.groups.map(g => `<div class="card-grp"><div class="card-grp-head"><span>${esc(g.name)}</span><small>${g.luts.length}</small><button class="quiet" data-card-rm-grp="${esc(g.name)}">${t('移出整组', 'Remove series')}</button></div><div class="luts">${g.luts.map(l => `<article class="lut">${boxThumb(l.box, l.bands)}<span>${esc(l.name)}<small>${words(l.code) || t('SD 卡已有', 'On SD card')}</small></span><span class="lut-ops"><button data-card-rm-idx="${l.index}" aria-label="${esc(t(`从 SD 卡移出 ${l.name}`, `Remove ${l.name} from SD card`))}">×</button></span></article>`).join('')}</div></div>`).join('')
  const directHtml = cl.direct.length ? `<div class="card-grp"><div class="card-grp-head"><span>${t('根目录 / \\LUTS\\ 免打包直读文件', 'Direct-read files (root / \\LUTS\\)')}</span><small>${cl.direct.length}</small></div><div class="luts">${cl.direct.map(f => `<article class="lut">${can(['#5c8d89', '#d7ff3e', '#d6b87a'])}<span>${esc(f.name)}<small>${esc(f.rel)} · ${Math.max(1, Math.round(f.size / 1024))} KB</small></span><span class="lut-ops"><button data-card-rm-direct="${esc(f.rel)}" aria-label="${esc(t(`删除 ${f.rel}`, `Delete ${f.rel}`))}">×</button></span></article>`).join('')}</div></div>` : ''
  const emptyNote = !cl.count && !cl.direct.length ? `<p style="margin:6px 0 0">${t('SD 卡里目前没有自定义 MYLUTS.BIN。可以在下方一键加入「精选 112 款 LUT（含 CP200 / C200 / Velvia 50）」或拖入自己的 .cube 文件后写入。', 'No custom MYLUTS.BIN on the card yet. Add the 112 selected LUTs (incl. CP200, C200 and Velvia 50) or drop your own .cube files below.')}</p>` : ''
  e.innerHTML = `<div class="card-box"><div class="card-box-head"><h2>${t(`SD 卡中已有的胶片与 LUT（${esc(cl.root)}）`, `Installed on SD Card (${esc(cl.root)})`)}</h2><button class="quiet" data-do="cardrefresh">${t('刷新读取', 'Refresh')}</button></div>${pills}${shotsHtml}${builtinHtml}${emptyNote}${groupsHtml}${directHtml}</div>`
}
function drawLuts() {
  drawCardLuts()
  const e = $('#list')
  if (!e || !luts) return
  const canAppend = ready() && !working()
  e.innerHTML = luts.groups.map(g => `<h2>${esc(g.name || t('没有分组', 'No series'))}${g.name ? `<button class="quiet" data-series="${esc(g.name)}">${t('移走这一组', 'Remove series')}</button>` : ''}</h2><div class="luts">${g.luts.map(l => {
    const p = measured(g.name, l)
    return `<article class="lut">${boxThumb(l.box, p?.bands)}<span>${esc(l.name)}<small>${l.unfit ? t('相机用不了这种 Log', 'The camera has no use for this log') : p ? words(p.code) : t('还没打包', 'Not packed yet')}</small></span><span class="lut-ops">${canAppend && !l.unfit ? `<button class="add-btn" data-card-add-one="${esc(l.file)}" aria-label="${esc(t(`将 ${l.name} 追加到 SD 卡`, `Append ${l.name} to SD card`))}">${t('+卡', '+SD')}</button>` : ''}<button class="box-btn" data-box="${esc(l.file)}" aria-label="${esc(t(`为 ${l.name} 设置复古盒面`, `Set retro box cover for ${l.name}`))}">${l.box ? t('换图', 'Art') : t('盒面', 'Box')}</button>${l.box ? `<button class="box-btn" data-unbox="${esc(l.file)}" aria-label="${esc(t(`清除 ${l.name} 的盒面`, `Clear box cover for ${l.name}`))}">${t('清', 'Def')}</button>` : ''}<button data-lut="${esc(l.file)}" aria-label="${esc(t(`移除 ${l.name}`, `Remove ${l.name}`))}">×</button></span></article>`
  }).join('')}</div>`).join('') || ''
  const go = $('[data-do=pack]'), addBtn = $('[data-do=cardadd]'), many = luts.count > luts.most || luts.groups.length > luts.mostGroups
  if (go) go.disabled = !luts.count || many || working()
  if (addBtn) addBtn.disabled = !luts.count || !ready() || working()
  $('#gift').innerHTML = (luts.world ? `<div class="gift"><span class="strip">${WORLD_FILM.map(c => can(c)).join('')}</span><span><b>${t('精选 112 款 LUT（14 个系列，都有盒面）', '112 selected LUTs (14 series, each with its box)')}</b>${t('新加的国民胶卷：柯达 CP200、富士 C200、柯达 Pro 100、乐凯 C200 等；传奇胶卷：Fortia SP、E100VS、Instax、罗莱红外等。还有 LUMIX 精选、哈苏、徕卡、富士、柯达、理光 GR、森山大道、机型色彩、电影色调、摄影大师、日系清透和经典胶卷', 'New: everyday films such as Kodak ColorPlus 200 (CP200), Fujicolor C200, Pro Image 100 and Lucky C200, and rare ones such as Fortia SP, E100VS, Instax and Rollei Infrared. With LUMIX Lab, Hasselblad, Leica, Fujifilm, Kodak, Ricoh GR, Moriyama, camera makers, cinema, masters, Japanese airy and classic films')}</span><button class="act" data-do="world">${t('加入', 'Add')}</button></div>` : '')
    + (luts.films ? `<div class="gift"><span class="strip">${FILM.map(c => can(c)).join('')}</span><span><b>${t('片门的 29 款胶片', 'The 29 films of GATE')}</b>${t('手机 app“片门 GATE”自带的那一套，相机里也能用', 'The set that comes with the phone app, for the camera too')}</span><button class="act" data-do="films">${t('加入', 'Add')}</button></div>` : '')
    + (many ? `<div class="note">${t(`相机里最多放 ${luts.most} 个 LUT、${luts.mostGroups} 个系列，现在有 ${luts.count} 个、${luts.groups.length} 个系列。移走一些，或者到“固件包”里挑着装。`, `The camera has room for ${luts.most} LUTs in ${luts.mostGroups} series; there are ${luts.count} in ${luts.groups.length}. Take some out, or choose some for a package.`)}</div>` : '')
}
/** One of the small cans, with three measured colours, or its film box cover when set. */
const can = (bands, big = '') => `<span class="can${big}" style="${bands?.length ? '--can:#30322e' : ''}">${(bands || []).map(c => `<i style="background:${esc(c)}"></i>`).join('')}</span>`
const boxThumb = (box, bands, big = '') => box ? `<span class="box-art${big}"><img src="${box}" alt=""></span>` : can(bands, big)
const FILM = [['#5d9fc4', '#7c9a4e', '#d9a07c'], ['#4f86b8', '#4e7f4a', '#c98464'], ['#8fb9c9', '#a3b28a', '#e3bfa6'], ['#b9b9b9', '#7a7a7a', '#3d3d3d']]
const WORLD_FILM = [['#d92344', '#f4c430', '#161418'], ['#2857a4', '#e8a828', '#22262a'], ['#175940', '#c63e38', '#d99e46'], ['#b8232a', '#d6b87a', '#123329']]
async function uploadBox(lutFile, imgFile) {
  if (imgFile.size > 32 * 1048576) throw Error(t('图片太大，请选小一点的图片。', 'Image is too large.'))
  const W = 96, H = 128, cv = document.createElement('canvas')
  cv.width = W
  cv.height = H
  const ctx = cv.getContext('2d')
  ctx.imageSmoothingQuality = 'high'
  let src, iw, ih, cleanup = () => {}
  if (typeof createImageBitmap === 'function') {
    try {
      src = await createImageBitmap(imgFile)
      iw = src.width
      ih = src.height
      cleanup = () => src.close?.()
    } catch { src = null }
  }
  try {
    if (!src) {
      const dataUrl = await new Promise((resolve, reject) => {
        const fr = new FileReader()
        fr.onload = () => resolve(fr.result)
        fr.onerror = () => reject(Error(t('打不开这张图片。', 'Cannot read this image.')))
        fr.readAsDataURL(imgFile)
      })
      src = await new Promise((resolve, reject) => {
        const i = new Image()
        i.onload = () => resolve(i)
        i.onerror = () => reject(Error(t('打不开这张图片。', 'Cannot read this image.')))
        i.src = dataUrl
      })
      iw = src.naturalWidth
      ih = src.naturalHeight
    }
    const sr = iw / ih, dr = W / H
    let sx = 0, sy = 0, sw = iw, sh = ih
    if (sr > dr) { sw = sh * dr; sx = (iw - sw) / 2 }
    else { sh = sw / dr; sy = (ih - sh) / 2 }
    ctx.drawImage(src, sx, sy, sw, sh, 0, 0, W, H)
    const rgba = ctx.getImageData(0, 0, W, H).data, rgb = new Uint8Array(W * H * 3)
    for (let i = 0, k = 0; i < rgba.length; i += 4) { rgb[k++] = rgba[i]; rgb[k++] = rgba[i + 1]; rgb[k++] = rgba[i + 2] }
    luts = await call('luts/box', { file: lutFile }, { body: rgb.buffer })
    drawLuts()
    toast(t('复古胶片盒面已生成，点“打包”即可装进相机', 'Retro box cover ready. Pack to write it to the camera'))
  } finally {
    cleanup()
  }
}
/** Its colours: worked out for this file, or else those of the LUT with this name in the file that was packed last. */
const measured = (g, l) => l.bands ? l : luts.packed.find(p => (l.name.startsWith(p.name) || p.name === l.name) && (!g || g.startsWith(p.group)))
/** Files and whole folders that were dropped: [file, folder]. */
async function dropped(items) {
  const out = []
  const walk = async (entry, folder) => {
    if (entry.isFile) return out.push([await new Promise((a, b) => entry.file(a, b)), folder])
    const r = entry.createReader()
    for (; ;) {
      const some = await new Promise((a, b) => r.readEntries(a, b))
      if (!some.length) break
      for (const s of some) await walk(s, entry.name)
    }
  }
  for (const e of [...items].map(i => i.webkitGetAsEntry?.()).filter(Boolean)) await walk(e, '')
  return out
}
const small = f => { if (f.size > 128 * 1048576) throw Error(t('文件超过 128 MB。', 'The file is larger than 128 MB.')) }
const counted = (added, there) => toast(t(`加入了 ${added} 个`, `${added} added`) + (there ? t(`，${there} 个本来就有`, `, ${there} were there already`) : ''))
async function addLuts(files) {
  const good = files.filter(([f]) => /\.(cube|cub|vlt|3dl|zip)$/i.test(f.name))
  let added = 0, there = 0
  if (!good.length) throw Error(t('这里面没有 LUT 文件。', 'There is no LUT file in it.'))
  for (const [f, g] of good) {
    small(f)
    luts = await call('luts/add', { name: f.name, group: g || group }, { body: await f.arrayBuffer() })
    added += luts.added
    there += luts.there
  }
  page === 'packs' ? show(true) : drawLuts()
  counted(added, there)
}

// ---- drawing and news ----

function show(keep) {
  if (!st) return
  const top = $('#main').scrollTop
  $('#main').innerHTML = VIEW[page]()
  if (page === 'sounds') sound ? (drawSounds(), drawClip()) : load()
  if (page === 'luts') {
    if (luts && (!ready() || cardLuts?.root === root)) drawLuts()
    else load()
  }
  if (page === 'app' && !luts) load()
  if (page === 'packs') {
    if (pk.view === 'list') pk.list ? drawPacks() : load()
    if (pk.view === 'make' && !(luts && sound)) load()
    if (pk.view === 'open') $$('[data-wave]').forEach(e => bars(e, pk.open.sounds[e.dataset.wave].peaks))
  }
  $('#main').scrollTop = keep ? top : 0
}
const load = run(async () => {
  if (page === 'sounds') { sound = await ask('sounds'); drawSounds(); drawClip() }
  if (page === 'luts') {
    const reqs = [ask('luts')]
    if (ready()) reqs.push(ask('card/luts', { root }).catch(() => null))
    const [lu, cl] = await Promise.all(reqs)
    luts = lu
    cardLuts = ready() ? cl : null
    show(true)
  }
  if (page === 'app') { luts = await ask('luts'); show(true) }
  if (page === 'packs' && pk.view === 'list') { pk.list = (await ask('packs')).items; drawPacks() }
  if (page === 'packs' && pk.view === 'make') { [luts, sound] = await Promise.all([ask('luts'), ask('sounds')]); show(true) }
})
/** What follows when a longer piece of work has ended, once for each. */
let ended = ''
async function settle() {
  const j = st.job
  if (!j || j.state === 'running' || j.id === ended) return
  ended = j.id
  if ((j.kind === 'luts' || j.kind === 'cardluts' || j.kind === 'update' || j.kind === 'packcard') && page === 'luts') {
    luts = await ask('luts')
    cardLuts = ready() ? await ask('card/luts', { root }).catch(() => null) : null
  } else if (j.kind === 'luts' && luts) luts = await ask('luts')
  if (j.kind === 'packcard' && j.state === 'done') want.luts = want.sounds = false
  if (j.kind === 'pack' && j.state === 'done') await openPack(await ask('packs/view', { file: j.result.file }))
}
let seen = ''
async function news() {
  try {
    let s = await ask('state')
    if (st?.job && s.job && st.job.at !== undefined && s.job.id === st.job.id) s.job.at = st.job.at
    if (!st && s.lang) lang = s.lang
    else if (!st) { await call('lang', { lang }); s = await ask('state') }          // the camera speaks the language of this window until something else is chosen
    const first = !st
    st = s
    if (first) { ended = s.job?.id; if (s.pack) want.luts = want.sounds = false }
    if (!s.cards.some(c => c.root === root)) root = (s.cards.find(c => c.camera) || s.cards[0] || { root: '' }).root
    const now = JSON.stringify([s.cards.map(c => [c.root, c.camera, c.gate, c.paused, c.previous, c.probe, c.before]), s.job, root, s.luts, s.assets, s.pack, s.words])
    if (first) { rail(); show() }
    else if (now !== seen) {
      side()
      await settle()
      if (!(page === 'sounds' && document.activeElement?.tagName === 'INPUT')) redraw()
    }
    seen = now
    busy = s.job?.state === 'running'
  } catch (e) {
    if (!st || !$('#toast').classList.contains('show')) toast(e.message, true)
  }
  if (page === 'install' && $('#usb')) {
    const there = await ask('usb').then(r => r.there, () => false)
    if ($('#usb')) { $('#usb').className = 'dot' + (there ? ' on' : ''); $('#usb-text').textContent = there ? t('看到相机了', 'The camera is there') : t('还没看到相机', 'The camera is not there yet') }
  }
  setTimeout(news, busy ? 350 : 1500)
}
/** The same page with the news in it. On the pages with a list only the parts that changed. */
function redraw() {
  if (!['sounds', 'luts', 'packs', 'app'].includes(page) || (page === 'packs' && pk.view === 'open')) return show(true)
  const fresh = document.createElement('div')
  fresh.innerHTML = VIEW[page]()
  const j = $('#main .job'), k = $('.job', fresh)
  if (j && k) j.replaceWith(k)
  for (const b of $$('button[data-do]', fresh)) {
    const a = $(`#main button[data-do=${b.dataset.do}]`)
    if (a) { a.disabled = b.disabled; a.textContent = b.textContent }
  }
  if (page === 'luts') {
    if (ready() && cardLuts?.root !== root) load()
    else if (!ready() && cardLuts) { cardLuts = null; show(true) }
    else drawLuts()
  }
}
async function start(path, query, more) {
  await call(path, query, more)
  const at = step
  st = await ask('state')
  if (st.job) st.job.at = at
  busy = true
  await settle()
  redraw()
}
let sure
function twice(b, f) {
  if (b === sure) { sure = null; return f() }
  sure = b
  const text = b.textContent
  b.textContent = t('再按一次确认', 'Press again to confirm')
  b.classList.add('sure')
  setTimeout(() => { if (sure === b) sure = null; b.textContent = text; b.classList.remove('sure') }, 4000)
}

const DO = {
  update: () => start('update', { root, files: ['gate', want.luts && 'luts', want.sounds && 'sounds'].filter(Boolean).join(), probe: want.probe ? 1 : 0 }),
  sounds: () => start('update', { root, files: 'sounds' }),
  pack: () => start('luts/pack', { root: ready() ? root : '' }),
  cardadd: () => start('card/luts/add', { root }, { body: JSON.stringify({}) }),
  cardrefresh: async () => { cardLuts = ready() ? await ask('card/luts', { root }) : null; show(true); toast(t('已重新读取 SD 卡', 'SD card refreshed')) },
  exportshots: async () => {
    const r = await call('card/shots/export', { root })
    toast(t(`已无损导出 ${r.photos} 张 JPG${r.raws ? ` + ${r.raws} 张 RW2` : ''} 到导出目录（原 SD 卡未改动）`, `Exported ${r.photos} JPG${r.raws ? ` + ${r.raws} RW2` : ''} with LUT names (SD card untouched)`))
  },
  swap: async () => { const v = await call('swap', { root }); toast(t(`换回了 ${v.name}`, `${v.name} is back`)) },
  looks: async () => { await call('swap', { root, looks: 1 }); toast(t('换回来了', 'They are back')) },
  pause: async () => { await call('pause', { root, on: 1 }); toast(t('已停用，插回相机就是原厂系统', 'Switched off')) },
  resume: async () => { await call('pause', { root, on: 0 }); toast(t('已启用', 'Switched on')) },
  cancel: () => call('cancel'),
  own: async () => { sound = await call('sounds/back'); drawSounds() },
  take: async () => {
    sound = await call('sounds/add', { name: $('#clip-name').value, speaker: $('#clip-speaker').checked ? 1 : 0 }, { body: piece().buffer })
    clip = null
    drawClip()
    drawSounds()
    toast(t('加进来了', 'Added'))
  },
  try: async () => play(await call('sounds/try', { speaker: $('#clip-speaker').checked ? 1 : 0 }, { body: piece().buffer, raw: true })),
  raw: () => play(piece()),
  drop: () => { clip = null; drawClip(); drawSounds() },
  films: async () => { luts = await call('luts/films'); page === 'luts' ? drawLuts() : show(true); counted(luts.added, luts.there) },
  world: async () => { luts = await call('luts/world'); page === 'luts' ? drawLuts() : show(true); counted(luts.added, luts.there) },
  app: () => call('app'),
  unpick: () => { chosen().filter(l => l.private).forEach(l => pk.off.add(l.file)); show(true) },
  make: () => start('packs/make', {}, { body: JSON.stringify({ name: $('#pk-name')?.value ?? pk.name, author: $('#pk-author')?.value ?? pk.author ?? st.author, note: $('#pk-note')?.value ?? pk.note, share: pk.share, files: pk.files, luts: chosen().map(l => l.file), sounds: sound.items.filter(s => !pk.quiet.has(s.id)).map(s => s.id) }) }),
  putpack: () => start('packs/install', { root, file: pk.open.file }),
  takepack: async () => { const r = await call('packs/take', { file: pk.open.file }); luts = sound = null; toast(r.luts || r.sounds || r.left ? t(`收进了 ${r.luts} 个 LUT、${r.sounds} 个快门声`, `${r.luts} LUTs and ${r.sounds} sounds added`) + (r.left ? t(`，${r.left} 个快门声放不下`, `, no room for ${r.left} sounds`) : '') : t('这些你都有了', 'You have all of these already')) },
  probe: async () => {
    const r = await ask('probe', { root })
    $('#probe').innerHTML = `${r.sound === null ? '' : `<div class="note${r.sound ? ' good' : ''}">${r.sound ? t('找到了快门声的位置，可以换声音。', 'The shutter sounds were found: they can be replaced.') : t('没找到快门声的位置，换声音在这台相机上还不会生效。', 'The shutter sounds were not found: they cannot be replaced on this camera yet.')}</div>`}<pre>${esc(r.text)}</pre>`
  },
}

document.addEventListener('click', run(async ev => {
  const b = ev.target.closest('button')
  if (!b || b.disabled) return
  const d = b.dataset, id = b.closest('li[data-id]')?.dataset.id
  if (d.page) { $('#toast').className = ''; page = d.page; sound = luts = null; pk.list = null; if (pk.view === 'open') pk.view = 'list'; rail(); show(); $('#main').focus({ preventScroll: true }) }
  else if (b.id === 'lang') { lang = lang === 'zh' ? 'en' : 'zh'; await call('lang', { lang }); st = { ...st, ...await ask('state') }; rail(); show(true) }
  else if (d.words) { await call('words', { words: d.words }); st = { ...st, ...await ask('state') }; sound = luts = null; show(true) }
  else if ('eject' in d) toast((await call('eject', { root })).out ? t('可以拔卡了', 'You can take the card out') : t('没能自动弹出，请用系统托盘的“安全删除硬件”', 'Please use “Safely Remove Hardware” of Windows'), false)
  else if (d.sure) twice(b, () => start('flash', { root, step: d.sure }))
  else if (d.flash) {
    if (!risk) { step = 0; show(); throw Error(t('先在第 1 步勾选风险提示。', 'Please tick the warning in step 1 first.')) }
    await start('flash', { root, step: d.flash })
  }
  else if (d.usb) await start('usb', { what: d.usb })
  else if (d.way) { way = d.way; step = 0; show(true) }
  else if (d.step) { step = Math.min(+d.step, steps().length - 1); if (way === 'flash' && step && !risk) { step = 0; toast(t('先勾选风险提示。', 'Please tick the warning first.'), true) } show(true) }
  else if (d.folder) await call('folder', { which: d.folder })
  else if (d.play) { const a = await call('sounds/wav', { id, part: d.play }, { get: true, raw: true }); await play(d.play === 'burst' ? await burst(a) : a) }
  else if (d.move) { sound = await call('sounds/change', { id, move: d.move }); drawSounds() }
  else if ('remove' in d) twice(b, async () => { sound = await call('sounds/change', { id, remove: 1 }); drawSounds() })
  else if (d.more) { sound = await call('sounds/more', { n: d.more }); drawSounds() }
  else if (d.cardRmGrp) twice(b, async () => { cardLuts = await call('card/luts/remove', { root }, { body: JSON.stringify({ group: d.cardRmGrp }) }); show(true); toast(t('已从 SD 卡移出该系列（旧版已备份在 BACKUP_LDR）', 'Removed series from SD card (previous pack backed up in BACKUP_LDR)')) })
  else if (d.cardRmIdx !== undefined) { cardLuts = await call('card/luts/remove', { root }, { body: JSON.stringify({ index: +d.cardRmIdx }) }); show(true); toast(t('已从 SD 卡移出（旧版已备份在 BACKUP_LDR）', 'Removed from SD card (previous pack backed up in BACKUP_LDR)')) }
  else if (d.cardRmDirect) { cardLuts = await call('card/luts/remove', { root }, { body: JSON.stringify({ direct: d.cardRmDirect }) }); show(true); toast(t('已删除该直读 LUT 文件', 'Direct-read LUT removed')) }
  else if (d.builtinMask !== undefined) { cardLuts = await call('card/builtin', { root }, { body: JSON.stringify({ mask: +d.builtinMask }) }); drawCardLuts(); toast(t('已更新 SD 卡内置胶卷显示设置（写入 NOVA.CFG）', 'Built-in film shelves updated in SD NOVA.CFG')) }
  else if (d.builtinBit !== undefined) { const nextMask = (cardLuts?.builtinMask ?? 127) ^ (+d.builtinBit); cardLuts = await call('card/builtin', { root }, { body: JSON.stringify({ mask: nextMask }) }); drawCardLuts(); toast(t('已更新 SD 卡内置胶卷显示设置（写入 NOVA.CFG）', 'Built-in film shelves updated in SD NOVA.CFG')) }
  else if (d.cardAddOne) await start('card/luts/add', { root }, { body: JSON.stringify({ files: [d.cardAddOne] }) })
  else if (d.series) twice(b, async () => { luts = await call('luts/remove', { file: d.series }); drawLuts(); toast(t('移走了，文件还在工具箱的 data/removed 里', 'Taken out; the files are in data/removed of the toolbox')) })
  else if (d.pk) { pk.view = d.pk; pk.list = null; show() }
  else if (d.open) await openPack(await ask('packs/view', { file: d.open }))
  else if (d.drop) twice(b, async () => { await call('packs/remove', { file: d.drop }); pk.view = 'list'; pk.list = null; show(); toast(t('移走了，文件还在工具箱的 data/removed 里', 'Taken out; the file is in data/removed of the toolbox')) })
  else if (d.hear) { const a = await call('packs/sound', { file: pk.open.file, n: d.hear, part: d.part }, { get: true, raw: true }); await play(d.part === 'burst' ? await burst(a) : a) }
  else if (d.pick) { flip(pk.off, d.pick); show(true) }
  else if ('group' in d) { const all = fitOf(luts.groups.find(g => g.name === d.group)), some = all.some(l => pk.off.has(l.file)); all.forEach(l => some ? pk.off.delete(l.file) : pk.off.add(l.file)); show(true) }
  else if (d.quiet) { flip(pk.quiet, d.quiet); show(true) }
  else if (d.share) { pk.share = d.share === '1'; pk.sure = false; show(true) }
  else if (d.box) { boxTarget = d.box; $('#box-file')?.click() }
  else if (d.unbox) { luts = await call('luts/box', { file: d.unbox }); drawLuts(); toast(t('已恢复默认盒面', 'Default box cover restored')) }
  else if (d.lut) { luts = await call('luts/remove', { file: d.lut }); drawLuts(); toast(t('移走了，文件还在工具箱的 data/removed 里', 'Taken out; the file is in data/removed of the toolbox')) }
  else if (d.shot) place(clip.shots[d.shot])
  else if (b.id === 'drop') $('#file').click()
  else if (d.do) await DO[d.do]()
}))
const flip = (set, x) => set.has(x) ? set.delete(x) : set.add(x)
/** Five frames, ten a second, as in a burst. */
async function burst(a) {
  const one = (await new OfflineAudioContext(1, 1, 48000).decodeAudioData(a)).getChannelData(0), x = new Float32Array(4800 * 4 + one.length)
  for (let i = 0; i < 5; i++) for (let k = 0; k < one.length; k++) x[i * 4800 + k] += one[k]
  return x
}
document.addEventListener('input', ev => {
  const e = ev.target
  if (e.id === 'pk-name' || e.id === 'pk-author' || e.id === 'pk-note') pk[e.id.slice(3)] = e.value
})
document.addEventListener('change', run(async ev => {
  const e = ev.target, id = e.closest('li[data-id]')?.dataset.id
  if (e.id?.startsWith('w-')) want[e.id.slice(2)] = e.checked
  else if (e.id === 'risk') risk = e.checked
  else if (e.id === 'pk-sure' || e.id === 'pk-files') { pk[e.id.slice(3)] = e.checked; show(true) }
  else if (e.id?.startsWith('pk-')) pk[e.id.slice(3)] = e.value
  else if (e.id === 'group') group = e.value.trim() || group
  else if (e.id === 'clip-speaker') clip.speaker = e.checked
  else if (e.id === 'clip-name') clip.name = e.value
  else if (e.tagName === 'SELECT') { root = e.value; side(); redraw() }
  else if (e.id === 'box-file') { const f = e.files[0]; e.value = ''; if (f && boxTarget) await uploadBox(boxTarget, f) }
  else if (e.id === 'file') { const f = [...e.files]; e.value = ''; page === 'luts' || page === 'packs' && pk.view === 'make' ? await addLuts(f.map(x => [x, ''])) : page === 'packs' ? await readPack(f[0]) : await openClip(f[0]) }
  else if (id) { sound = await call('sounds/change', { id, name: e.value }); drawSounds() }
}))
const over = on => $('#drop')?.classList.toggle('over', on)
document.addEventListener('dragover', e => { e.preventDefault(); over(true) })
document.addEventListener('dragleave', e => e.relatedTarget || over(false))
document.addEventListener('drop', run(async e => {
  e.preventDefault()
  over(false)
  if (e.dataTransfer.types && !e.dataTransfer.types.includes('Files')) return
  const zip = /\.zip$/i.test(e.dataTransfer.files[0]?.name || '')
  if (page === 'luts' || page === 'packs' && pk.view === 'make') { const f = await dropped(e.dataTransfer.items); await addLuts(f) }
  else if (page === 'packs' || zip) await readPack(e.dataTransfer.files[0])
  else {
    const f = e.dataTransfer.files[0]
    if (page !== 'sounds') { page = 'sounds'; rail(); show(); sound = await ask('sounds'); drawSounds() }
    if (f) await openClip(f)
  }
}))
let drag = null
document.addEventListener('pointerdown', e => {
  if (!clip || !e.target.matches('.cut canvas')) return
  if (e.target.matches('.all')) return place(e.offsetX / e.target.clientWidth * clip.x.length)
  e.target.setPointerCapture(e.pointerId)
  drag = { x: e.clientX, at: clip.at, k: clip.span / e.target.clientWidth }
})
document.addEventListener('pointermove', e => { if (drag) place(drag.at - (e.clientX - drag.x) * drag.k) })
document.addEventListener('pointerup', () => drag = null)
addEventListener('resize', () => { if (page === 'sounds' && sound) { waves(); drawWave() } if (page === 'packs' && pk.view === 'open') $$('[data-wave]').forEach(e => bars(e, pk.open.sounds[e.dataset.wave].peaks)) })
news()
