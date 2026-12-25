'use strict';

const $ = id => document.getElementById(id);
if (new URLSearchParams(location.search).get('glass') === '1') {
  document.documentElement.classList.add('native-glass');
}
let token = location.hash.slice(1) || sessionStorage.getItem('pasadhi-session') || '';
if (location.hash) {
  sessionStorage.setItem('pasadhi-session', token);
  history.replaceState(null, '', location.pathname + location.search);
}
let share, presets = {}, attachment, attachments = [], activeReview, currentTask, stopped = false;
let recording = null, requestingMicrophone = false, capturingCamera = false;
let conversation = [], conversationKey = '';
const names = {dashboard: 'Dashboard', chat: 'แชต', agents: 'Multi-AI Bots & ธรรมนูญ AI', media: 'ภาพและวิดีโอ', browser: 'Internal Browser & Local Domain', rag: 'RAG VectorDB', settings: 'ตั้งค่าในเครื่อง', workers: 'Worker List', credits: 'ซื้อเครดิต · Global Center', updates: 'Update'};
const settingIds = ['workspace', 'model', 'whisper-model', 'whisper', 'language'];
const modelPicker = $('model');
const refreshModelsButton = $('refresh-models');
const vpsPrefix = '@vps/';
const chatModelPrefix = 'model:';
const chatPresetPrefix = 'preset:';
let vpsCatalog = {models: [], active: null};
let installedOllamaModels = [];
let savedWorkModel = '';
let workProfileSaveTimer = null;
const PRIMARY_MODEL_ID = 'pasadhi/pasadhi-v1';

function isPrimaryModelId(id) {
  const raw = String(id || '').trim().toLowerCase().replace(/^@vps\//, '');
  return raw === PRIMARY_MODEL_ID || raw === `${PRIMARY_MODEL_ID}:latest` || raw.startsWith(`${PRIMARY_MODEL_ID}:`);
}

function prioritizePrimaryModels(list, getId = item => item) {
  const arr = Array.isArray(list) ? list.slice() : [];
  return arr.sort((a, b) => (isPrimaryModelId(getId(a)) ? 0 : 1) - (isPrimaryModelId(getId(b)) ? 0 : 1));
}

function readWorkProfileFromDom() {
  return {
    workspace: ($('workspace')?.value || '').trim(),
    model: (modelPicker?.value || savedWorkModel || '').trim(),
    whisper_model: ($('whisper-model')?.value || '').trim(),
    whisper: ($('whisper')?.value || '').trim(),
    language: ($('language')?.value || '').trim(),
  };
}

function applyWorkProfile(profile) {
  if (!profile || typeof profile !== 'object') return;
  const map = [
    ['workspace', profile.workspace],
    ['whisper-model', profile.whisper_model],
    ['whisper', profile.whisper],
    ['language', profile.language],
  ];
  for (const [id, val] of map) {
    if (typeof val === 'string' && val && $(id)) {
      $(id).value = val;
      sessionStorage.setItem('setting-' + id, val);
    }
  }
  const mdl = typeof profile.model === 'string' ? profile.model.trim() : '';
  if (mdl) {
    savedWorkModel = mdl;
    if (!Array.from(modelPicker.options).some(opt => opt.value === mdl)) {
      modelPicker.add(new Option(mdl, mdl));
    }
    modelPicker.value = mdl;
    sessionStorage.setItem('setting-model', mdl);
  }
  if ($('workspace')) $('workspace').disabled = false;
  syncChatModeOptions();
  syncAgentModels();
}

async function persistWorkProfile(patch = null, {immediate = true} = {}) {
  const next = {...readWorkProfileFromDom(), ...(patch || {})};
  if (next.model) savedWorkModel = next.model;
  for (const [id, val] of [['workspace', next.workspace], ['model', next.model],
      ['whisper-model', next.whisper_model], ['whisper', next.whisper], ['language', next.language]]) {
    if (typeof val === 'string') sessionStorage.setItem('setting-' + id, val);
  }
  if (!token) return;
  const send = async () => {
    try { await api('work-profile', {...readWorkProfileFromDom(), ...(patch || {})}); }
    catch (error) { status('บันทึก Workspace/Model ไม่สำเร็จ: ' + error.message); }
  };
  clearTimeout(workProfileSaveTimer);
  if (immediate) {
    await send();
  } else {
    workProfileSaveTimer = setTimeout(() => { void send(); }, 350);
  }
}

for (const id of settingIds) {
  if (id === 'workspace') continue;
  const stored = sessionStorage.getItem('setting-' + id);
  if (stored === null) continue;
  if (id === 'model' && stored) {
    savedWorkModel = stored;
    modelPicker.add(new Option(stored, stored));
  }
  $(id).value = stored;
}
for (const id of ['workspace', 'whisper-model', 'whisper', 'language']) {
  if ($(id)) {
    $(id).addEventListener('input', () => { void persistWorkProfile(null, {immediate: false}); });
    $(id).addEventListener('change', () => { void persistWorkProfile(null, {immediate: true}); });
  }
}

async function api(path, payload) {
  const options = {headers: {'X-Pasadhi-Session': token}};
  if (payload !== undefined) {
    options.method = 'POST';
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(payload);
  }
  const response = await fetch('/api/' + path, options);
  if (!response.ok) {
    const body = await response.json();
    throw new Error(body.error || response.statusText);
  }
  return path.startsWith('file/') ? response.blob() : response.json();
}

function status(text) {
  $('status').textContent = text;
  if (typeof announceA11y === 'function') announceA11y(text, false);
}
function handle(callback) {
  return async event => {
    try { await callback(event); } catch (error) { status(error.message); }
  };
}

let updateInfo = null, checkingUpdate = false, pollingUpdate = false, applyingUpdate = false;
const updateBadge = $('update-badge');
function renderUpdate(offer = false) {
  if (!updateInfo) return;
  const {current, version, available, assets, skipped, patch_version, git_available} = updateInfo;
  updateBadge.hidden = !available;
  updateBadge.title = available ? 'เวอร์ชันเก่า · มี v' + version : '';
  const show = available && (offer || skipped !== version);
  $('update-summary').textContent = 'เวอร์ชันปัจจุบัน v' + current +
    (patch_version ? ' · UI patch v' + patch_version : '') +
    (available ? ' · GitHub มี v' + version : ' · ใช้รุ่นล่าสุดแล้ว');
  const canAuto = Boolean(git_available || (available && (assets.full || assets.patch)));
  const autoBtn = $('auto-update');
  if (autoBtn) {
    autoBtn.hidden = !canAuto;
    autoBtn.textContent = available ? `อัปเดตเป็น v${version} และรีสตาร์ตอัตโนมัติ` : 'ดึงแพตช์ล่าสุดจาก GitHub และรีสตาร์ต';
  }
  $('download-full').hidden = !show || !assets.full;
  $('download-patch').hidden = !show || !assets.patch;
  $('skip-update').hidden = !show;
  if (show && !assets.full && !assets.patch && !git_available) {
    $('update-status').textContent = 'ยังไม่มีไฟล์อัปเดตที่ตรวจสอบ SHA-256 ได้สำหรับเครื่องนี้';
  } else if (canAuto && !$('update-status').textContent) {
    $('update-status').textContent = git_available
      ? 'พร้อมอัปเดตอัตโนมัติจาก GitHub (origin/main) และรีสตาร์ตโปรแกรมทันที'
      : 'พร้อมดาวน์โหลด ตรวจ SHA-256 และรีสตาร์ตเป็นเวอร์ชันใหม่อัตโนมัติ';
  }
}

async function checkUpdates(force = false, silent = false) {
  if (checkingUpdate || !token) return;
  checkingUpdate = true;
  $('check-update').disabled = true;
  try {
    updateInfo = await api('update' + (force ? '?force=1' : ''));
    renderUpdate(force);
  } catch (error) {
    if (!silent) $('update-status').textContent = error.message;
  } finally {
    checkingUpdate = false;
    $('check-update').disabled = false;
  }
}

async function applyDownloadedUpdate() {
  if (applyingUpdate) return;
  applyingUpdate = true;
  const button = $('apply-update');
  const autoBtn = $('auto-update');
  button.disabled = true;
  if (autoBtn) autoBtn.disabled = true;
  $('update-status').textContent = 'กำลังติดตั้งอัปเดตและรีสตาร์ตโปรแกรมอัตโนมัติ…';
  try {
    const result = await api('update-apply', {});
    if (result.reload) {
      location.reload();
      return;
    }
    if (result.restart) {
      stopped = true;
      const ver = result.version ? ' v' + result.version : '';
      $('update-status').textContent = `อัปเดตเป็น${ver} สำเร็จแล้ว · กำลังรีสตาร์ต PASADHI Work อัตโนมัติ…`;
      status('กำลังรีสตาร์ต PASADHI Work รุ่นใหม่…');
    }
  } catch (error) {
    $('update-status').textContent = error.message;
  } finally {
    applyingUpdate = false;
    button.disabled = false;
    if (autoBtn) autoBtn.disabled = false;
  }
}

async function updateProgress() {
  if (!pollingUpdate || stopped) return;
  try {
    const info = await api('update-progress');
    const message = $('update-status');
    if (info.state === 'downloading') {
      message.textContent = info.kind === 'git'
        ? 'กำลังดึงอัปเดตล่าสุดจาก GitHub…'
        : 'กำลังดาวน์โหลดและตรวจ SHA-256…';
    }
    if (info.state === 'error') message.textContent = info.error;
    if (info.state === 'ready') {
      const apply = $('apply-update');
      apply.hidden = !info.can_install && info.kind !== 'patch';
      apply.textContent = info.kind === 'patch' ? 'ใช้แพตช์และโหลด UI ใหม่' : 'เปิดเวอร์ชันใหม่';
      if (info.auto_apply && (info.can_install || info.kind === 'patch')) {
        pollingUpdate = false;
        await applyDownloadedUpdate();
        return;
      }
      message.textContent = 'ดาวน์โหลดและตรวจไฟล์แล้ว' + (apply.hidden ? ' · ' + info.path : '');
    }
    pollingUpdate = info.state === 'downloading';
  } catch (error) {
    pollingUpdate = false;
    $('update-status').textContent = error.message;
  }
  if (pollingUpdate) setTimeout(updateProgress, 700);
  else {
    $('download-full').disabled = $('download-patch').disabled = false;
    if ($('auto-update')) $('auto-update').disabled = false;
  }
}

function downloadUpdate(kind) {
  return handle(async () => {
    $('apply-update').hidden = true;
    $('download-full').disabled = $('download-patch').disabled = true;
    if ($('auto-update')) $('auto-update').disabled = true;
    $('update-status').textContent = kind === 'auto'
      ? 'กำลังเริ่มอัปเดตอัตโนมัติ…'
      : 'กำลังเริ่มดาวน์โหลดอัปเดต…';
    try {
      await api('update-download', {kind});
      if (!pollingUpdate) {
        pollingUpdate = true;
        void updateProgress();
      }
    } catch (error) {
      $('download-full').disabled = $('download-patch').disabled = false;
      if ($('auto-update')) $('auto-update').disabled = false;
      $('update-status').textContent = error.message;
    }
  });
}
if ($('auto-update')) $('auto-update').onclick = downloadUpdate('auto');
$('check-update').onclick = () => checkUpdates(true);
$('download-full').onclick = downloadUpdate('full');
$('download-patch').onclick = downloadUpdate('patch');
$('skip-update').onclick = handle(async () => {
  await api('update-skip', {version: updateInfo.version});
  updateInfo.skipped = updateInfo.version;
  renderUpdate();
  $('update-status').textContent = 'ข้ามรุ่นนี้แล้ว';
});
updateBadge.onclick = () => {
  view('updates');
  renderUpdate(true);
};
$('apply-update').onclick = handle(() => applyDownloadedUpdate());

async function refreshModels() {
  if (refreshModelsButton.disabled) return;
  refreshModelsButton.disabled = true;
  if ($('chat-refresh-models')) $('chat-refresh-models').disabled = true;
  const note = $('model-status');
  note.textContent = 'กำลังค้นหาโมเดลบนเครื่อง…';
  try {
    const {models} = await api('ollama-models');
    installedOllamaModels = prioritizePrimaryModels(Array.isArray(models) ? models : []);
    const selected = modelPicker.value || savedWorkModel;
    modelPicker.replaceChildren(new Option('เลือกโมเดล', ''),
      ...installedOllamaModels.map(model => new Option(model, model)));
    if (selected && !selected.startsWith(vpsPrefix) && !installedOllamaModels.includes(selected)) {
      modelPicker.add(new Option(selected + ' · ชื่อที่บันทึกไว้', selected));
    }
    addActiveVps();
    if (selected && selected.startsWith(vpsPrefix) && !Array.from(modelPicker.options).some(opt => opt.value === selected)) {
      modelPicker.add(new Option(selected.slice(vpsPrefix.length) + ' · ชื่อที่บันทึกไว้', selected));
    }
    if (selected && Array.from(modelPicker.options).some(opt => opt.value === selected)) {
      modelPicker.value = selected;
    } else if (vpsCatalog.active) {
      modelPicker.value = vpsPrefix + vpsCatalog.active;
    } else {
      const firstInstalledVps = (vpsCatalog.models || []).find(item => item.installed);
      if (firstInstalledVps) modelPicker.value = vpsPrefix + firstInstalledVps.id;
      else if (installedOllamaModels.length) modelPicker.value = installedOllamaModels[0];
      else modelPicker.value = '';
    }
    syncChatModeOptions();
    syncAgentModels();
    note.textContent = (installedOllamaModels.length || (vpsCatalog.models || []).some(m => m.installed))
      ? '' : 'ยังไม่พบโมเดล AI บนเครื่อง ติดตั้งจากรายการด้านล่างหรือ Ollama แล้วโหลดรายการใหม่';
  } catch {
    note.textContent = 'อ่านรายการโมเดลไม่ได้ ลองโหลดรายการใหม่';
  } finally {
    refreshModelsButton.disabled = false;
    if ($('chat-refresh-models')) $('chat-refresh-models').disabled = false;
  }
}
refreshModelsButton.onclick = refreshModels;
if ($('chat-refresh-models')) {
  $('chat-refresh-models').onclick = handle(async () => {
    const vpsData = await api('vps-models');
    renderCatalog(vpsData);
    await refreshModels();
    status('รีเฟรชรายการโมเดล AI ที่ติดตั้งไว้แล้ว');
  });
}

function addActiveVps() {
  for (const option of Array.from(modelPicker.options)) {
    if (option.value.startsWith(vpsPrefix)) option.remove();
  }
  const installedVps = prioritizePrimaryModels(
    (vpsCatalog.models || []).filter(item => item.installed),
    item => item.id,
  );
  for (const entry of installedVps) {
    const title = entry.label ? `${entry.label} (${entry.id})` : entry.id;
    const tag = vpsCatalog.active === entry.id ? ' · PASADHI (Active)' : ' · PASADHI';
    const opt = new Option(title + tag, vpsPrefix + entry.id);
    if (isPrimaryModelId(entry.id) && modelPicker.options.length > 1) {
      modelPicker.add(opt, 1);
    } else {
      modelPicker.add(opt);
    }
  }
}

function syncChatModeOptions(preserveMediaPreset = true) {
  const select = $('preset');
  if (!select) return;
  const previous = select.value;
  const wasMediaPreset = preserveMediaPreset && previous.startsWith(chatPresetPrefix);
  const installedVps = prioritizePrimaryModels(
    (vpsCatalog.models || []).filter(item => item.installed),
    item => item.id,
  );
  const orderedOllama = prioritizePrimaryModels(installedOllamaModels);
  const savedModel = modelPicker.value.trim();

  select.replaceChildren();
  const chatGroup = document.createElement('optgroup');
  chatGroup.label = 'แชต · AI Model ที่ติดตั้งแล้ว';

  const addedValues = new Set();
  const primaryVps = installedVps.filter(entry => isPrimaryModelId(entry.id));
  const otherVps = installedVps.filter(entry => !isPrimaryModelId(entry.id));
  const primaryOllama = orderedOllama.filter(isPrimaryModelId);
  const otherOllama = orderedOllama.filter(model => !isPrimaryModelId(model));
  for (const entry of primaryVps) {
    const val = chatModelPrefix + vpsPrefix + entry.id;
    const title = entry.label || entry.id;
    const badge = vpsCatalog.active === entry.id ? 'PASADHI · Active' : 'PASADHI';
    chatGroup.appendChild(new Option(`แชต · ${title} (${badge})`, val));
    addedValues.add(val);
  }
  for (const model of primaryOllama) {
    const val = chatModelPrefix + model;
    if (addedValues.has(val) || addedValues.has(chatModelPrefix + vpsPrefix + model.replace(/:latest$/i, ''))) continue;
    chatGroup.appendChild(new Option(`แชต · ${model} (Ollama)`, val));
    addedValues.add(val);
  }
  for (const entry of otherVps) {
    const val = chatModelPrefix + vpsPrefix + entry.id;
    const title = entry.label || entry.id;
    const badge = vpsCatalog.active === entry.id ? 'PASADHI · Active' : 'PASADHI';
    chatGroup.appendChild(new Option(`แชต · ${title} (${badge})`, val));
    addedValues.add(val);
  }
  for (const model of otherOllama) {
    const val = chatModelPrefix + model;
    if (addedValues.has(val)) continue;
    chatGroup.appendChild(new Option(`แชต · ${model} (Ollama)`, val));
    addedValues.add(val);
  }
  if (savedModel && !addedValues.has(chatModelPrefix + savedModel)) {
    const cleanName = savedModel.startsWith(vpsPrefix) ? savedModel.slice(vpsPrefix.length) : savedModel;
    chatGroup.appendChild(new Option(`แชต · ${cleanName}`, chatModelPrefix + savedModel));
    addedValues.add(chatModelPrefix + savedModel);
  }
  if (!chatGroup.childElementCount) {
    chatGroup.appendChild(new Option('แชต · Ollama (ยังไม่มีโมเดล — ติดตั้งในตั้งค่า)', ''));
  }
  select.appendChild(chatGroup);

  const presetNames = Object.keys(presets || {});
  if (presetNames.length) {
    const mediaGroup = document.createElement('optgroup');
    mediaGroup.label = 'สร้างภาพและวิดีโอ';
    for (const preset of presetNames) {
      mediaGroup.appendChild(new Option(preset, chatPresetPrefix + preset));
    }
    select.appendChild(mediaGroup);
  }

  if (wasMediaPreset && Array.from(select.options).some(opt => opt.value === previous)) {
    select.value = previous;
  } else if (savedModel && Array.from(select.options).some(opt => opt.value === chatModelPrefix + savedModel)) {
    select.value = chatModelPrefix + savedModel;
  } else if (vpsCatalog.active && Array.from(select.options).some(opt => opt.value === chatModelPrefix + vpsPrefix + vpsCatalog.active)) {
    select.value = chatModelPrefix + vpsPrefix + vpsCatalog.active;
    modelPicker.value = vpsPrefix + vpsCatalog.active;
  } else if (installedVps.length) {
    select.value = chatModelPrefix + vpsPrefix + installedVps[0].id;
    modelPicker.value = vpsPrefix + installedVps[0].id;
  } else if (installedOllamaModels.length) {
    select.value = chatModelPrefix + installedOllamaModels[0];
    modelPicker.value = installedOllamaModels[0];
  } else {
    select.value = '';
  }
}

$('preset').onchange = () => {
  const val = $('preset').value;
  if (val.startsWith(chatModelPrefix)) {
    const chosen = val.slice(chatModelPrefix.length);
    if (!Array.from(modelPicker.options).some(opt => opt.value === chosen)) {
      modelPicker.add(new Option(chosen, chosen));
    }
    modelPicker.value = chosen;
    void persistWorkProfile({model: chosen}, {immediate: true});
    const label = $('preset').selectedOptions[0]?.textContent || chosen;
    status('พร้อมใช้งาน · ' + label);
  } else if (val.startsWith(chatPresetPrefix)) {
    status('โหมดสร้างสื่อ · ' + val.slice(chatPresetPrefix.length));
  }
};
modelPicker.onchange = () => {
  void persistWorkProfile({model: modelPicker.value}, {immediate: true});
  syncChatModeOptions(false);
  syncAgentModels();
};

function renderCatalog(data, selectActive = false) {
  const orderedModels = prioritizePrimaryModels(data.models || [], item => item.id);
  vpsCatalog = {...data, models: orderedModels};
  const rt = data.runtime || {};
  if ($('vps-runtime-info')) {
    const modeLabel = rt.mode === 'docker'
      ? 'โหมด Docker VPS (แยกเครือข่าย --network none)'
      : rt.mode === 'native-ollama'
        ? 'โหมด Native Ollama บนเครื่อง (พร้อมใช้งานทันที · ไม่ต้องเปิด Docker)'
        : 'ยังไม่เปิด Docker — กด Install โมเดลเพื่อดาวน์โหลด Native Ollama Runtime อัตโนมัติ (ไม่ต้องใช้ Docker/Admin)';
    $('vps-runtime-info').textContent = modeLabel + ' · กด Install เพื่อติดตั้งโมเดล แล้วเลือกใช้ได้ทันทีจากหน้าแชต';
  }
  const previous = modelPicker.value || savedWorkModel;
  addActiveVps();
  const firstInstalled = orderedModels.find(item => item.installed);
  if (selectActive && data.active) {
    modelPicker.value = vpsPrefix + data.active;
    void persistWorkProfile({model: modelPicker.value}, {immediate: true});
  } else if (previous && Array.from(modelPicker.options).some(opt => opt.value === previous)) {
    modelPicker.value = previous;
  } else if (data.active) {
    modelPicker.value = vpsPrefix + data.active;
  } else if (firstInstalled) {
    modelPicker.value = vpsPrefix + firstInstalled.id;
  }
  syncChatModeOptions();
  syncAgentModels();
  const models = orderedModels;
  const sec = data.catalog_security || {};
  const fitSum = data.resource_fit_summary || {};
  const installedCount = models.filter(m => m.installed).length;
  const missingRunnableIds = models.filter(m => !m.installed && m.can_run).map(m => m.id);
  const starterIds = ['pasadhi/pasadhi-v1', 'gemma3:270m', 'gemma3:1b', 'qwen3:0.6b', 'qwen3:1.7b', 'qwen3:4b', 'gemma3:4b', 'deepseek-r1:1.5b', 'llama3.2:3b', 'phi4-mini:3.8b']
    .filter(id => missingRunnableIds.includes(id));

  const nodes = [];
  if (fitSum.warning_text) {
    const banner = document.createElement('div');
    banner.id = 'vps-resource-summary';
    banner.className = 'vps-resource-banner' + (fitSum.paused ? ' paused' : '');
    banner.textContent = fitSum.warning_text;
    nodes.push(banner);
  }

  const batchBar = document.createElement('div');
  batchBar.className = 'vps-batch-bar';
  const countPill = document.createElement('span');
  countPill.className = 'skill-badge' + (installedCount > 0 ? ' ai' : '');
  countPill.textContent = `ติดตั้งแล้ว ${installedCount}/${models.length} โมเดล`;
  batchBar.append(countPill);

  if (sec.pqc_verified) {
    const secPill = document.createElement('span');
    secPill.className = 'skill-badge ai';
    secPill.textContent = `🔒 PQC Signed · v${sec.catalog_version || '1'}`;
    secPill.title = `${sec.alg || 'PQC'} | Signer: ${sec.signer_fp || ''} | SHA3-512: ${sec.sha3_512 || ''}`;
    batchBar.append(secPill);
  }

  const updateCatBtn = document.createElement('button');
  updateCatBtn.type = 'button';
  updateCatBtn.id = 'vps-update-catalog';
  updateCatBtn.className = 'subtle storage-mini-btn';
  updateCatBtn.textContent = '🔄 อัปเดต List จาก GitHub';
  updateCatBtn.onclick = handle(async () => {
    updateCatBtn.disabled = true;
    $('vps-model-status').textContent = 'กำลังตรวจสอบและอัปเดตรายชื่อโมเดลที่เข้ารหัส PQC จาก GitHub…';
    try {
      const updated = await api('vps-models-update', {});
      renderCatalog(updated);
      $('vps-model-status').textContent = `อัปเดตรายชื่อ AI Model (${updated.total_count} รุ่น) และยืนยันลายเซ็น PQC สำเร็จแล้ว`;
    } finally {
      updateCatBtn.disabled = false;
    }
  });
  batchBar.append(updateCatBtn);

  if (starterIds.length) {
    const starterBtn = document.createElement('button');
    starterBtn.type = 'button';
    starterBtn.className = 'btn-install-ready storage-mini-btn';
    starterBtn.textContent = `ติดตั้งชุดแนะนำที่รันได้ (${starterIds.length})`;
    starterBtn.onclick = handle(() => start({kind: 'vps-install-batch', models: starterIds}, 'vps-model-status'));
    batchBar.append(starterBtn);
  }
  if (missingRunnableIds.length) {
    const runnableBtn = document.createElement('button');
    runnableBtn.type = 'button';
    runnableBtn.className = 'btn-activate-ready storage-mini-btn';
    runnableBtn.textContent = `ติดตั้งรุ่นที่เครื่องนี้รันไหว (${missingRunnableIds.length})`;
    runnableBtn.onclick = handle(() => {
      if (!window.confirm(`ต้องการติดตั้ง AI Model ที่รันได้บนทรัพยากรปัจจุบันทั้งหมด ${missingRunnableIds.length} รุ่นหรือไม่?`)) return;
      return start({kind: 'vps-install-batch', models: missingRunnableIds}, 'vps-model-status');
    });
    batchBar.append(runnableBtn);
  }
  nodes.push(batchBar);

  for (const model of models) {
    const runnable = model.can_run !== false;
    const row = document.createElement('div');
    row.className = 'vps-model' + (runnable ? '' : ' vps-model-heavy');

    const info = document.createElement('div');
    info.className = 'vps-model-info';
    const titleEl = document.createElement('span');
    titleEl.className = 'vps-model-title';
    const title = model.label ? `${model.label} (${model.id})` : model.id;
    titleEl.textContent = title + ' · ' + model.size +
      (model.provider ? ` · ${model.provider}` : '') +
      (model.thai ? ' · ภาษาไทย' : '') +
      (model.vision ? ' · รองรับภาพ' : '') +
      (model.installed ? ' · ✓ ติดตั้งแล้ว' : '');

    const hwEl = document.createElement('span');
    hwEl.className = 'vps-model-hw';
    hwEl.textContent = model.hw_spec_text || '';

    const fitEl = document.createElement('span');
    fitEl.className = 'vps-model-fit ' + (runnable ? (model.fit_level === 'tight' ? 'tight' : 'ok') : 'heavy');
    fitEl.textContent = runnable ? `✓ ${model.fit_note || 'รันได้'}` : `⚠ ${model.fit_note || 'ทรัพยากรอาจไม่พอ'}`;

    info.append(titleEl, hwEl, fitEl);

    const actions = document.createElement('div');
    actions.className = 'vps-model-actions';

    const install = document.createElement('button');
    install.type = 'button';
    install.className = (runnable ? 'btn-install-ready' : 'btn-model-heavy') + ' storage-mini-btn';
    install.textContent = model.installed ? 'Install ใหม่' : 'Install';
    install.title = runnable ? 'ทรัพยากรพร้อมสำหรับรุ่นนี้ — กดเพื่อติดตั้ง' : (model.fit_note || 'ทรัพยากรปัจจุบันอาจไม่พอ');
    install.onclick = handle(() => {
      if (!runnable && !window.confirm(`คำเตือน: ${model.fit_note}\nต้องการดาวน์โหลดและติดตั้ง ${model.id} ต่อไปหรือไม่?`)) return;
      return start({kind: 'vps-install', model: model.id}, 'vps-model-status');
    });
    actions.append(install);

    if (model.installed) {
      const activate = document.createElement('button');
      activate.type = 'button';
      activate.className = (runnable ? 'btn-activate-ready' : 'btn-model-heavy') + ' storage-mini-btn';
      activate.disabled = data.active === model.id;
      activate.textContent = activate.disabled ? 'Active' : 'Activate';
      activate.onclick = handle(() => start({kind: 'vps-activate', model: model.id}, 'vps-model-status'));
      actions.append(activate);
    }
    row.append(info, actions);
    nodes.push(row);
  }
  $('vps-models').replaceChildren(...nodes);
}

let fleetRefresh = false;
let fleetGeneration = 0;
let configuredFleetGroups = [];
let broadcastingFleetGroups = [];
let activeFleetGroup = 'none';
let fleetConnectionError = '';
async function refreshFleet() {
  if (fleetRefresh) return;
  fleetRefresh = true;
  const generation = fleetGeneration;
  try {
    const data = await api('fleet');
    if (generation !== fleetGeneration) return;
    fleetConnectionError = '';
    renderLanGroups();
    $('fleet-coordinator').textContent = 'Coordinator · ' + (data.coordinator || 'ยังไม่ได้เชื่อมต่อ') +
      (data.coordinator_url ? ' (' + data.coordinator_url + ')' : '') +
      (data.tcp_listening ? ' · TCP พร้อมรับเครื่องลูกข่าย' : '') +
      (data.broadcasting ? ' · กำลังประกาศใน LAN' : '');
    const online = data.workers.filter(worker => worker.online);
    const totals = ['cpu_cores', 'ram_gib', 'gpu_vram_gib', 'disk_gib'].map(key =>
      online.reduce((sum, worker) => sum + (Number(worker.resource?.offered?.[key]) || 0), 0));
    $('fleet-status').textContent = data.configured
      ? `${online.length}/${data.workers.length} ออนไลน์ · รวม CPU ${totals[0].toFixed(1)} คอร์ · RAM ${totals[1].toFixed(1)} GiB · VRAM ${totals[2].toFixed(1)} GiB · Disk ${totals[3].toFixed(1)} GiB` +
        (data.fingerprint ? ` · รหัสกลุ่ม ${data.fingerprint}` : '')
      : 'สร้าง Group ใหม่ หรือเลือกกลุ่ม PQC แล้วกด Join เพื่อดู Worker';
    $('fleet-job-form').hidden = !data.compute;
    $('fleet-workers').replaceChildren(...data.workers.map(worker => {
      const item = document.createElement('article');
      item.className = 'plate';
      const title = document.createElement('strong');
      title.textContent = worker.id + (worker.online ? ' · ออนไลน์' : ' · ออฟไลน์');
      item.append(title);
      if (worker.online) {
        const details = document.createElement('p');
        details.className = 'hardware-detail';
        const offered = worker.resource?.offered || {};
        details.textContent = `แชร์ CPU ${offered.cpu_cores ?? 0} คอร์ · RAM ${offered.ram_gib ?? 0} GiB · VRAM ${offered.gpu_vram_gib ?? 0} GiB · Disk ${offered.disk_gib ?? 0} GiB`;
        item.append(details);
      }
      return item;
    }));
  } catch (error) {
    if (generation !== fleetGeneration) return;
    $('fleet-status').textContent = error.message;
    fleetConnectionError = error.message;
    $('fleet-coordinator').textContent = 'Coordinator · ' + (activeFleetGroup === 'none' ? 'ยังไม่ได้เข้าร่วมกลุ่ม' : activeFleetGroup + ' · ติดต่อไม่ได้');
    $('fleet-job-form').hidden = true;
    const notice = document.createElement('p');
    notice.className = 'device-note';
    notice.textContent = 'ยังโหลดรายชื่อ Worker ไม่ได้ · รายการกลุ่มที่บันทึกไว้ยังอยู่ด้านล่าง';
    $('fleet-workers').replaceChildren(notice);
    renderLanGroups();
  } finally {
    fleetRefresh = false;
    if (generation !== fleetGeneration) void refreshFleet();
  }
}
$('refresh-fleet').onclick = handle(async () => { await loadGroups(); await refreshFleet(); });
let userLeftGroup = false;
let discoverBusy = false;
setInterval(() => {
  if (!stopped && token && !$('workers').hidden) void refreshFleet();
}, 5000);
setInterval(() => {
  if (!stopped && token && !$('workers').hidden && !userLeftGroup) {
    void discoverGroups({silent: true, autoJoin: true});
  }
}, 12000);

let discoveredLanGroups = [];
function fleetGroupKey(item) {
  return JSON.stringify([item.id, item.host || '', Number(item.port) || 9443]);
}

function renderLanGroups(items = discoveredLanGroups) {
  discoveredLanGroups = Array.isArray(items) ? items : [];
  const box = $('lan-groups');
  const merged = new Map();
  for (const item of configuredFleetGroups) merged.set(fleetGroupKey(item), {...item, saved: true});
  for (const item of discoveredLanGroups) {
    const key = fleetGroupKey(item);
    merged.set(key, {...(merged.get(key) || {}), ...item, discovered: true});
  }
  for (const item of broadcastingFleetGroups) {
    const key = fleetGroupKey(item);
    merged.set(key, {...(merged.get(key) || {}), ...item, broadcasting: true, is_local: true});
  }
  const groups = Array.from(merged.values());
  if ($('lan-group-count')) $('lan-group-count').textContent = `${groups.length} รายการ`;
  if (!groups.length) {
    const empty = document.createElement('p');
    empty.className = 'device-note';
    empty.textContent = 'ยังไม่มีโปรไฟล์กลุ่มหรือประกาศใน LAN · สร้าง Group หรือกดค้นหากลุ่ม';
    box.replaceChildren(empty);
    return;
  }
  box.replaceChildren(...groups.map(item => {
    const card = document.createElement('article');
    card.className = 'plate lan-group-card';
    const info = document.createElement('div');
    const title = document.createElement('strong');
    const titleLabel = item.label && item.label !== item.id ? `${item.label} (${item.id})` : item.id;
    title.textContent = titleLabel + (item.saved && item.id === activeFleetGroup ? ' · กลุ่มที่เลือก' : '');
    const state = document.createElement('p');
    state.className = 'device-note';
    state.textContent = item.broadcasting ? 'กำลังประกาศใน LAN'
      : item.discovered ? 'พบประกาศใน LAN'
      : 'โปรไฟล์ที่บันทึกไว้ · ยังไม่พบประกาศในรอบล่าสุด';
    if (item.saved && item.id === activeFleetGroup && fleetConnectionError) {
      state.textContent += ' · ติดต่อ Coordinator ไม่ได้ (โปรไฟล์ยังคงอยู่)';
    }
    const meta = document.createElement('p');
    meta.className = 'hardware-detail';
    const via = Array.isArray(item.via) && item.via.length ? ' · ผ่าน ' + item.via.join('+').toUpperCase() : '';
    meta.textContent = [item.coordinator, item.host ? `${item.host}:${item.port || 9443}` : '', item.mode || item.pqc].filter(Boolean).join(' · ') + via;
    info.append(title, state, meta);
    const controls = document.createElement('div');
    controls.className = 'actions';
    if (item.broadcasting) {
      const stopBtn = document.createElement('button');
      stopBtn.type = 'button';stopBtn.className = 'subtle';stopBtn.textContent = 'หยุดประกาศ';
      stopBtn.onclick = handle(async () => {
        await api('fleet-broadcast', {group: item.id, active: false});
        await loadGroups();void refreshFleet();
      });
      controls.append(stopBtn);
    } else {
      const joinBtn = document.createElement('button');
      joinBtn.type = 'button';joinBtn.className = 'primary';
      joinBtn.textContent = item.id === activeFleetGroup && item.saved ? 'ลองเชื่อมต่อใหม่' : 'เข้าร่วมกลุ่มนี้';
      // Saved profiles use their existing trusted configuration; only actual
      // discovery records go through the LAN-announcement validation path.
      joinBtn.onclick = handle(() => changeGroup(item.id, item.discovered && !item.saved ? item : null));
      controls.append(joinBtn);
    }
    card.append(info, controls);
    return card;
  }));
}

async function loadGroups() {
  const {groups, profiles, active, broadcasting} = await api('fleet-groups');
  activeFleetGroup = active;
  configuredFleetGroups = Array.isArray(profiles) ? profiles : groups.map(id => ({id, saved: true}));
  broadcastingFleetGroups = Array.isArray(broadcasting) ? broadcasting : [];
  const select = $('fleet-group');
  select.replaceChildren(new Option('เลือกกลุ่ม', ''), ...groups.map(group => new Option(group, group)));
  select.value = groups.includes(active) ? active : '';
  $('join-fleet').disabled = !groups.length;
  $('leave-fleet').disabled = active === 'none' || !groups.includes(active);
  $('group-status').textContent = groups.includes(active)
    ? 'กลุ่มที่เข้าร่วม · ' + active
    : 'ยังไม่ได้เข้าร่วมกลุ่ม · กด "+ สร้าง Group" หรือ "ค้นหากลุ่ม" ในเครือข่าย LAN';
  renderLanGroups();
}
async function changeGroup(group, discovered = null) {
  if (!group) throw new Error('เลือกกลุ่ม PQC ก่อนเข้าร่วม');
  userLeftGroup = group === 'none';
  const body = discovered ? {group, discovered} : {group};
  await api('fleet-join', body);
  fleetGeneration += 1;
  fleetConnectionError = '';
  fleetJob = null;
  sessionStorage.removeItem('pasadhi-fleet-job');
  $('fleet-job-status').textContent = '';
  $('fleet-job-form').hidden = true;
  $('fleet-workers').replaceChildren();
  $('fleet-coordinator').textContent = 'Coordinator · ยังไม่ได้เชื่อมต่อ';
  await loadGroups();
  void refreshFleet();
}
$('join-fleet').onclick = handle(() => changeGroup($('fleet-group').value));
$('leave-fleet').onclick = handle(() => changeGroup('none'));
$('toggle-create-group').onclick = () => {
  const form = $('create-group-form');
  form.hidden = !form.hidden;
  if (!form.hidden) $('new-group-name').focus();
};
$('cancel-create-group').onclick = () => {
  $('create-group-form').hidden = true;
};
$('create-group-form').onsubmit = handle(async event => {
  event.preventDefault();
  userLeftGroup = false;
  const submit = $('submit-create-group');
  const rawName = $('new-group-name').value.trim();
  const port = Number($('new-group-port').value) || 9443;
  const announce = $('new-group-announce').checked;
  submit.disabled = true;
  $('group-status').textContent = 'กำลังสร้าง Group และประกาศบนเครือข่าย LAN…';
  try {
    const created = await api('fleet-create', {name: rawName, label: rawName, port, announce});
    $('create-group-form').hidden = true;
    $('new-group-name').value = '';
    const methods = (created.broadcast_methods || []).map(m => m.toUpperCase()).join(' + ');
    $('group-status').textContent = created.announced
      ? `สร้างและประกาศกลุ่ม "${created.id}" แล้วที่ ${created.host}:${created.port}` +
        (methods ? ` (${methods})` : '') + ' · เครื่องอื่นใน LAN จะมองเห็นและเข้าร่วมอัตโนมัติ'
      : `สร้างกลุ่ม "${created.id}" บนเครื่องนี้เรียบร้อยแล้ว`;
    fleetGeneration += 1;
    await loadGroups();
    void refreshFleet();
  } finally {
    submit.disabled = false;
  }
});
async function discoverGroups({silent = false, autoJoin = true} = {}) {
  if (discoverBusy || !token) return;
  discoverBusy = true;
  const button = $('discover-fleet');
  if (!silent) {
    button.disabled = true;
    $('group-status').textContent = 'กำลังสแกนหากลุ่ม PASADHI ในเครือข่าย LAN (mDNS + Broadcast)…';
  }
  try {
    const result = await api('fleet-discover', {auto_join: Boolean(autoJoin && !userLeftGroup)});
    const groups = result.groups || [];
    const discovered = result.discovered || [];
    renderLanGroups(discovered);
    await loadGroups();
    if (result.auto_joined) {
      fleetGeneration += 1;
      fleetConnectionError = '';
      void refreshFleet();
      $('group-status').textContent =
        `ค้นพบและเปิดใช้งานกลุ่ม "${result.auto_joined}" (${result.auto_joined_host || 'LAN'}) อัตโนมัติแล้ว`;
      return;
    }
    if (!silent) {
      const parts = [];
      if (discovered.length) parts.push(`พบ ${discovered.length} กลุ่มที่กำลังประกาศในเครือข่าย LAN`);
      if (groups.length) {
        parts.push('โปรไฟล์ในเครื่อง: ' + groups.map(item => item.id + (item.online === null
          ? ' · ไม่ตอบกลับ' : (item.coordinator ? ' · ' + item.coordinator : '') +
          (item.mode === 'lan-group' ? ' · LAN Group' : ' · Worker ออนไลน์ ' + item.online))).join(' / '));
      }
      $('group-status').textContent = parts.length ? parts.join(' | ')
        : 'ยังไม่พบกลุ่มที่ประกาศในเครือข่าย LAN · กด "+ สร้าง Group" เพื่อเริ่มประกาศกลุ่มใหม่';
    }
  } finally {
    discoverBusy = false;
    if (!silent) button.disabled = false;
  }
}
$('discover-fleet').onclick = handle(() => {
  userLeftGroup = false;
  return discoverGroups({silent: false, autoJoin: true});
});
let fleetJob = sessionStorage.getItem('pasadhi-fleet-job');
let checkingJob = false;
async function refreshFleetJob() {
  if (!fleetJob || checkingJob) return;
  const generation = fleetGeneration;
  checkingJob = true;
  try {
    const result = await api('fleet-job', {id: fleetJob});
    if (generation !== fleetGeneration) return;
    const labels = {queued: 'รอคิว', running: 'กำลังกระจายงาน', done: 'เสร็จแล้ว', failed: 'งานไม่สำเร็จ'};
    $('fleet-job-status').textContent = labels[result.state] + (result.state === 'done'
      ? ` · ผลรวม ${result.sum.toLocaleString()} · ${result.workers.join(', ')}`
      : result.error ? ' · ' + result.error : '');
    if (['done', 'failed'].includes(result.state)) {
      fleetJob = null;
      sessionStorage.removeItem('pasadhi-fleet-job');
    }
  } catch (error) {
    if (generation === fleetGeneration) $('fleet-job-status').textContent = error.message;
  } finally {
    checkingJob = false;
  }
}
$('fleet-job-form').onsubmit = handle(async event => {
  event.preventDefault();
  const button = $('submit-fleet-job');
  button.disabled = true;
  const generation = fleetGeneration;
  try {
    const {id} = await api('fleet-job', {limit: $('prime-limit').valueAsNumber});
    if (generation !== fleetGeneration) return;
    if (!id) throw new Error('ยังไม่ได้เชื่อม Coordinator');
    fleetJob = id;
    sessionStorage.setItem('pasadhi-fleet-job', id);
    await refreshFleetJob();
  } finally {
    button.disabled = false;
  }
});
setInterval(() => {
  if (token && !stopped && !$('workers').hidden) void refreshFleetJob();
}, 1800);

async function loadHardware() {
  try {
    const info = await api('hardware');
    const detected = 'ไม่มีข้อมูลจากระบบ';
    $('cpu-detail').textContent = [
      info.cpu === 'unknown' ? info.architecture : info.cpu,
      info.cores && info.cores + ' คอร์',
      info.threads && info.threads + ' เธรด'
    ].filter(Boolean).join(' · ') || detected;
    $('ram-detail').textContent = [
      info.ram_gib && info.ram_gib + ' GiB', ...info.memory
    ].filter(Boolean).join(' · ') || detected;
    $('gpu-detail').textContent = info.gpus.length ? [
      ...info.gpus, info.gpu_memory_gib && info.gpu_memory_gib + ' GiB ที่ไดรเวอร์รายงาน'
    ].filter(Boolean).join(' · ') : detected;
    $('accelerator-detail').textContent = 'NPU / TPU / ชิป AI · ' + (info.accelerators.join(' · ') || detected);
  } catch {
    $('accelerator-detail').textContent = 'อ่านข้อมูลฮาร์ดแวร์ไม่ได้';
  }
}
if (token) void loadHardware();

function view(name) {
  for (const key of Object.keys(names)) $(key).hidden = key !== name;
  for (const button of document.querySelectorAll('[data-view]')) {
    const selected = button.dataset.view === name;
    button.classList.toggle('current', selected);
    if (selected) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  $('location').textContent = names[name];
  if (typeof announceA11y === 'function') {
    announceA11y('เปิดหน้า ' + (names[name] || name), uiPrefs.theme === 'blind' || uiPrefs.tts_enabled);
  }
  if (name === 'dashboard') {
    void refreshDashboard();
  }
  if (name === 'agents') {
    void loadAgentOrg();
  }
  if (name === 'browser') {
    void loadLocalDomains();
    void loadBrowserPermissions();
  }
  if (name === 'rag') {
    void loadRagStatus();
  }
  if (name === 'workers') {
    void handle(loadGroups)();
    void refreshFleet();
    void refreshFleetJob();
    void discoverGroups({silent: true, autoJoin: true});
  }
  if (name === 'updates') void checkUpdates();
  if (name === 'settings') {
    void loadTerminalStatus();
    void loadAuditLogs();
  }
}
for (const button of document.querySelectorAll('[data-view]')) button.onclick = () => view(button.dataset.view);
$('media-link').onclick = () => view('media');
for (const button of document.querySelectorAll('[data-prompt]')) {
  button.onclick = () => { $('prompt').value = button.dataset.prompt; $('prompt').focus(); };
}

function bubble(target, sender, text = '') {
  const node = document.createElement('article');
  node.className = 'entry' + (sender === 'คุณ' ? ' user' : '');
  const label = document.createElement('strong');
  label.textContent = sender;
  node.append(label, document.createTextNode(text));
  $(target).append(node);
  if (target === 'chat-log') $('intro').hidden = true;
  $(target).scrollTop = $(target).scrollHeight;
  return node;
}
const objectUrls = new Set();
async function showOutput(target, file) {
  const raw = await api('file/' + encodeURIComponent(file));
  const extension = file.split('.').pop();
  const mimes = {png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp',
    gif: 'image/gif', mp4: 'video/mp4', webm: 'video/webm', mov: 'video/quicktime'};
  const mime = mimes[extension] || 'application/octet-stream';
  const url = URL.createObjectURL(new Blob([raw], {type: mime}));
  objectUrls.add(url);
  const entry = bubble(target, 'PASADHI', 'สร้างไฟล์เสร็จแล้ว');
  const preview = document.createElement(mime.startsWith('video/') ? 'video' : 'img');
  preview.src = url;
  if (preview instanceof HTMLVideoElement) preview.controls = true;
  else preview.alt = 'ผลลัพธ์จากโมเดลบนเครื่อง';
  const download = document.createElement('a');
  download.textContent = 'ดาวน์โหลด .' + extension;
  download.href = url;
  download.download = 'pasadhi-output.' + extension;
  entry.append(preview, download);
}

async function upload(file) {
  if (!file || file.size > 12 * 1024 * 1024) throw new Error('เลือกไฟล์ขนาดไม่เกิน 12 MB');
  const encoded = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
  return (await api('attach', {name: file.name, data: encoded})).file;
}
const MAX_CHAT_ATTACHMENTS = 12;
const CHAT_URL_RE = /https?:\/\/[^\s<>"'`)\]]+/gi;

function fileIconFor(name) {
  const ext = (String(name || '').split('.').pop() || '').toLowerCase();
  if (['png', 'jpg', 'jpeg', 'webp', 'gif', 'bmp', 'tif', 'tiff', 'svg'].includes(ext)) return '🖼';
  if (['wav', 'mp3', 'm4a', 'flac', 'ogg', 'aac', 'opus'].includes(ext)) return '🎵';
  if (['mp4', 'mov', 'mkv', 'webm', 'avi', 'm4v'].includes(ext)) return '🎬';
  if (['stl', 'obj', 'ply', 'dxf', 'gltf', 'glb', 'step', 'stp', 'iges', 'igs', 'fbx'].includes(ext)) return '🧊';
  if (ext === 'pdf') return '📑';
  return '📄';
}

function formatBytesShort(bytes) {
  const n = Number(bytes) || 0;
  if (n >= 1024 * 1024) return (n / (1024 * 1024)).toFixed(1) + ' MB';
  if (n >= 1024) return Math.max(1, Math.round(n / 1024)) + ' KB';
  return n ? n + ' B' : '';
}

function renderAttachmentsTray() {
  attachment = attachments[0]?.file || null;
  const tray = $('attachments-tray');
  const legacyBtn = $('remove-attachment');
  if (legacyBtn) legacyBtn.hidden = true;
  if (tray) {
    tray.replaceChildren();
    tray.hidden = attachments.length === 0;
    for (let i = 0; i < attachments.length; i++) {
      const item = attachments[i];
      const chip = document.createElement('span');
      chip.className = 'attachment-chip';
      const icon = document.createElement('i');
      icon.setAttribute('aria-hidden', 'true');
      icon.textContent = fileIconFor(item.name);
      const label = document.createElement('span');
      label.className = 'attachment-chip-preview';
      label.textContent = item.name;
      label.title = 'คลิกเพื่อเปิดดูใน Side Window: ' + item.name;
      label.onclick = () => { void previewInSideWindow({attachment: item.file, name: item.name}); };
      chip.append(icon, label);
      if (item.size) {
        const sz = document.createElement('small');
        sz.textContent = formatBytesShort(item.size);
        chip.appendChild(sz);
      }
      const rm = document.createElement('button');
      rm.type = 'button';
      rm.setAttribute('aria-label', 'เอาไฟล์ ' + item.name + ' ออก');
      rm.textContent = '×';
      rm.onclick = () => {
        attachments.splice(i, 1);
        renderAttachmentsTray();
      };
      chip.appendChild(rm);
      tray.appendChild(chip);
    }
    if (attachments.length > 1) {
      const clearAll = document.createElement('button');
      clearAll.type = 'button';
      clearAll.className = 'quiet storage-mini-btn';
      clearAll.textContent = `ล้างทั้งหมด (${attachments.length})`;
      clearAll.onclick = () => {
        attachments = [];
        renderAttachmentsTray();
      };
      tray.appendChild(clearAll);
    }
  }
  const ocrBtn = $('ocr-attachment');
  if (ocrBtn) {
    const firstOcr = attachments.find(a => /\.(pdf|png|jpe?g|webp|bmp|tiff?)$/i.test(String(a.file)));
    ocrBtn.hidden = !firstOcr;
    ocrBtn.dataset.file = firstOcr?.file || '';
  }
}

function attach(file, label, size = 0) {
  if (!file) {
    attachments = [];
    renderAttachmentsTray();
    return;
  }
  if (attachments.length >= MAX_CHAT_ATTACHMENTS) {
    throw new Error(`แนบได้สูงสุด ${MAX_CHAT_ATTACHMENTS} ไฟล์ต่อครั้ง`);
  }
  attachments.push({file, name: label || file, size});
  renderAttachmentsTray();
}

async function addMultiFiles(fileList) {
  const files = Array.from(fileList || []).filter(Boolean);
  if (!files.length) return;
  const remaining = MAX_CHAT_ATTACHMENTS - attachments.length;
  if (remaining <= 0) throw new Error(`แนบได้สูงสุด ${MAX_CHAT_ATTACHMENTS} ไฟล์ต่อครั้ง`);
  const batch = files.slice(0, remaining);
  let added = 0;
  for (let i = 0; i < batch.length; i++) {
    const f = batch[i];
    status(`กำลังอัปโหลดไฟล์ (${i + 1}/${batch.length}): ${f.name}…`);
    const uploaded = await upload(f);
    attachments.push({file: uploaded, name: f.name, size: f.size || 0});
    added++;
    renderAttachmentsTray();
  }
  const skipped = files.length - batch.length;
  const msg = skipped > 0
    ? `แนบไฟล์แล้ว ${added} ไฟล์ (ข้าม ${skipped} ไฟล์เพราะครบสูงสุด ${MAX_CHAT_ATTACHMENTS} ไฟล์)`
    : `แนบไฟล์พร้อมอ่านรวมกับ Prompt แล้ว ${added} ไฟล์`;
  status(msg);
}

function detectPromptUrls() {
  const text = $('prompt')?.value || '';
  const matches = text.match(CHAT_URL_RE) || [];
  const unique = [];
  for (const raw of matches) {
    const clean = raw.replace(/[.,;:!?]+$/, '');
    if (clean && !unique.includes(clean)) unique.push(clean);
    if (unique.length >= 5) break;
  }
  return unique;
}

function renderChatUrlBar() {
  const bar = $('chat-url-bar');
  const pills = $('chat-url-pills');
  if (!bar || !pills) return;
  const urls = detectPromptUrls();
  bar.hidden = urls.length === 0;
  pills.replaceChildren();
  if (!urls.length) return;
  const intro = document.createElement('strong');
  intro.textContent = `🔗 จะอ่านเว็บ ${urls.length} ลิงก์พร้อม Prompt:`;
  pills.appendChild(intro);
  for (const u of urls) {
    const pill = document.createElement('span');
    pill.className = 'chat-url-pill';
    try {
      const parsed = new URL(u);
      pill.textContent = parsed.host + (parsed.pathname && parsed.pathname !== '/' ? parsed.pathname : '');
    } catch {
      pill.textContent = u;
    }
    pill.title = 'คลิกเพื่อเปิดดูเว็บนี้ใน Side Window: ' + u;
    pill.style.cursor = 'pointer';
    pill.onclick = () => { void previewInSideWindow({url: u}); };
    pills.appendChild(pill);
  }
}

$('remove-attachment').onclick = () => attach(null, '');
if ($('ocr-attachment')) {
  $('ocr-attachment').onclick = handle(async () => {
    const targetFile = $('ocr-attachment').dataset.file || attachment;
    if (!targetFile) return;
    $('ocr-attachment').disabled = true;
    status('กำลังอ่านเอกสารและแปลง OCR / PDF → Markdown บนเครื่อง…');
    try {
      const res = await api('ocr', {attachment: targetFile});
      bubble('chat-log', `OCR → Markdown (${res.filename} · ${res.engine})`, res.markdown);
      status(`แปลง ${res.filename} เป็น Markdown แล้ว (${res.pages} หน้า)`);
    } finally {
      $('ocr-attachment').disabled = false;
    }
  });
}

let cachedSkills = [];
function renderSkills(items = []) {
  cachedSkills = Array.isArray(items) ? items : [];
  if ($('skills-toggle')) {
    $('skills-toggle').textContent = `★ Skills (${cachedSkills.length})`;
  }
  const box = $('skills-list');
  if (!box) return;
  box.replaceChildren();
  if (!cachedSkills.length) {
    const note = document.createElement('p');
    note.className = 'device-note';
    note.textContent = 'ยังไม่มี Skill ที่บันทึกไว้ — พิมพ์สั่ง AI ในแชตให้สร้าง Skill หรือกด "+ สร้าง Skill ใหม่ด้วยตัวเอง" ด้านล่าง';
    box.appendChild(note);
    return;
  }
  for (const sk of cachedSkills) {
    const card = document.createElement('div');
    card.className = 'skill-item';

    const info = document.createElement('div');
    info.className = 'skill-info';

    const head = document.createElement('div');
    head.className = 'skill-head';
    const title = document.createElement('strong');
    title.textContent = sk.name;
    head.appendChild(title);

    const badge = document.createElement('span');
    badge.className = 'skill-badge' + (sk.created_by === 'ai' ? ' ai' : '');
    badge.textContent = sk.created_by === 'ai' ? 'AI สร้างเอง' : 'ผู้ใช้สร้าง';
    head.appendChild(badge);

    if (sk.always_on) {
      const always = document.createElement('span');
      always.className = 'skill-badge';
      always.textContent = 'Auto';
      head.appendChild(always);
    }

    const meta = document.createElement('small');
    meta.className = 'hardware-detail';
    const trigs = Array.isArray(sk.triggers) && sk.triggers.length ? ' · triggers: ' + sk.triggers.join(', ') : '';
    meta.textContent = (sk.description || sk.slug) + trigs;

    info.append(head, meta);

    const del = document.createElement('button');
    del.type = 'button';
    del.className = 'quiet storage-mini-btn';
    del.textContent = 'ลบ';
    del.onclick = handle(async () => {
      const updated = await api('skills', {delete: sk.slug, workspace: $('workspace').value.trim()});
      renderSkills(updated.skills);
      status(`ลบ Skill "${sk.name}" แล้ว`);
    });

    card.append(info, del);
    box.appendChild(card);
  }
}

if ($('skills-toggle')) {
  $('skills-toggle').onclick = () => {
    const panel = $('skills-panel');
    panel.hidden = !panel.hidden;
    $('skills-toggle').setAttribute('aria-expanded', String(!panel.hidden));
  };
}
if ($('save-skill')) {
  $('save-skill').onclick = handle(async () => {
    const name = $('skill-name').value.trim();
    const triggers = $('skill-triggers').value.trim();
    const description = $('skill-desc').value.trim();
    const instructions = $('skill-instructions').value.trim();
    const always_on = $('skill-always-on').checked;
    if (!name || !instructions) throw new Error('ระบุชื่อและขั้นตอนของ Skill ก่อนบันทึก');
    const updated = await api('skills', {
      name,
      triggers,
      description,
      instructions,
      always_on,
      scope: 'global',
      workspace: $('workspace').value.trim(),
    });
    $('skill-name').value = '';
    $('skill-triggers').value = '';
    $('skill-desc').value = '';
    $('skill-instructions').value = '';
    $('skill-always-on').checked = false;
    renderSkills(updated.skills);
    status(`บันทึก Skill "${name}" เรียบร้อยแล้ว`);
  });
}
if ($('workspace-granted')) {
  $('workspace-granted').onchange = handle(async () => {
    const granted = $('workspace-granted').checked;
    await api('workspace-permissions', {granted});
    status(granted
      ? 'เปิดสิทธิ์ Workspace แล้ว (AI อ่าน/สร้างไฟล์ & OCR PDF → Markdown ได้)'
      : 'ปิดสิทธิ์แก้ไข/อ่านไฟล์ใน Workspace แล้ว');
  });
}

const resourceKeys = ['cpu', 'ram', 'gpu', 'disk'];
let realtimeShareTimer = null;
function scheduleRealtimeShareSave() {
  clearTimeout(realtimeShareTimer);
  realtimeShareTimer = setTimeout(handle(async () => {
    const saved = await api('settings', {
      cpu_pct: Number($('cpu').value),
      ram_pct: Number($('ram').value),
      gpu_pct: Number($('gpu').value),
      disk_pct: Number($('disk').value),
      paused: $('paused').checked,
    });
    setShare(saved);
    status('ปรับทรัพยากรฮาร์ดแวร์แบบ Realtime แล้ว (ไม่กระทบการทำงานระบบอื่น)');
  }), 300);
}
for (const key of resourceKeys) {
  const number = $(key);
  const range = $(key + '-range');
  range.oninput = () => { number.value = range.value; scheduleRealtimeShareSave(); };
  number.oninput = () => {
    if (Number.isFinite(number.valueAsNumber)) {
      range.value = number.value;
      scheduleRealtimeShareSave();
    }
  };
  number.onchange = () => { number.value = range.value; scheduleRealtimeShareSave(); };
}
$('paused').onchange = scheduleRealtimeShareSave;

function setShare(data) {
  share = data;
  for (const key of resourceKeys) $(key).value = $(key + '-range').value = share[key + '_pct'];
  $('paused').checked = share.paused;
  const button = $('share-toggle');
  button.disabled = false;
  button.textContent = share.paused ? 'เปิดการแชร์' : 'พักการแชร์';
  $('share-summary').textContent = (share.paused ? 'พักอยู่ · ' : '') +
    'CPU ' + share.cpu_pct + '% · RAM ' + share.ram_pct + '% · GPU ' + share.gpu_pct + '% · HDD ' + share.disk_pct + '%';
  button.closest('.share-card').classList.toggle('off', share.paused);
  void loadStorage();
  if (token) void api('vps-models').then(d => renderCatalog(d)).catch(() => {});
}

let lastStorage = null;
function driveKindLabel(kind) {
  if (kind === 'network') return 'NAS / Share';
  if (kind === 'removable') return 'USB / External';
  return 'Local Drive';
}
function renderStorage(device) {
  lastStorage = device;
  const gib = size => (size / 1024 ** 3).toFixed(2) + ' GiB';
  const detail = $('disk-detail');
  detail.textContent = (device.volume ? device.volume + ' · ' : '') + 'พื้นที่ว่างรวม ' + gib(device.free_bytes || 0);

  const list = $('storage-drives');
  if (list) {
    list.replaceChildren();
    const drives = Array.isArray(device.drives) ? device.drives : [];
    if (!drives.length) {
      const empty = document.createElement('p');
      empty.className = 'device-note';
      empty.textContent = 'ไม่พบไดรฟ์ที่พร้อมใช้งาน กด "+ เพิ่มไดรฟ์ / NAS" เพื่อระบุพาธเอง';
      list.appendChild(empty);
    } else {
      for (const drive of drives) {
        const row = document.createElement('div');
        row.className = 'storage-drive-row' + (drive.selected ? ' selected' : '') + (!drive.online ? ' offline' : '');

        const main = document.createElement('label');
        main.className = 'storage-drive-main';

        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.checked = Boolean(drive.selected);
        checkbox.onchange = handle(async () => {
          const currentSelected = new Set((lastStorage?.selected_paths) || []);
          if (checkbox.checked) currentSelected.add(drive.root);
          else currentSelected.delete(drive.root);
          renderStorage(await api('storage-paths', {paths: Array.from(currentSelected)}));
          status('อัปเดตรายการไดรฟ์สำหรับแชร์แล้ว');
        });

        const info = document.createElement('div');
        info.className = 'storage-drive-info';

        const topLine = document.createElement('div');
        topLine.className = 'storage-drive-top';

        const title = document.createElement('strong');
        title.textContent = drive.root;
        topLine.appendChild(title);

        const badge = document.createElement('span');
        badge.className = 'storage-badge kind-' + (drive.kind || 'local');
        badge.textContent = driveKindLabel(drive.kind) + (drive.fstype ? ' · ' + drive.fstype : '');
        topLine.appendChild(badge);

        if (drive.is_default) {
          const defBadge = document.createElement('span');
          defBadge.className = 'storage-badge kind-default';
          defBadge.textContent = 'หลัก';
          topLine.appendChild(defBadge);
        }

        const sub = document.createElement('small');
        sub.className = 'storage-drive-meta';
        if (!drive.online) {
          sub.textContent = 'ออฟไลน์ · ' + (drive.error || 'ไม่สามารถเข้าถึงได้');
        } else if (drive.reserved_bytes) {
          sub.textContent = 'ว่าง ' + gib(drive.free_bytes) + ' · จองแล้ว ' + gib(drive.reserved_bytes) +
            ' (' + (drive.mode === 'fixed-vhdx' ? 'VHDX' : 'IMG') + ')';
        } else {
          sub.textContent = 'ว่าง ' + gib(drive.free_bytes) + ' · จองได้ ' + gib(drive.requested_bytes) +
            ' (' + (drive.mode === 'fixed-vhdx' ? 'VHDX' : 'IMG ทุก OS/NAS') + ')';
        }

        info.append(topLine, sub);
        main.append(checkbox, info);
        row.appendChild(main);

        const controls = document.createElement('div');
        controls.className = 'storage-drive-actions';

        if (drive.selected && drive.online && !drive.reserved_bytes && drive.requested_bytes >= 64 * 1024 ** 2 && !share?.paused) {
          const reserveOne = document.createElement('button');
          reserveOne.type = 'button';
          reserveOne.className = 'subtle storage-mini-btn';
          reserveOne.textContent = 'จองไดรฟ์นี้';
          reserveOne.onclick = handle(async () => {
            if (!share || Number($('disk').value) !== share.disk_pct) {
              throw new Error('บันทึกเปอร์เซ็นต์ HDD ก่อนจองพื้นที่');
            }
            await start({kind: 'disk-reserve', target: drive.root}, 'storage-status');
          });
          controls.appendChild(reserveOne);
        }

        if (drive.online && drive.reserved_bytes > 0) {
          for (const [opCode, opLabel] of [
            ['expand', 'ขยาย'],
            ['shrink', 'ย่อ'],
            ['wipe', 'ล้างข้อมูล'],
            ['cancel', 'ยกเลิก'],
          ]) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = (opCode === 'wipe' || opCode === 'cancel' ? 'quiet' : 'subtle') + ' storage-mini-btn';
            btn.textContent = opLabel;
            btn.onclick = handle(() => openDriveOpDialog(drive, opCode));
            controls.appendChild(btn);
          }
        }

        if (drive.custom) {
          const removeBtn = document.createElement('button');
          removeBtn.type = 'button';
          removeBtn.className = 'quiet storage-mini-btn';
          removeBtn.textContent = 'เอาออก';
          removeBtn.onclick = handle(async () => {
            renderStorage(await api('storage-paths', {remove: drive.root}));
            status('นำรายการไดรฟ์/NAS ออกจากลิสต์แล้ว (ไม่ได้ลบไฟล์จริง)');
          });
          controls.appendChild(removeBtn);
        }

        if (controls.childElementCount) row.appendChild(controls);
        list.appendChild(row);
      }
    }
  }

  const reservable = Number(device.reservable_count ?? (device.reserved_bytes ? 0 : (device.requested_bytes >= 64 * 1024 ** 2 ? 1 : 0)));
  $('reserve-disk').disabled = !device.supported || share?.paused || reservable <= 0;
  if (device.reserved_bytes && reservable > 0) {
    $('storage-status').textContent = 'จองแล้วรวม ' + gib(device.reserved_bytes) +
      ' · ยังจองเพิ่มได้อีก ' + reservable + ' ไดรฟ์ (รวมเป้าหมาย ' + gib(device.requested_bytes) + ')';
  } else if (device.reserved_bytes) {
    $('storage-status').textContent = 'จองแล้วรวม ' + gib(device.reserved_bytes) + ' · ' + device.path;
  } else if (device.selected_count === 0) {
    $('storage-status').textContent = 'เลือกอย่างน้อย 1 ไดรฟ์หรือ NAS ด้านบนเพื่อแชร์พื้นที่เก็บข้อมูล';
  } else {
    const modeText = device.mode === 'fixed-vhdx'
      ? 'VHDX แบบ fixed'
      : device.mode === 'multi-drive'
        ? 'Multi-Drive / NAS (VHDX + Preallocated IMG)'
        : 'ไฟล์ดิสก์แบบจองพื้นที่จริง (รองรับทุก OS และ NAS)';
    $('storage-status').textContent = 'จองได้รวม ' + gib(device.requested_bytes) + ' · ' + modeText;
  }
}
async function loadStorage() {
  try {
    renderStorage(await api('storage'));
    await loadExpandRequests();
  }
  catch (error) { $('storage-status').textContent = error.message; }
}

let activeDriveOp = null;
async function loadExpandRequests() {
  const box = $('storage-expand-requests');
  if (!box) return;
  try {
    const {requests} = await api('storage-expand-requests');
    box.replaceChildren();
    const pending = (requests || []).filter(r => r.status === 'pending');
    for (const req of pending) {
      const card = document.createElement('div');
      card.className = 'domain-card';
      const head = document.createElement('div');
      head.className = 'domain-card-head';
      const text = document.createElement('strong');
      text.textContent = `คำขอขยาย Disk จาก ${req.requester} (+${req.needed_gib} GiB สำหรับ ${req.operation})`;
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'primary storage-mini-btn';
      btn.textContent = 'อนุมัติขยาย Disk';
      btn.onclick = handle(async () => {
        await api('storage-expand-approve', {id: req.id, added_gib: req.needed_gib});
        await loadExpandRequests();
        status('อนุมัติคำขอขยาย Disk ให้เครื่องในกลุ่มแล้ว');
      });
      head.append(text, btn);
      card.appendChild(head);
      box.appendChild(card);
    }
  } catch { /* ignore when not connected */ }
}

function updateDriveOpButtons() {
  if (!activeDriveOp) return;
  const needLoss = Boolean(activeDriveOp.plan?.requires_permanent_loss_confirmation);
  const confirmed = Boolean($('drive-op-confirm-loss')?.checked);
  if ($('drive-op-confirm')) $('drive-op-confirm').disabled = needLoss && !confirmed;
}

async function planActiveDriveOp() {
  if (!activeDriveOp) return;
  const payload = {
    target: activeDriveOp.drive.root,
    operation: activeDriveOp.operation,
    plan_only: true,
  };
  if (activeDriveOp.operation === 'expand' || activeDriveOp.operation === 'shrink') {
    payload.new_size_gib = Number($('drive-op-size').value);
  }
  const plan = await api('storage-manage', payload);
  activeDriveOp.plan = plan;
  $('drive-op-warning').textContent = plan.warning_th;
  $('drive-op-expand-peer-wrap').hidden = !plan.needs_peer_expansion_approval;
  $('drive-op-loss-wrap').hidden = !plan.requires_permanent_loss_confirmation;
  $('drive-op-confirm-loss').checked = false;
  updateDriveOpButtons();
}

async function openDriveOpDialog(drive, operation) {
  const titles = {
    expand: 'ขยายพื้นที่แชร์ดิสก์ (ไม่กระทบระบบอื่น)',
    shrink: 'ย่อพื้นที่แชร์ดิสก์ (ย้ายข้อมูลไปกลุ่มก่อน)',
    wipe: 'ล้างข้อมูลในไฟล์แชร์ดิสก์',
    cancel: 'ยกเลิกการแชร์ดิสก์นี้ (ย้ายข้อมูลไปกลุ่มก่อน)',
  };
  activeDriveOp = {drive, operation, plan: null};
  $('drive-op-title').textContent = titles[operation] || 'จัดการพื้นที่ดิสก์';
  $('drive-op-target').textContent = `${drive.root} · จองอยู่ ${(drive.reserved_bytes / 1024**3).toFixed(2)} GiB · ว่าง ${(drive.free_bytes / 1024**3).toFixed(2)} GiB`;
  const needSize = operation === 'expand' || operation === 'shrink';
  $('drive-op-size-wrap').hidden = !needSize;
  if (needSize) {
    const curGib = drive.reserved_bytes / 1024**3;
    const suggested = operation === 'expand'
      ? Math.min((drive.reserved_bytes + drive.free_bytes) / 1024**3, curGib + 0.5)
      : Math.max(0.07, curGib * 0.5);
    $('drive-op-size').value = suggested.toFixed(2);
  }
  await planActiveDriveOp();
  if (!$('drive-op-dialog').open) $('drive-op-dialog').showModal();
}

if ($('drive-op-confirm-loss')) $('drive-op-confirm-loss').onchange = updateDriveOpButtons;
if ($('drive-op-replan')) $('drive-op-replan').onclick = handle(planActiveDriveOp);
if ($('drive-op-cancel')) $('drive-op-cancel').onclick = () => { $('drive-op-dialog').close(); activeDriveOp = null; };
if ($('drive-op-request-peer')) {
  $('drive-op-request-peer').onclick = handle(async () => {
    if (!activeDriveOp) return;
    const payload = {
      target: activeDriveOp.drive.root,
      operation: activeDriveOp.operation,
      request_peer_expand: true,
      confirm_permanent_data_loss: false,
    };
    if (activeDriveOp.operation === 'shrink') payload.new_size_gib = Number($('drive-op-size').value);
    const res = await api('storage-manage', payload);
    $('drive-op-warning').textContent = 'ส่งคำขออนุมัติขยาย Disk ไปยังเครื่องอื่นในกลุ่มแล้ว · รอการอนุมัติหรือติ๊กยืนยันด้านล่างเพื่อดำเนินการทันที';
    await loadExpandRequests();
    status('ส่งคำขออนุมัติขยาย Disk ไปยังเครื่องในกลุ่มแล้ว');
  });
}
if ($('drive-op-confirm')) {
  $('drive-op-confirm').onclick = handle(async () => {
    if (!activeDriveOp) return;
    const payload = {
      target: activeDriveOp.drive.root,
      operation: activeDriveOp.operation,
      confirm_permanent_data_loss: $('drive-op-confirm-loss').checked,
    };
    if (activeDriveOp.operation === 'expand' || activeDriveOp.operation === 'shrink') {
      payload.new_size_gib = Number($('drive-op-size').value);
    }
    const res = await api('storage-manage', payload);
    if (res.requires_confirmation) {
      $('drive-op-warning').textContent = res.plan?.warning_th || 'กรุณาติ๊กยืนยันการสูญหายของข้อมูลถาวรก่อนดำเนินการ';
      return;
    }
    $('drive-op-dialog').close();
    activeDriveOp = null;
    if (res.storage) renderStorage(res.storage);
    status('ปรับจัดการพื้นที่ดิสก์เรียบร้อยแล้วโดยไม่กระทบระบบอื่น');
  });
}
$('reserve-disk').onclick = handle(async () => {
  if (!share || Number($('disk').value) !== share.disk_pct) throw new Error('บันทึกเปอร์เซ็นต์ HDD ก่อนจองพื้นที่');
  $('reserve-disk').disabled = true;
  try { await start({kind: 'disk-reserve'}, 'storage-status'); }
  catch (error) { void loadStorage(); throw error; }
});
if ($('refresh-drives')) {
  $('refresh-drives').onclick = handle(async () => {
    await loadStorage();
    status('สแกนไดรฟ์และ NAS ใหม่แล้ว');
  });
}
if ($('add-storage-path')) {
  const addCustomDrive = handle(async () => {
    const input = $('custom-storage-path');
    const raw = input.value.trim();
    if (!raw) throw new Error('ระบุพาธไดรฟ์หรือ NAS ก่อนเพิ่ม');
    const updated = await api('storage-paths', {add: raw});
    input.value = '';
    renderStorage(updated);
    status('เพิ่มไดรฟ์ / NAS ในรายการแชร์แล้ว');
  });
  $('add-storage-path').onclick = addCustomDrive;
  $('custom-storage-path').addEventListener('keydown', event => {
    if (event.key === 'Enter') {
      event.preventDefault();
      addCustomDrive();
    }
  });
}
for (const kind of ['vault-init', 'vault-pack', 'vault-unpack']) {
  $(kind).onclick = handle(async () => {
    const workspace = $('workspace').value.trim();
    const source = $('vault-source').value.trim();
    const destination = $('vault-destination').value.trim();
    if (kind !== 'vault-init' && (!workspace || !source || !destination)) {
      $('vault-status').textContent = 'ระบุ Workspace ต้นทาง และปลายทางก่อน';
      return;
    }
    await start({kind, workspace, source, destination}, 'vault-status');
  });
}
$('settings-form').onsubmit = handle(async event => {
  event.preventDefault();
  const profile = readWorkProfileFromDom();
  const value = await api('settings', {
    cpu_pct: Number($('cpu').value),
    ram_pct: Number($('ram').value),
    gpu_pct: Number($('gpu').value),
    disk_pct: Number($('disk').value),
    paused: $('paused').checked,
    work_profile: profile,
  });
  await persistWorkProfile(profile, {immediate: true});
  setShare(value);
  status('บันทึกการตั้งค่า Workspace, โมเดล และฮาร์ดแวร์ลงเครื่องถาวรแล้ว');
});
$('share-toggle').onclick = handle(async () => {
  setShare(await api('settings', {...share, paused: !share.paused}));
  status(share.paused ? 'พักการแชร์แล้ว' : 'เปิดการแชร์แล้ว');
});

async function start(payload, target) {
  if (currentTask) throw new Error('กำลังทำงาน โปรดรอให้งานเสร็จ');
  if (recording || requestingMicrophone) throw new Error('หยุดการบันทึกเสียงก่อนเริ่มงานอื่น');
  if (capturingCamera) throw new Error('กำลังจับภาพจากกล้อง');
  currentTask = {target, kind: payload.kind, prompt: payload.prompt,
    vision: Boolean(payload.attachment), voice: payload.voice === true};
  document.querySelectorAll('.send, #media-form .primary').forEach(button => { button.disabled = true; });
  status('กำลังเตรียมงานบนเครื่อง…');
  try {
    await api('task', payload);
    if (payload.display_prompt || payload.prompt) bubble(target, 'คุณ', payload.display_prompt || payload.prompt);
  } catch (error) {
    finish();
    throw error;
  }
}
function finish() {
  currentTask = null;
  syncAgentInstallButton();
  document.querySelectorAll('.send, #media-form .primary').forEach(button => { button.disabled = false; });
}
$('private-memory-clear').onclick = handle(async () => {
  const workspace = $('workspace').value.trim();
  if (!workspace) throw new Error('โปรดเลือก Workspace ก่อน');
  if (!window.confirm('ล้างหน่วยความจำส่วนตัวที่บันทึกสำหรับ Workspace นี้หรือไม่')) return;
  await start({kind: 'memory-clear', workspace}, 'chat-log');
  conversation = [];
  conversationKey = '';
});
$('chat-form').onsubmit = handle(async event => {
  event.preventDefault();
  const prompt = $('prompt').value.trim();
  if (!prompt) return;
  const modeValue = $('preset').value;
  if (modeValue.startsWith(chatPresetPrefix)) {
    await start({kind: 'generate', prompt, preset: modeValue.slice(chatPresetPrefix.length)}, 'chat-log');
  } else {
    const workspace = $('workspace').value.trim();
    const selected = modeValue.startsWith(chatModelPrefix)
      ? modeValue.slice(chatModelPrefix.length).trim()
      : modelPicker.value.trim();
    if (selected && modelPicker.value !== selected) {
      if (!Array.from(modelPicker.options).some(opt => opt.value === selected)) {
        modelPicker.add(new Option(selected, selected));
      }
      modelPicker.value = selected;
    }
    void persistWorkProfile({workspace, model: selected}, {immediate: true});
    const vps = selected.startsWith(vpsPrefix);
    const model = vps ? selected.slice(vpsPrefix.length) : selected;
    if (!workspace || !model) {
      view('settings');
      status(!model ? 'ติดตั้งหรือเลือกโมเดล AI ก่อนเริ่มแชต' : 'ระบุพาธโฟลเดอร์ Workspace ก่อนส่งข้อความ');
      $(workspace ? 'model' : 'workspace').focus();
      return;
    }
    const privateMemory = $('private-memory').checked;
    if (privateMemory && !vps) throw new Error('เลือกโมเดล VPS สำหรับแชตที่ใช้หน่วยความจำส่วนตัว');
    const key = JSON.stringify([workspace, selected, privateMemory]);
    if (key !== conversationKey) { conversation = []; conversationKey = key; }
    const detectedUrls = detectPromptUrls();
    const sentAttachments = attachments.map(({file, name}) => ({file, name}));
    const chatPayload = {
      kind: 'chat',
      prompt,
      workspace,
      model,
      runtime: vps ? 'vps' : 'local',
      attachment: sentAttachments[0]?.file || null,
      attachments: sentAttachments,
      urls: detectedUrls,
      whisper_model: $('whisper-model')?.value || '',
      whisper_program: $('whisper')?.value || 'whisper-cli',
      language: $('language')?.value || 'auto',
      private_memory: privateMemory,
      history: conversation.slice(-12),
    };
    const bubbleParts = [prompt];
    if (sentAttachments.length) {
      bubbleParts.push('📎 ไฟล์แนบ: ' + sentAttachments.map(a => a.name).join(', '));
    }
    if (detectedUrls.length) {
      bubbleParts.push('🔗 อ่านลิงก์เว็บ: ' + detectedUrls.join(', '));
    }
    chatPayload.display_prompt = bubbleParts.join('\n');
    await start(chatPayload, 'chat-log');
    attachments = [];
    renderAttachmentsTray();
  }
  $('prompt').value = '';
  renderChatUrlBar();
});
$('prompt').oninput = () => renderChatUrlBar();
function insertPromptText(snippet) {
  const el = $('prompt');
  if (!el || !snippet) return;
  const start = typeof el.selectionStart === 'number' ? el.selectionStart : el.value.length;
  const end = typeof el.selectionEnd === 'number' ? el.selectionEnd : el.value.length;
  const next = el.value.slice(0, start) + snippet + el.value.slice(end);
  el.value = next.slice(0, 24000);
  const pos = Math.min(start + snippet.length, el.value.length);
  try { el.setSelectionRange(pos, pos); } catch { /* ignore */ }
  renderChatUrlBar();
}
function normalizeClipboardFiles(fileListOrItems, allowImageItems = true) {
  const out = [];
  const seen = new Set();
  const pushFile = (f) => {
    if (!f || !f.size) return;
    let name = (f.name || '').trim();
    if (!name || /^image\.(png|jpe?g|webp|gif)$/i.test(name) || name === 'blob') {
      const ext = (f.type || '').split('/')[1]?.replace('jpeg', 'jpg')?.replace(/[^a-z0-9]/gi, '') || 'png';
      name = `clipboard-${Date.now()}-${out.length + 1}.${ext}`;
      f = new File([f], name, {type: f.type || 'image/png'});
    }
    const key = `${name}:${f.size}:${f.type}`;
    if (!seen.has(key)) {
      seen.add(key);
      out.push(f);
    }
  };
  if (fileListOrItems?.files) {
    for (const f of fileListOrItems.files) pushFile(f);
  }
  if (allowImageItems && fileListOrItems?.items) {
    for (const item of fileListOrItems.items) {
      if (item.kind === 'file') {
        const f = item.getAsFile?.();
        if (f) pushFile(f);
      }
    }
  }
  return out;
}
function extractUrlFromHtmlOrUriList(cd) {
  const uriList = cd?.getData?.('text/uri-list') || '';
  for (const line of uriList.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (trimmed && !trimmed.startsWith('#') && /^https?:\/\//i.test(trimmed)) return trimmed;
  }
  const html = cd?.getData?.('text/html') || '';
  const m = html.match(/href=["'](https?:\/\/[^"']+)["']/i);
  return m ? m[1] : '';
}
$('prompt').onpaste = handle(async event => {
  const cd = event.clipboardData;
  if (!cd) return;
  const plainText = cd.getData?.('text/plain') || '';
  const extraUrl = !plainText ? extractUrlFromHtmlOrUriList(cd) : '';
  const hasRealFiles = Boolean(cd.files && cd.files.length > 0);
  const files = normalizeClipboardFiles(cd, hasRealFiles || !plainText);
  if (files.length > 0) {
    if (!plainText && !extraUrl) event.preventDefault();
    await addMultiFiles(files);
  }
  if (extraUrl) {
    event.preventDefault();
    insertPromptText(extraUrl);
  } else {
    setTimeout(renderChatUrlBar, 0);
  }
});
if ($('paste-clipboard')) {
  $('paste-clipboard').onclick = handle(async () => {
    let pastedAny = false;
    if (navigator.clipboard?.read) {
      try {
        const items = await navigator.clipboard.read();
        const filesToAdd = [];
        let clipText = '';
        let clipUrl = '';
        for (const item of items) {
          for (const type of item.types || []) {
            if (type.startsWith('image/')) {
              const blob = await item.getType(type);
              const ext = type.split('/')[1]?.replace('jpeg', 'jpg')?.replace(/[^a-z0-9]/gi, '') || 'png';
              filesToAdd.push(new File([blob], `clipboard-${Date.now()}-${filesToAdd.length + 1}.${ext}`, {type}));
            } else if (type === 'text/plain' && !clipText) {
              clipText = await (await item.getType(type)).text();
            } else if (type === 'text/uri-list' && !clipUrl) {
              const rawUri = await (await item.getType(type)).text();
              const line = rawUri.split(/\r?\n/).map(s => s.trim()).find(s => s && !s.startsWith('#') && /^https?:\/\//i.test(s));
              if (line) clipUrl = line;
            } else if (type === 'text/html' && !clipUrl) {
              const html = await (await item.getType(type)).text();
              const m = html.match(/href=["'](https?:\/\/[^"']+)["']/i);
              if (m) clipUrl = m[1];
            }
          }
        }
        if (filesToAdd.length) {
          await addMultiFiles(filesToAdd);
          pastedAny = true;
        }
        const textToInsert = clipText || clipUrl;
        if (textToInsert) {
          insertPromptText(textToInsert);
          pastedAny = true;
        }
      } catch { /* fall back to readText below */ }
    }
    if (!pastedAny && navigator.clipboard?.readText) {
      try {
        const text = await navigator.clipboard.readText();
        if (text) {
          insertPromptText(text);
          pastedAny = true;
        }
      } catch { /* clipboard permission denied */ }
    }
    if (pastedAny) {
      status('วางข้อมูลจาก Clipboard แล้ว');
    } else {
      $('prompt').focus();
      status('กด Ctrl+V ในช่องข้อความเพื่อวาง Text, รูปภาพ หรือ URL ได้ทันที');
    }
  });
}
if ($('chat-allow-internet')) {
  $('chat-allow-internet').onchange = handle(async () => {
    const enabled = $('chat-allow-internet').checked;
    const saved = await api('browser-permissions', {
      internet_enabled: enabled,
      allowed_domains: $('browser-allow-domains')?.value?.trim() || '',
    });
    if (typeof applyBrowserPermissions === 'function') applyBrowserPermissions(saved);
    status(enabled ? 'เปิดสิทธิ์อ่านลิงก์เว็บภายนอกในแชตแล้ว' : 'ปิดสิทธิ์อ่านลิงก์เว็บภายนอกแล้ว (อ่านได้เฉพาะ *.pasadhi.local)');
  });
}
(() => {
  const dropZone = $('chat-form');
  const overlay = $('drop-overlay');
  if (!dropZone) return;
  let dragDepth = 0;
  const setDrag = active => {
    dropZone.classList.toggle('drag-over', active);
    if (overlay) overlay.hidden = !active;
  };
  for (const evName of ['dragenter', 'dragover']) {
    dropZone.addEventListener(evName, event => {
      event.preventDefault();
      event.stopPropagation();
      if (evName === 'dragenter') dragDepth++;
      setDrag(true);
    });
  }
  dropZone.addEventListener('dragleave', event => {
    event.preventDefault();
    event.stopPropagation();
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0) setDrag(false);
  });
  dropZone.addEventListener('drop', handle(async event => {
    event.preventDefault();
    event.stopPropagation();
    dragDepth = 0;
    setDrag(false);
    const dt = event.dataTransfer;
    if (dt?.files && dt.files.length > 0) {
      await addMultiFiles(dt.files);
      $('prompt')?.focus();
      return;
    }
    const droppedLink = (dt?.getData('text/uri-list') || dt?.getData('text/plain') || '').trim();
    if (/^https?:\/\//i.test(droppedLink)) {
      const box = $('prompt');
      const prefix = box.value && !/\s$/.test(box.value) ? '\n' : '';
      box.value += prefix + droppedLink + '\n';
      renderChatUrlBar();
      box.focus();
      status('วางลิงก์เว็บลงในช่องแชตแล้ว พิมพ์คำสั่งต่อได้เลย');
    }
  }));
})();
$('prompt').onkeydown = event => {
  if (event.key !== 'Enter' || event.isComposing) return;
  if (event.ctrlKey || event.metaKey) {
    event.preventDefault();
    $('chat-form').requestSubmit();
    return;
  }
  const value = $('prompt').value;
  if (!event.shiftKey && !event.altKey && !value.includes('\n')) {
    event.preventDefault();
    if (value.trim()) $('chat-form').requestSubmit();
  }
};
$('clear-chat').onclick = () => {
  if (currentTask) return status('รอให้งานเสร็จก่อนล้างแชต');
  $('chat-log').replaceChildren();
  $('intro').hidden = false;
  conversation = [];
  attach(null, '');
};
$('image-file').onchange = handle(async event => {
  if (event.target.files?.length) await addMultiFiles(event.target.files);
  event.target.value = '';
});
async function refreshDevices() {
  if (!navigator.mediaDevices?.enumerateDevices) return;
  let devices;
  try { devices = await navigator.mediaDevices.enumerateDevices(); }
  catch { return; }
  for (const [id, kind] of [['camera-device', 'videoinput'], ['mic-device', 'audioinput']]) {
    const select = $(id), selected = select.value;
    const options = [new Option('อัตโนมัติ · ค่าเริ่มต้นของเครื่อง', '')];
    for (const device of devices) {
      if (device.kind === kind && device.deviceId && device.label &&
          device.deviceId !== 'default' && device.deviceId !== 'communications') {
        options.push(new Option(device.label, device.deviceId));
      }
    }
    select.replaceChildren(...options);
    if (options.some(option => option.value === selected)) select.value = selected;
  }
}

function deviceConstraint(id) {
  const selected = $(id).value;
  return selected ? {deviceId: {exact: selected}} : true;
}

async function captureCamera() {
  if (currentTask || recording || requestingMicrophone || capturingCamera) {
    throw new Error('รอให้งานปัจจุบันเสร็จก่อนเปิดกล้อง');
  }
  if (!navigator.mediaDevices?.getUserMedia) throw new Error('เบราว์เซอร์ไม่รองรับกล้องในหน้านี้');
  capturingCamera = true;
  const video = document.createElement('video');
  video.muted = true;
  video.playsInline = true;
  let stream;
  try {
    status('กำลังเปิดกล้อง…');
    stream = await navigator.mediaDevices.getUserMedia({video: deviceConstraint('camera-device')});
    if (stopped) return;
    void refreshDevices();
    video.srcObject = stream;
    await video.play();
    if (!video.videoWidth || !video.videoHeight) throw new Error('กล้องยังไม่ส่งภาพ');
    const scale = Math.min(1, 1920 / video.videoWidth, 1080 / video.videoHeight);
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
    stream.getTracks().forEach(track => track.stop());
    const image = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', .92));
    if (!image) throw new Error('บันทึกภาพจากกล้องไม่สำเร็จ');
    if (stopped) return;
    attach(await upload(new File([image], 'camera.jpg', {type: 'image/jpeg'})), 'ภาพจากกล้อง');
    status('แนบภาพจากกล้องแล้ว');
  } finally {
    video.srcObject = null;
    stream?.getTracks().forEach(track => track.stop());
    capturingCamera = false;
  }
}

$('camera').onclick = handle(captureCamera);
navigator.mediaDevices?.addEventListener('devicechange', refreshDevices);
void refreshDevices();
function speech(kind, path, voice = false) {
  return start({kind, attachment: path, model: $('whisper-model').value,
    program: $('whisper').value, language: $('language').value, voice}, 'chat-log');
}

function voiceState(active) {
  $('mic').setAttribute('aria-pressed', String(active));
  $('mic-label').textContent = active ? 'หยุดพูดและถอดเสียง' : 'พิมพ์ด้วยเสียง';
}

const recordingFormats = [
  ['audio/webm;codecs=opus', 'webm'],
  ['audio/ogg;codecs=opus', 'ogg'],
  ['audio/mp4', 'm4a'],
];

async function toggleMicrophone() {
  if (recording) {
    if (recording.recorder.state !== 'inactive') recording.recorder.stop();
    return;
  }
  if (requestingMicrophone || currentTask || capturingCamera) return;
  if (!$('whisper-model').value.trim()) {
    view('settings');
    $('whisper-model').focus();
    throw new Error('ระบุพาธโมเดล Whisper GGML ก่อนพิมพ์ด้วยเสียง');
  }
  if (share?.paused || share?.cpu_pct === 0 || share?.ram_pct === 0) {
    throw new Error('เปิด Share Resource และตั้ง CPU/RAM ให้มากกว่า 0 ก่อนถอดเสียง');
  }
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    throw new Error('เบราว์เซอร์ไม่รองรับการอัดเสียงในหน้านี้ ให้เลือกไฟล์เสียง');
  }
  const format = recordingFormats.find(([mime]) => MediaRecorder.isTypeSupported(mime));
  if (!format) throw new Error('เบราว์เซอร์ไม่มีรูปแบบเสียงที่รองรับ');
  requestingMicrophone = true;
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio: deviceConstraint('mic-device')});
    if (stopped) return;
    void refreshDevices();
    const [mime, extension] = format;
    const recorder = new MediaRecorder(stream, {mimeType: mime, audioBitsPerSecond: 64000});
    const chunks = [];
    const capture = {recorder, stream, timer: null, aborted: false};
    const release = () => {
      clearTimeout(capture.timer);
      stream.getTracks().forEach(track => track.stop());
      if (recording === capture) {
        recording = null;
        voiceState(false);
      }
    };
    recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
    recorder.onerror = () => {
      capture.aborted = true;
      release();
      status('บันทึกเสียงไม่สำเร็จ');
    };
    recorder.onstop = handle(async () => {
      release();
      if (capture.aborted || stopped) return;
      const file = new File(chunks, 'dictation.' + extension, {type: mime});
      if (!file.size) throw new Error('ไม่มีเสียงที่บันทึกได้');
      status('กำลังเตรียมถอดเสียงบนเครื่อง…');
      await speech('transcribe', await upload(file), true);
    });
    recorder.start();
    recording = capture;
    capture.timer = setTimeout(() => {
      if (recorder.state !== 'inactive') recorder.stop();
    }, 60000);
    voiceState(true);
    status('กำลังบันทึกเสียง · กดไมค์อีกครั้งเพื่อถอดเสียง');
  } finally {
    requestingMicrophone = false;
    if (stream && !recording) stream.getTracks().forEach(track => track.stop());
  }
}

const voiceCommands = new Map([
  ['ขึ้นบรรทัดใหม่', '\n'], ['บรรทัดใหม่', '\n'], ['new line', '\n'],
  ['เว้นวรรค', ' '], ['space', ' '], ['จุลภาค', ','], ['comma', ','],
  ['จุด', '.'], ['period', '.'], ['เครื่องหมายคำถาม', '?'], ['question mark', '?'],
]);

function insertSpeech(value, useCommands) {
  const prompt = $('prompt'), text = value.trim();
  if (!text) return status('ไม่พบข้อความในเสียงที่บันทึก');
  const command = useCommands && voiceCommands.get(text.toLowerCase().replace(/[.!?。]+$/u, '').trim());
  const position = prompt.selectionStart;
  const previous = prompt.value[position - 1];
  const separator = previous && !/\s/u.test(previous) ? ' ' : '';
  prompt.setRangeText(command || separator + text, position, prompt.selectionEnd, 'end');
  if (!$('chat').hidden) prompt.focus();
  status('ตรวจข้อความก่อนส่ง');
}

$('mic').onclick = handle(toggleMicrophone);
$('audio-file').onchange = handle(async event => {
  if (event.target.files[0]) await speech('transcribe', await upload(event.target.files[0]));
  event.target.value = '';
});
$('media-preset').onchange = () => { $('custom').hidden = $('media-preset').value !== 'custom'; };
$('media-form').onsubmit = handle(async event => {
  event.preventDefault();
  const preset = $('media-preset').value, prompt = $('media-prompt').value.trim();
  if (!prompt) return;
  const workflow = preset === 'custom' ? await upload($('workflow').files[0]) : null;
  await start({kind: 'generate', preset, workflow, prompt, extension: $('extension').value}, 'media-log');
});
$('check').onclick = handle(() => start({kind: 'check'}, 'media-log'));
$('clip-file').onchange = handle(async event => {
  if (event.target.files[0]) await start({kind: 'clip', attachment: await upload(event.target.files[0])}, 'media-log');
  event.target.value = '';
});
async function review(allow) {
  if (!activeReview) return;
  await api('review', {id: activeReview.id, allow});
  $('review').close();
  activeReview = null;
}
$('approve').onclick = handle(() => review(true));
$('decline').onclick = handle(() => review(false));
$('review').oncancel = handle(event => { event.preventDefault(); return review(false); });
const desktopWindow = new URLSearchParams(location.search).get('window') === '1';
const isAndroidWindow = () => document.documentElement.classList.contains('android-window');
const fullscreenButton = $('fullscreen');
if (desktopWindow) {
  document.documentElement.classList.add('desktop-window');
  $('minimize').hidden = false;
}
if (desktopWindow || document.fullscreenEnabled) fullscreenButton.hidden = false;

function setFullscreen(active) {
  document.documentElement.classList.toggle('fullscreen', active);
  fullscreenButton.setAttribute('aria-pressed', String(active));
  const label = active ? 'ออกจากเต็มจอ' : 'เต็มจอ';
  fullscreenButton.setAttribute('aria-label', label);
  fullscreenButton.title = label;
}

fullscreenButton.onclick = handle(async () => {
  if (isAndroidWindow()) {
    location.href = 'pasadhi-window://fullscreen';
  } else if (desktopWindow) {
    fullscreenButton.disabled = true;
    try {
      setFullscreen((await api('fullscreen', {})).fullscreen);
    } finally {
      fullscreenButton.disabled = false;
    }
  } else if (document.fullscreenElement) {
    await document.exitFullscreen();
  } else {
    await document.documentElement.requestFullscreen();
  }
});
document.addEventListener('fullscreenchange', () => setFullscreen(Boolean(document.fullscreenElement)));
// Double-click titlebar to instantly toggle fullscreen / restore window
if ($('app-titlebar')) {
  $('app-titlebar').addEventListener('dblclick', event => {
    if (event.target instanceof Element && event.target.closest('button, select, input, label, a')) return;
    event.preventDefault();
    if (!fullscreenButton.disabled) fullscreenButton.click();
  });
}
document.addEventListener('keydown', event => {
  if (!desktopWindow || event.repeat) return;
  if (event.key === 'F11' || (event.key === 'Escape' &&
      fullscreenButton.getAttribute('aria-pressed') === 'true' && !$('review').open)) {
    event.preventDefault();
    if (!fullscreenButton.disabled) fullscreenButton.click();
  }
});

let activeResize = null;
if (desktopWindow) {
  for (const grip of document.querySelectorAll('[data-resize]')) {
    grip.onpointerdown = handle(async event => {
      if (activeResize || event.button !== 0 || !event.isPrimary) return;
      event.preventDefault();
      grip.setPointerCapture(event.pointerId);
      const controller = new AbortController();
      const {signal} = controller;
      const edge = grip.dataset.resize;
      const {screenX, screenY, pointerId} = event;
      let size, pending, measuring = true, sending = false;
      activeResize = controller;

      function finish() {
        controller.abort();
        if (!measuring && !sending && activeResize === controller) activeResize = null;
      }

      async function send() {
        if (!size || sending) return;
        sending = true;
        try {
          while (pending) {
            const point = pending;
            pending = null;
            const dx = point.screenX - screenX, dy = point.screenY - screenY;
            const width = size.width + (edge.includes('e') ? dx : edge.includes('w') ? -dx : 0);
            const height = size.height + (edge.includes('s') ? dy : edge.includes('n') ? -dy : 0);
            await api('resize', {edge, width: Math.max(1, Math.round(width)), height: Math.max(1, Math.round(height))});
          }
        } catch (error) {
          status(error.message);
          finish();
        } finally {
          sending = false;
          if (signal.aborted && activeResize === controller) activeResize = null;
        }
      }

      function move(point) {
        if (point.pointerId !== pointerId) return;
        if (point.type === 'pointermove' && !(point.buttons & 1)) {
          finish();
          return;
        }
        pending = point;
        void send();
      }

      window.addEventListener('pointermove', move, {signal, capture: true});
      window.addEventListener('pointerup', point => { move(point); finish(); }, {signal, capture: true});
      window.addEventListener('pointercancel', finish, {signal, capture: true});
      window.addEventListener('blur', finish, {signal});
      try {
        size = await api('resize', {});
      } catch (error) {
        finish();
        throw error;
      } finally {
        measuring = false;
        if (signal.aborted && (!size || !pending)) finish();
      }
      void send();
    });
  }
}

$('minimize').onclick = handle(async () => {
  if (isAndroidWindow()) {
    location.href = 'pasadhi-window://minimize';
    return;
  }
  await api('minimize', {});
});
$('quit').onclick = handle(async () => {
  await api('quit', {});
  if (isAndroidWindow()) {
    location.href = 'pasadhi-window://close';
  }
  stopped = true;
  if (recording) {
    recording.aborted = true;
    if (recording.recorder.state !== 'inactive') recording.recorder.stop();
    recording.stream.getTracks().forEach(track => track.stop());
  }
  token = '';
  sessionStorage.removeItem('pasadhi-session');
  $('share-toggle').disabled = true;
  status('ปิด PASADHI Work แล้ว · ปิดแท็บนี้ได้');
});

async function poll() {
  try {
    for (const event of await api('events')) {
      const target = currentTask?.target || 'chat-log';
      const {kind, value} = event;
      const modelTask = currentTask?.kind.startsWith('vps-');
      const storageTask = currentTask?.kind === 'disk-reserve';
      const vaultTask = currentTask?.kind.startsWith('vault-');
      if (kind === 'status') {
        status(value);
        if (modelTask) {
          $('vps-model-status').textContent = value;
          if ($('agent-model-status')) $('agent-model-status').textContent = value;
        }
        if (storageTask) $('storage-status').textContent = value;
        if (vaultTask) $('vault-status').textContent = value;
      }
      if (kind === 'error') {
        if (modelTask) {
          $('vps-model-status').textContent = value;
          if ($('agent-model-status')) $('agent-model-status').textContent = value;
        }
        else if (vaultTask) $('vault-status').textContent = value;
        else if (storageTask) {
          $('storage-status').textContent = value;
          $('reserve-disk').disabled = false;
        }
        else bubble(target, 'PASADHI', value);
        status('งานไม่สำเร็จ');
      }
      if (kind === 'storage') {
        renderStorage(value);
        status('จองพื้นที่ดิสก์แล้ว');
      }
      if (kind === 'vault') {
        $('vault-status').textContent = value;
        status('พร้อมใช้งาน');
      }
      if (kind === 'skills') {
        renderSkills(value?.skills || []);
      }
      if (kind === 'rag') {
        renderRagStatus(value);
      }
      if (kind === 'agent-org') {
        renderAgentOrg(value);
        if ($('mission-status')) $('mission-status').textContent = 'ทีม AI Bot ดำเนินงานเสร็จสิ้นแล้ว · ดูรายละเอียดในบันทึกสนทนาสดด้านล่าง';
        status('ทีม AI Bot ดำเนินงานเสร็จสิ้นแล้ว');
      }
      if (kind === 'vps-models') {
        const activated = currentTask?.kind === 'vps-activate' || currentTask?.kind === 'chat';
        renderCatalog(value, activated);
        if (activated && modelPicker.value) void persistWorkProfile({model: modelPicker.value}, {immediate: true});
        if (currentTask?.kind !== 'chat') {
          $('vps-model-status').textContent = activated
            ? 'เลือกโมเดลสำหรับแชตแล้ว'
            : 'ติดตั้งเสร็จแล้ว เลือกใช้งานได้ทันทีจากช่อง "โหมด" ในหน้าแชต';
          if ($('agent-model-status')) $('agent-model-status').textContent = $('vps-model-status').textContent;
          status('พร้อมใช้งาน');
        }
      }
      if (kind === 'answer') {
        const answerText = value || 'โมเดลไม่ได้ส่งข้อความกลับมา';
        bubble(target, 'PASADHI', answerText);
        if (currentTask?.kind === 'chat' && !currentTask.vision) conversation.push(
          {role: 'user', content: currentTask.prompt}, {role: 'assistant', content: value});
        if (typeof onAiAnswerForA11y === 'function') onAiAnswerForA11y(answerText);
        status('พร้อมใช้งาน');
      }
      if (kind === 'output') { await showOutput(target, value); status('พร้อมใช้งาน'); }
      if (kind === 'attachment') { attach(value, 'ภาพจากกล้อง'); status('แนบภาพจากกล้องแล้ว'); }
      if (kind === 'transcript') insertSpeech(value, currentTask?.voice);
      if (kind === 'review') {
        activeReview = value;
        $('review-path').textContent = value.path;
        $('diff').textContent = value.diff;
        if (!$('review').open) $('review').showModal();
      }
      if (kind === 'agent-permissions' && typeof renderAgentPermissions === 'function') {
        renderAgentPermissions(value);
      }
      if (kind === 'workspace-tree' && typeof renderWorkspaceTree === 'function') {
        renderWorkspaceTree(value);
      }
      if (kind === 'done') finish();
    }
  } catch (error) { finish(); status(error.message); }
  if (!stopped) setTimeout(poll, 650);
}

function drawNeurons() {
  const canvas = $('neural'), ctx = canvas.getContext('2d');
  if (!ctx) return;
  canvas.width = 1180; canvas.height = 620;
  ctx.scale(2, 2);
  const points = [[340,104],[467,55],[515,153],[423,223],[570,254],[279,186],[556,32],[346,16],[587,113]];
  ctx.lineWidth = .75;
  for (const [index, [x, y]] of points.entries()) {
    const glow = ctx.createRadialGradient(x,y,0,x,y,26);
    glow.addColorStop(0,'#a57dc66b'); glow.addColorStop(1,'#bba2dd00');
    ctx.fillStyle = glow; ctx.fillRect(x-26,y-26,52,52);
    for (let angle = 0; angle < 6; angle += 1) {
      const a = angle * 1.05 + index * .7;
      const dx = Math.cos(a), dy = Math.sin(a), distance = 57 + (index * 13 + angle * 19) % 76;
      const ex = x + dx*distance, ey = y + dy*distance;
      ctx.strokeStyle = '#a489c484';
      ctx.beginPath(); ctx.moveTo(x,y);
      ctx.bezierCurveTo(x+dx*17-dy*9,y+dy*17+dx*9,ex-dx*22+dy*13,ey-dy*22-dx*13,ex,ey); ctx.stroke();
      ctx.strokeStyle = '#a489c458';
      ctx.beginPath(); ctx.moveTo(x+dx*distance*.57,y+dy*distance*.57);
      ctx.quadraticCurveTo(ex-dy*17,ey+dx*17,ex-dy*36,ey+dx*36);ctx.stroke();
    }
    ctx.fillStyle='#9778ba';ctx.beginPath();ctx.arc(x,y,2.7,0,Math.PI*2);ctx.fill();
  }
}
drawNeurons();
function applyCreditsState(info) {
  if (!info) return;
  const enabled = info.billing_enabled === true;
  if ($('billing-beta-banner')) $('billing-beta-banner').hidden = enabled;
  if ($('machine-device-id')) $('machine-device-id').textContent = info.device_id || '-';
  if ($('machine-binding-token')) $('machine-binding-token').textContent = info.machine_token || '-';
  if ($('machine-pqc-suite')) $('machine-pqc-suite').textContent = info.pqc_suite || 'ML-KEM-768+AES-256-GCM';
  if ($('machine-pqc-fp')) $('machine-pqc-fp').textContent = info.pqc_pub_fp || 'กำลังเตรียม pasadhi-pqc';
  const labels = {
    starter: 'สมัคร Starter (Stripe) ↗',
    pro: 'สมัคร Pro (Stripe) ↗',
    team: 'สมัคร Team (Stripe) ↗',
    enterprise: 'สมัคร Enterprise (Stripe) ↗',
    '': 'เปิดหน้าเลือกแพ็กเกจเครดิต (Stripe) ↗',
  };
  for (const button of document.querySelectorAll('.buy-credit-btn')) {
    const plan = button.dataset.plan || '';
    button.disabled = !enabled;
    button.textContent = enabled ? (labels[plan] || labels[''])
      : (plan ? 'ปิดชั่วคราว (ช่วงทดสอบฟรี)' : 'เปิดหน้าเลือกแพ็กเกจเครดิต (ปิดชั่วคราว · ช่วงทดสอบฟรี)');
  }
  if ($('pool-token-state')) {
    const pqcTag = info.pool_token_pqc_verified ? ' · ถอดรหัส ML-KEM-768 สำเร็จ' : '';
    $('pool-token-state').textContent = info.pool_token_configured
      ? `ผูก Internet Pool Token แล้ว (${info.pool_token_masked}${pqcTag}) · พร้อมเชื่อมต่อทรัพยากรออนไลน์เข้าสู่ Internet Pool`
      : 'ยังไม่ได้ผูก Internet Pool Token · ช่วงทดสอบสามารถใช้งานบนเครื่องและ LAN ได้ฟรีทั้งหมด';
  }
}
for (const button of document.querySelectorAll('.buy-credit-btn')) {
  button.addEventListener('click', handle(async () => {
    const plan = button.dataset.plan || '';
    const note = $('credits-status');
    note.textContent = 'กำลังเตรียมหน้าเลือกแพ็กเกจพร้อมผูก Machine Token…';
    const result = await api('open-payment', {plan});
    if (result.disabled) {
      note.textContent = result.message || 'ปิดการซื้อเครดิตชั่วคราวในช่วงทดสอบฟรี';
      status('ช่วงทดสอบใช้งานฟรี · ปิดปุ่มซื้อเครดิตชั่วคราว');
      return;
    }
    note.textContent = 'เปิดหน้าเลือกแพ็กเกจพร้อมรหัสประจำเครื่องแล้ว · ' + result.url;
    status('เปิดหน้าซื้อเครดิต Global Center แล้ว');
  }));
}
if ($('pool-token-form')) {
  $('pool-token-form').addEventListener('submit', handle(async event => {
    event.preventDefault();
    const val = $('pool-token-input').value.trim();
    if (!val) throw new Error('กรุณาวาง Internet Pool Token ที่ได้รับหลังชำระเงิน');
    const updated = await api('pool-token', {token: val});
    $('pool-token-input').value = '';
    applyCreditsState(updated);
    status('บันทึก Internet Pool Token เรียบร้อยแล้ว');
  }));
}
if ($('clear-pool-token')) {
  $('clear-pool-token').addEventListener('click', handle(async () => {
    const updated = await api('pool-token', {token: ''});
    $('pool-token-input').value = '';
    applyCreditsState(updated);
    status('ล้าง Internet Pool Token แล้ว');
  }));
}
if (token) {
  void checkUpdates(false, true);
  void discoverGroups({silent: true, autoJoin: true});
  api('settings').then(data => {
    presets = data.presets;
    $('version').textContent = 'v' + data.version;
    setShare(data.share);
    applyCreditsState(data.credits);
    if ($('workspace-granted') && data.workspace_permissions) {
      $('workspace-granted').checked = data.workspace_permissions.granted !== false;
    }
    if (data.browser_permissions) applyBrowserPermissions(data.browser_permissions);
    if (data.terminal_permissions) applyTerminalPermissions(data.terminal_permissions);
    if (data.admin) applyAdminStatus(data.admin);
    if (data.ui_preferences) applyUiPreferences(data.ui_preferences, {announce: false});
    if (data.work_profile) applyWorkProfile(data.work_profile);
    if (Array.isArray(data.skills)) {
      renderSkills(data.skills);
      renderDefaultSkillsAdmin(data.skills);
    }
    for (const preset of Object.keys(presets)) {
      $('media-preset').add(new Option(preset, preset));
    }
    $('media-preset').add(new Option('Workflow ของฉัน', 'custom'));
    syncChatModeOptions();
    void api('vps-models')
      .then(vpsData => renderCatalog(vpsData))
      .catch(error => { if ($('vps-model-status')) $('vps-model-status').textContent = error.message; })
      .finally(() => { void refreshModels(); });
    poll();
  }).catch(error => status(error.message));
} else status('เปิดหน้านี้จากตัวเรียก PASADHI Work เพื่อเริ่ม session');


// === Interactive Resource Dashboard (Gauges + Live Graphs) ===
const GAUGE_CIRC = 2 * Math.PI * 46;
const dashHistory = [];
const DASH_MAX_POINTS = 30;
let dashBusy = false;
let dashLastData = null;
let dashScope = 'both';
let dashTsMode = 'pool';
let dashNodeMetric = 'cpu_cores';
let dashHoverIdx = -1;

function setGaugeArc(id, pct) {
  const el = $(id);
  if (!el) return;
  const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
  const offset = GAUGE_CIRC * (1 - clamped / 100);
  el.setAttribute('stroke-dashoffset', offset.toFixed(2));
}

const PERF_KEYS = ['cpu', 'ram', 'hdd', 'gpu', 'tpu', 'npu', 'qpu'];
let perfBusy = false;

function renderLivePerformance(perf) {
  if (!perf || typeof perf !== 'object') return;
  const byKey = perf.by_key || {};
  const list = Array.isArray(perf.metrics) ? perf.metrics : [];
  for (const key of PERF_KEYS) {
    const m = byKey[key] || list.find(item => item.key === key) || {
      key, label: key.toUpperCase(), pct: 0, available: false, measured: false, detail: 'ไม่มีข้อมูล',
    };
    const pct = Math.max(0, Math.min(100, Number(m.pct) || 0));
    const pctShort = `${Math.round(pct)}%`;
    const pctFull = `${pct.toFixed(1)}%`;
    const available = m.available !== false;
    const measured = Boolean(m.measured);
    const badgeText = measured ? 'วัดสด' : (available ? 'พร้อม' : 'ไม่พบ');
    const tip = `${m.label || key.toUpperCase()}: ${pctFull} (${badgeText}) · ${m.detail || ''} — คลิกเพื่อเปิด Dashboard`;

    const rVal = $(`ribbon-perf-${key}`);
    if (rVal) rVal.textContent = pctShort;
    const rBar = $(`ribbon-bar-${key}`);
    if (rBar) rBar.style.width = `${pct}%`;
    const chip = document.querySelector(`.perf-chip[data-perf-key="${key}"]`);
    if (chip) {
      chip.classList.toggle('unavailable', !available);
      chip.title = tip;
    }

    const pVal = $(`perf-val-${key}`);
    if (pVal) pVal.textContent = pctFull;
    const pBar = $(`perf-bar-${key}`);
    if (pBar) pBar.style.width = `${pct}%`;
    const pSub = $(`perf-sub-${key}`);
    if (pSub) pSub.textContent = m.detail || (available ? 'พร้อมใช้งาน' : 'ไม่พบอุปกรณ์');
    const pBadge = $(`perf-badge-${key}`);
    if (pBadge) {
      pBadge.textContent = badgeText;
      pBadge.className = 'perf-badge ' + (measured ? 'active' : (available ? 'ready' : 'off'));
    }
    const card = document.querySelector(`.perf-card[data-perf-key="${key}"]`);
    if (card) card.classList.toggle('unavailable', !available);
  }
  const stamp = $('dash-perf-updated');
  if (stamp) {
    const dt = perf.timestamp ? new Date(perf.timestamp * 1000) : new Date();
    stamp.textContent = `อัปเดต ${dt.toTimeString().slice(0, 8)}`;
  }
}

async function refreshPerformance() {
  if (perfBusy || !token || stopped) return;
  perfBusy = true;
  try {
    renderLivePerformance(await api('performance'));
  } catch {
    // Keep last displayed reading without interrupting active tasks
  } finally {
    perfBusy = false;
  }
}

for (const chip of document.querySelectorAll('.perf-chip')) {
  chip.addEventListener('click', () => view('dashboard'));
}
if (token) void refreshPerformance();

function applyDashScope() {
  const kpis = $('dash-pool-kpis');
  const perfPanel = $('dash-perf-panel');
  const gauges = $('dash-gauges-panel');
  const nodesPanel = $('dash-nodes-panel');
  if (kpis) kpis.hidden = dashScope === 'local';
  if (perfPanel) perfPanel.hidden = dashScope === 'pool';
  if (gauges) gauges.hidden = dashScope === 'pool';
  if (nodesPanel) nodesPanel.hidden = dashScope === 'local';
}

function sizeCanvas(canvas, explicitHeight = 0) {
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(240, Math.round(rect.width || 420));
  const h = explicitHeight > 0 ? Math.max(160, Math.round(explicitHeight)) : Math.max(160, Math.round(rect.height || 220));
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
  }
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return {ctx, w, h};
}

function renderDashLegend() {
  const box = $('dash-ts-legend');
  if (!box) return;
  const items = dashTsMode === 'pool'
    ? [['lg-cpu', 'Pool CPU (คอร์)'], ['lg-ram', 'Pool RAM (GiB)'], ['lg-gpu', 'Pool VRAM (GiB)']]
    : [
        ['lg-cpu', 'CPU (%)'], ['lg-ram', 'RAM (%)'], ['lg-hdd', 'HDD (%)'],
        ['lg-gpu', 'GPU (%)'], ['lg-tpu', 'TPU (%)'], ['lg-npu', 'NPU (%)'], ['lg-qpu', 'QPU (%)'],
      ];
  box.replaceChildren(...items.map(([cls, text]) => {
    const span = document.createElement('span');
    const dot = document.createElement('i');
    dot.className = cls;
    span.append(dot, document.createTextNode(text));
    return span;
  }));
}

function drawTimeSeriesGraph() {
  const canvas = $('dash-ts-canvas');
  if (!canvas || $('dashboard').hidden) return;
  const {ctx, w, h} = sizeCanvas(canvas);
  ctx.clearRect(0, 0, w, h);
  const pad = {l: 42, r: 16, t: 16, b: 24};
  const pw = w - pad.l - pad.r;
  const ph = h - pad.t - pad.b;

  const series = dashTsMode === 'pool'
    ? [
        {key: 'pool_cpu', color: '#5a389e', fill: 'rgba(90,56,158,0.14)', label: 'CPU'},
        {key: 'pool_ram', color: '#1e8a7a', fill: 'rgba(30,138,122,0.12)', label: 'RAM'},
        {key: 'pool_vram', color: '#d47b1c', fill: 'rgba(212,123,28,0.10)', label: 'VRAM'},
      ]
    : [
        {key: 'cpu_used', color: '#5a389e', fill: 'rgba(90,56,158,0.10)', label: 'CPU%'},
        {key: 'ram_used', color: '#1e8a7a', fill: 'rgba(30,138,122,0.08)', label: 'RAM%'},
        {key: 'hdd_used', color: '#3a6bc7', fill: 'rgba(58,107,199,0.06)', label: 'HDD%'},
        {key: 'gpu_used', color: '#d47b1c', fill: 'rgba(212,123,28,0.06)', label: 'GPU%'},
        {key: 'tpu_used', color: '#0891b2', fill: 'rgba(8,145,178,0.05)', label: 'TPU%'},
        {key: 'npu_used', color: '#db2777', fill: 'rgba(219,39,119,0.05)', label: 'NPU%'},
        {key: 'qpu_used', color: '#7c3aed', fill: 'rgba(124,58,237,0.05)', label: 'QPU%'},
      ];

  let maxVal = dashTsMode === 'usage' ? 100 : 4;
  if (dashTsMode === 'pool') {
    for (const pt of dashHistory) {
      for (const s of series) maxVal = Math.max(maxVal, Number(pt[s.key]) || 0);
    }
    maxVal = Math.ceil(maxVal * 1.2);
  }

  // Grid & Y labels
  ctx.strokeStyle = '#e7dff5';
  ctx.fillStyle = '#6f6587';
  ctx.font = '11px system-ui, sans-serif';
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i += 1) {
    const y = pad.t + (ph * i) / 4;
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(w - pad.r, y);
    ctx.stroke();
    const val = (maxVal * (4 - i)) / 4;
    ctx.fillText(dashTsMode === 'usage' ? `${Math.round(val)}%` : val.toFixed(1), 6, y + 4);
  }

  if (dashHistory.length < 1) {
    ctx.fillStyle = '#7c7194';
    ctx.fillText('กำลังเก็บข้อมูลเรียลไทม์…', pad.l + 12, pad.t + ph / 2);
    return;
  }

  const count = Math.max(2, dashHistory.length);
  const xFor = i => pad.l + (pw * i) / (count - 1);
  const yFor = v => pad.t + ph - (Math.min(maxVal, Math.max(0, v)) / maxVal) * ph;

  for (const s of series) {
    ctx.beginPath();
    dashHistory.forEach((pt, idx) => {
      const x = dashHistory.length === 1 ? pad.l + pw : xFor(idx);
      const y = yFor(Number(pt[s.key]) || 0);
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.strokeStyle = s.color;
    ctx.lineWidth = 2.2;
    ctx.stroke();

    if (dashHistory.length >= 2) {
      ctx.lineTo(xFor(dashHistory.length - 1), pad.t + ph);
      ctx.lineTo(xFor(0), pad.t + ph);
      ctx.closePath();
      ctx.fillStyle = s.fill;
      ctx.fill();
    }
  }

  // Hover crosshair & point markers
  if (dashHoverIdx >= 0 && dashHoverIdx < dashHistory.length) {
    const pt = dashHistory[dashHoverIdx];
    const hx = dashHistory.length === 1 ? pad.l + pw : xFor(dashHoverIdx);
    ctx.strokeStyle = '#9c84cc';
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(hx, pad.t);
    ctx.lineTo(hx, pad.t + ph);
    ctx.stroke();
    ctx.setLineDash([]);
    for (const s of series) {
      const hy = yFor(Number(pt[s.key]) || 0);
      ctx.fillStyle = s.color;
      ctx.beginPath();
      ctx.arc(hx, hy, 4, 0, Math.PI * 2);
      ctx.fill();
    }
    if ($('dash-ts-hover')) {
      $('dash-ts-hover').textContent = dashTsMode === 'pool'
        ? `[${pt.time}] Pool CPU ${pt.pool_cpu.toFixed(1)} คอร์ · RAM ${pt.pool_ram.toFixed(2)} GiB · VRAM ${pt.pool_vram.toFixed(2)} GiB`
        : `[${pt.time}] CPU ${pt.cpu_used.toFixed(1)}% · RAM ${pt.ram_used.toFixed(1)}% · HDD ${pt.hdd_used.toFixed(1)}% · GPU ${pt.gpu_used.toFixed(1)}% · TPU ${pt.tpu_used.toFixed(1)}% · NPU ${pt.npu_used.toFixed(1)}% · QPU ${pt.qpu_used.toFixed(1)}%`;
    }
  }
}

function drawNodesGraph() {
  const canvas = $('dash-nodes-canvas');
  if (!canvas || $('dashboard').hidden || !dashLastData) return;
  const allNodes = [...(dashLastData.pool?.nodes || [])];
  allNodes.sort((a, b) => {
    if (a.is_self !== b.is_self) return a.is_self ? -1 : 1;
    if (a.online !== b.online) return a.online ? -1 : 1;
    return (Number(b[dashNodeMetric]) || 0) - (Number(a[dashNodeMetric]) || 0);
  });
  const padL = 132, padR = 88, padT = 14, padB = 14;
  const rowH = 30;
  const dynamicHeight = Math.max(196, padT + padB + Math.max(1, allNodes.length) * rowH);
  const {ctx, w, h} = sizeCanvas(canvas, dynamicHeight);
  ctx.clearRect(0, 0, w, h);
  const units = {cpu_cores: 'คอร์', ram_gib: 'GiB', gpu_vram_gib: 'GiB', disk_gib: 'GiB'};
  const unit = units[dashNodeMetric] || '';
  if (!allNodes.length) {
    ctx.fillStyle = '#7c7194';
    ctx.font = '12px system-ui, sans-serif';
    ctx.fillText('ยังไม่มีข้อมูลเครื่องในเครือข่าย', 18, h / 2);
    return;
  }
  const vals = allNodes.map(n => (n.online ? Number(n[dashNodeMetric]) || 0 : 0));
  const total = vals.reduce((a, b) => a + b, 0);
  const maxV = Math.max(1, ...vals);
  ctx.font = '11.5px system-ui, sans-serif';

  allNodes.forEach((node, idx) => {
    const y = padT + idx * rowH;
    const barH = Math.max(14, rowH - 10);
    const val = vals[idx];
    const barW = Math.max(val > 0 ? 6 : 0, ((w - padL - padR) * val) / maxV);
    const shortName = node.id.length > 20 ? node.id.slice(0, 19) + '…' : node.id;

    ctx.fillStyle = node.online ? '#1b182e' : '#9c93ad';
    ctx.fillText(shortName, 10, y + barH - 3);

    ctx.fillStyle = '#ece6f8';
    ctx.fillRect(padL, y, w - padL - padR, barH);

    ctx.fillStyle = !node.online ? '#c9c2d6' : (node.is_self ? '#5a389e' : '#1e8a7a');
    ctx.fillRect(padL, y, barW, barH);

    const pct = total > 0 ? Math.round((val / total) * 100) : 0;
    ctx.fillStyle = '#4a3d66';
    ctx.fillText(`${val.toFixed(1)} ${unit} (${pct}%)`, w - padR + 6, y + barH - 3);
  });

  if ($('dash-nodes-summary')) {
    const onlineCount = allNodes.filter(n => n.online).length;
    const selfTotal = allNodes.filter(n => n.is_self && n.online).reduce((s, n) => s + (Number(n[dashNodeMetric]) || 0), 0);
    const selfPct = total > 0 ? Math.round((selfTotal / total) * 100) : 0;
    $('dash-nodes-summary').textContent =
      `ทั้งหมด ${allNodes.length} เครื่อง (ออนไลน์ ${onlineCount} เครื่อง · ไม่จำกัดจำนวน) · รวม ${total.toFixed(2)} ${unit} · เครื่องนี้ ${selfTotal.toFixed(2)} ${unit} (${selfPct}%) · สีม่วง = เครื่องนี้ · สีเขียว = เครื่องอื่นในเครือข่าย`;
  }
}

function renderDashboard(data) {
  dashLastData = data;
  const loc = data.local || {};
  const pool = data.pool || {};
  const sh = loc.share || {};
  const cap = loc.capacity || {};
  const off = loc.offered || {};
  const live = loc.live_usage || {};
  const pOff = pool.offered || {};

  if ($('dash-subtitle')) {
    $('dash-subtitle').textContent =
      `เครื่องนี้: ${loc.host || '-'} · กลุ่ม: ${pool.group || 'local-only'} · ออนไลน์ ${pool.nodes_online ?? 1}/${pool.nodes_total ?? 1} เครื่อง` +
      (pool.error ? ` · (${pool.error})` : '');
  }
  if ($('kpi-pool-cpu')) $('kpi-pool-cpu').textContent = `${Number(pOff.cpu_cores || 0).toFixed(1)} คอร์`;
  if ($('kpi-pool-nodes')) $('kpi-pool-nodes').textContent = `${pool.nodes_online ?? 1}/${pool.nodes_total ?? 1} เครื่องออนไลน์`;
  if ($('kpi-pool-ram')) $('kpi-pool-ram').textContent = `${Number(pOff.ram_gib || 0).toFixed(2)} GiB`;
  if ($('kpi-pool-group')) $('kpi-pool-group').textContent = `กลุ่ม: ${pool.group || 'local-only'}`;
  if ($('kpi-pool-vram')) $('kpi-pool-vram').textContent = `${Number(pOff.gpu_vram_gib || 0).toFixed(2)} GiB`;
  if ($('kpi-local-impact')) $('kpi-local-impact').textContent = `Impact (60^4): ${off.impact_sexa || '0;00,00'}`;
  if ($('kpi-pool-disk')) $('kpi-pool-disk').textContent = `${Number(pOff.disk_gib || 0).toFixed(2)} GiB`;
  if ($('kpi-host-live')) {
    $('kpi-host-live').textContent =
      `CPU ${live.cpu_used_pct ?? 0}% · RAM ${live.ram_used_pct ?? 0}% · HDD ${live.hdd_used_pct ?? 0}% · GPU ${live.gpu_used_pct ?? 0}%`;
  }
  if (loc.performance) renderLivePerformance(loc.performance);

  const pill = $('dash-share-pill');
  if (pill) {
    pill.textContent = sh.paused ? 'พักการแชร์อยู่' : 'กำลังแชร์ทรัพยากร';
    pill.classList.toggle('paused', Boolean(sh.paused));
  }

  const paused = Boolean(sh.paused);
  const cpuPct = paused ? 0 : (Number(sh.cpu_pct) || 0);
  const ramPct = paused ? 0 : (Number(sh.ram_pct) || 0);
  const gpuPct = paused ? 0 : (Number(sh.gpu_pct) || 0);
  const diskPct = paused ? 0 : (Number(sh.disk_pct) || 0);

  setGaugeArc('gauge-arc-cpu', cpuPct);
  setGaugeArc('gauge-arc-ram', ramPct);
  setGaugeArc('gauge-arc-gpu', gpuPct);
  setGaugeArc('gauge-arc-disk', diskPct);

  if ($('gauge-val-cpu')) $('gauge-val-cpu').textContent = `${cpuPct}%`;
  if ($('gauge-val-ram')) $('gauge-val-ram').textContent = `${ramPct}%`;
  if ($('gauge-val-gpu')) $('gauge-val-gpu').textContent = `${gpuPct}%`;
  if ($('gauge-val-disk')) $('gauge-val-disk').textContent = `${diskPct}%`;

  if ($('gauge-sub-cpu')) $('gauge-sub-cpu').textContent = `${Number(off.cpu_cores || 0).toFixed(1)} / ${cap.cpu_cores || 1} คอร์ (ใช้จริง ${live.cpu_used_pct ?? 0}%)`;
  if ($('gauge-sub-ram')) $('gauge-sub-ram').textContent = `${Number(off.ram_gib || 0).toFixed(2)} / ${Number(cap.ram_gib || 0).toFixed(1)} GiB (ใช้จริง ${live.ram_used_pct ?? 0}%)`;
  if ($('gauge-sub-gpu')) $('gauge-sub-gpu').textContent = `${Number(off.gpu_vram_gib || 0).toFixed(2)} / ${Number(cap.gpu_vram_gib || 0).toFixed(1)} GiB`;
  if ($('gauge-sub-disk')) $('gauge-sub-disk').textContent = `${Number(off.disk_gib || 0).toFixed(2)} GiB ที่จองแชร์`;

  if ($('dash-slider-cpu')) $('dash-slider-cpu').value = String(sh.cpu_pct ?? 20);
  if ($('dash-slider-ram')) $('dash-slider-ram').value = String(sh.ram_pct ?? 10);
  if ($('dash-slider-gpu')) $('dash-slider-gpu').value = String(sh.gpu_pct ?? 0);
  if ($('dash-slider-disk')) $('dash-slider-disk').value = String(sh.disk_pct ?? 5);

  const now = new Date();
  const hhmmss = now.toTimeString().slice(0, 8);
  dashHistory.push({
    time: hhmmss,
    pool_cpu: Number(pOff.cpu_cores || 0),
    pool_ram: Number(pOff.ram_gib || 0),
    pool_vram: Number(pOff.gpu_vram_gib || 0),
    cpu_used: Number(live.cpu_used_pct || 0),
    ram_used: Number(live.ram_used_pct || 0),
    hdd_used: Number(live.hdd_used_pct || 0),
    gpu_used: Number(live.gpu_used_pct || 0),
    tpu_used: Number(live.tpu_used_pct || 0),
    npu_used: Number(live.npu_used_pct || 0),
    qpu_used: Number(live.qpu_used_pct || 0),
    cpu_share: cpuPct,
  });
  if (dashHistory.length > DASH_MAX_POINTS) dashHistory.shift();

  applyDashScope();
  renderDashLegend();
  drawTimeSeriesGraph();
  drawNodesGraph();
}

async function refreshDashboard() {
  if (dashBusy || !token || stopped) return;
  dashBusy = true;
  try {
    const data = await api('dashboard');
    renderDashboard(data);
  } catch (error) {
    if ($('dash-subtitle')) $('dash-subtitle').textContent = error.message;
  } finally {
    dashBusy = false;
  }
}

for (const btn of document.querySelectorAll('[data-dash-scope]')) {
  btn.addEventListener('click', () => {
    dashScope = btn.dataset.dashScope || 'both';
    for (const b of document.querySelectorAll('[data-dash-scope]')) {
      b.classList.toggle('active', b === btn);
    }
    applyDashScope();
    drawTimeSeriesGraph();
    drawNodesGraph();
  });
}
for (const btn of document.querySelectorAll('[data-ts-mode]')) {
  btn.addEventListener('click', () => {
    dashTsMode = btn.dataset.tsMode || 'pool';
    for (const b of document.querySelectorAll('[data-ts-mode]')) {
      b.classList.toggle('active', b === btn);
    }
    renderDashLegend();
    drawTimeSeriesGraph();
  });
}
for (const btn of document.querySelectorAll('[data-node-metric]')) {
  btn.addEventListener('click', () => {
    dashNodeMetric = btn.dataset.nodeMetric || 'cpu_cores';
    for (const b of document.querySelectorAll('[data-node-metric]')) {
      b.classList.toggle('active', b === btn);
    }
    drawNodesGraph();
  });
}
if ($('dash-refresh')) $('dash-refresh').onclick = () => void refreshDashboard();
if ($('dash-toggle-share')) {
  $('dash-toggle-share').onclick = handle(async () => {
    if (!share) return;
    const saved = await api('settings', {...share, paused: !share.paused});
    setShare(saved);
    await refreshDashboard();
  });
}
for (const slider of document.querySelectorAll('.dash-slider')) {
  const key = slider.dataset.shareKey;
  const mapArc = {cpu_pct: 'cpu', ram_pct: 'ram', gpu_pct: 'gpu', disk_pct: 'disk'}[key];
  slider.addEventListener('input', () => {
    const val = Number(slider.value) || 0;
    if (mapArc) {
      setGaugeArc('gauge-arc-' + mapArc, val);
      if ($('gauge-val-' + mapArc)) $('gauge-val-' + mapArc).textContent = `${val}%`;
    }
  });
  slider.addEventListener('change', handle(async () => {
    if (!share) return;
    const next = {...share, [key]: Number(slider.value) || 0, paused: false};
    const saved = await api('settings', next);
    setShare(saved);
    await refreshDashboard();
    status('อัปเดตโควตาแชร์ทรัพยากรเรียบร้อยแล้ว');
  }));
}
if ($('dash-ts-canvas')) {
  $('dash-ts-canvas').addEventListener('mousemove', event => {
    if (!dashHistory.length) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const relX = Math.max(0, Math.min(1, (event.clientX - rect.left - 42) / Math.max(1, rect.width - 58)));
    dashHoverIdx = Math.round(relX * (dashHistory.length - 1));
    drawTimeSeriesGraph();
  });
  $('dash-ts-canvas').addEventListener('mouseleave', () => {
    dashHoverIdx = -1;
    if ($('dash-ts-hover')) $('dash-ts-hover').textContent = 'เลื่อนเมาส์บนกราฟเพื่อดูค่าแต่ละวินาที';
    drawTimeSeriesGraph();
  });
}
window.addEventListener('resize', () => {
  if (!$('dashboard')?.hidden) {
    drawTimeSeriesGraph();
    drawNodesGraph();
  }
});
setInterval(() => {
  if (!stopped && token && !$('dashboard')?.hidden) void refreshDashboard();
}, 2000);
setInterval(() => {
  if (!stopped && token && $('dashboard')?.hidden) void refreshPerformance();
}, 2500);


// === Internal Browser (Permission-Gated) + Local PASADHI Domains ===
const browserHistory = [];
let browserLastPage = null;

function applyBrowserPermissions(perms) {
  if (!perms) return;
  if ($('browser-internet')) $('browser-internet').checked = perms.internet_enabled === true;
  if ($('chat-allow-internet')) $('chat-allow-internet').checked = perms.internet_enabled === true;
  if ($('browser-allow-domains') && Array.isArray(perms.allowed_domains)) {
    $('browser-allow-domains').value = perms.allowed_domains.join(', ');
  }
}

async function loadBrowserPermissions() {
  try { applyBrowserPermissions(await api('browser-permissions')); }
  catch (error) { if ($('browser-meta')) $('browser-meta').textContent = error.message; }
}

async function saveBrowserPermissions() {
  const internet_enabled = Boolean($('browser-internet')?.checked);
  const allowed_domains = ($('browser-allow-domains')?.value || '').trim();
  const saved = await api('browser-permissions', {internet_enabled, allowed_domains});
  applyBrowserPermissions(saved);
  if ($('browser-meta')) {
    $('browser-meta').textContent = saved.internet_enabled
      ? 'อนุญาตออกอินเทอร์เน็ตแล้ว' + (saved.allowed_domains.length ? ' (เฉพาะโดเมน: ' + saved.allowed_domains.join(', ') + ')' : ' (ทุกเว็บ HTTPS)')
      : 'โหมดออฟไลน์ · เปิดได้เฉพาะ *.pasadhi.local และ LAN IP';
  }
  status(saved.internet_enabled ? 'เปิดสิทธิ์ Internal Browser ออกอินเทอร์เน็ตแล้ว' : 'ปิดสิทธิ์ออกอินเทอร์เน็ตแล้ว');
}

if ($('browser-internet')) $('browser-internet').onchange = handle(saveBrowserPermissions);
if ($('browser-allow-domains')) $('browser-allow-domains').onchange = handle(saveBrowserPermissions);

function renderBrowserPage(page) {
  browserLastPage = page;
  if ($('browser-url')) $('browser-url').value = page.url || '';
  if ($('browser-meta')) {
    $('browser-meta').textContent =
      `${page.is_local ? 'Local / LAN' : 'Internet'} · HTTP ${page.status ?? 200} · ${page.url || ''}`;
  }
  if ($('browser-viewer')) $('browser-viewer').hidden = false;
  if ($('browser-title')) $('browser-title').textContent = page.title || page.url || 'Untitled';
  if ($('browser-content')) $('browser-content').textContent = page.content || '(ไม่มีเนื้อหาข้อความ)';
  if ($('browser-save-rag')) $('browser-save-rag').disabled = !(page.content && page.url);

  const linksBox = $('browser-links');
  if (linksBox) {
    linksBox.replaceChildren();
    for (const item of (page.links || []).slice(0, 24)) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'subtle storage-mini-btn';
      btn.textContent = item.text || item.url;
      btn.title = item.url;
      btn.onclick = handle(() => openBrowserUrl(item.url));
      linksBox.appendChild(btn);
    }
  }
}

async function openBrowserUrl(url, pushHistory = true) {
  const target = (url || '').trim();
  if (!target) throw new Error('ระบุ URL ที่ต้องการเปิด');
  if ($('browser-go')) $('browser-go').disabled = true;
  if ($('browser-meta')) $('browser-meta').textContent = 'กำลังโหลด ' + target + ' …';
  try {
    if (pushHistory && browserLastPage?.url && browserLastPage.url !== target) {
      browserHistory.push(browserLastPage.url);
      if (browserHistory.length > 30) browserHistory.shift();
    }
    if ($('browser-back')) $('browser-back').disabled = browserHistory.length === 0;
    const page = await api('browser-fetch', {url: target});
    renderBrowserPage(page);
    status('เปิดหน้าเว็บใน Internal Browser แล้ว');
  } catch (error) {
    if ($('browser-meta')) $('browser-meta').textContent = error.message;
    throw error;
  } finally {
    if ($('browser-go')) $('browser-go').disabled = false;
  }
}

if ($('browser-form')) {
  $('browser-form').onsubmit = handle(async event => {
    event.preventDefault();
    await openBrowserUrl($('browser-url').value);
  });
}
if ($('main-browser-open-os')) {
  $('main-browser-open-os').onclick = handle(async () => {
    const raw = ($('browser-url')?.value || browserLastPage?.url || '').trim();
    if (!raw) throw new Error('ระบุ URL ที่ต้องการเปิดใน Browser ของระบบ');
    const res = await api('open-os-browser', {
      url: raw,
      browser: $('main-os-browser-select')?.value || 'default',
    });
    status(`เปิด ${res.url} ใน ${res.label || 'OS Browser'} แล้ว`);
  });
}
if ($('browser-back')) {
  $('browser-back').onclick = handle(async () => {
    const prev = browserHistory.pop();
    $('browser-back').disabled = browserHistory.length === 0;
    if (prev) await openBrowserUrl(prev, false);
  });
}
if ($('browser-save-rag')) {
  $('browser-save-rag').onclick = handle(async () => {
    if (!browserLastPage) return;
    const res = await api('rag-ingest', {
      title: browserLastPage.title || browserLastPage.url,
      content: browserLastPage.content || '',
      source: 'web:' + (browserLastPage.url || ''),
      tags: browserLastPage.is_local ? 'local-domain, vps' : 'web, browser',
    });
    renderRagStatus(res.rag);
    status(`บันทึก "${res.saved.title}" เข้า RAG VectorDB แล้ว (${res.saved.chunk_count} chunks)`);
  });
}

function renderLocalDomains(info) {
  const statusEl = $('domain-portal-status');
  if (statusEl) {
    statusEl.textContent = info.listening
      ? `Gateway ออนไลน์ที่ ${info.portal_url} · ทุกเครื่อง Worker ใน LAN เปิดดูรายการแอปและ Local Domain ได้ทันที`
      : `Gateway ยังไม่เริ่มทำงาน · ลงทะเบียนแอปด้านล่างหรือกด "เปิด / รีเฟรช Gateway" (พอร์ต ${info.gateway_port})` +
        (info.error ? ` · (${info.error})` : '');
  }
  const box = $('local-domains-list');
  if (!box) return;
  box.replaceChildren();
  const apps = Array.isArray(info.apps) ? info.apps : [];
  if (!apps.length) {
    const empty = document.createElement('p');
    empty.className = 'device-note';
    empty.textContent = 'ยังไม่มี Local Domain ที่ลงทะเบียน — กรอกชื่อโดเมนและพอร์ตของแอปที่รันใน PASADHI VPS ด้านบนได้เลย';
    box.appendChild(empty);
    return;
  }
  for (const app of apps) {
    const card = document.createElement('div');
    card.className = 'domain-card';

    const head = document.createElement('div');
    head.className = 'domain-card-head';
    const title = document.createElement('strong');
    title.textContent = `${app.name} (${app.domain}) → ${app.target_host}:${app.target_port} [${app.protocol.toUpperCase()}]`;

    const actions = document.createElement('div');
    actions.className = 'storage-drive-actions';
    const openBtn = document.createElement('button');
    openBtn.type = 'button';
    openBtn.className = 'subtle storage-mini-btn';
    openBtn.textContent = 'เปิดใน Browser';
    openBtn.onclick = handle(() => openBrowserUrl(app.domain_url));

    const delBtn = document.createElement('button');
    delBtn.type = 'button';
    delBtn.className = 'quiet storage-mini-btn';
    delBtn.textContent = 'ลบ';
    delBtn.onclick = handle(async () => {
      renderLocalDomains(await api('local-domains', {remove: app.slug}));
      status(`ลบ Local Domain ${app.domain} แล้ว`);
    });
    actions.append(openBtn, delBtn);
    head.append(title, actions);

    const urls = document.createElement('div');
    urls.className = 'domain-urls';
    for (const [lbl, val] of [
      ['Local Domain:', app.domain_url],
      ['LAN Worker URL:', app.lan_url],
      ['TCP IP:Port:', app.tcp_endpoint],
    ]) {
      const span = document.createElement('span');
      span.append(document.createTextNode(lbl + ' '));
      const code = document.createElement('code');
      code.textContent = val;
      span.appendChild(code);
      urls.appendChild(span);
    }

    card.append(head, urls);
    box.appendChild(card);
  }
}

async function loadLocalDomains() {
  try { renderLocalDomains(await api('local-domains')); }
  catch (error) { if ($('domain-portal-status')) $('domain-portal-status').textContent = error.message; }
}

if ($('start-domain-gw')) {
  $('start-domain-gw').onclick = handle(async () => {
    renderLocalDomains(await api('local-domains', {start_gateway: true}));
    status('เปิด PASADHI Local Domain Gateway แล้ว');
  });
}
if ($('local-domain-form')) {
  $('local-domain-form').onsubmit = handle(async event => {
    event.preventDefault();
    const updated = await api('local-domains', {
      slug: $('domain-slug').value.trim(),
      name: $('domain-name').value.trim(),
      target_host: $('domain-host').value.trim() || '127.0.0.1',
      target_port: Number($('domain-port').value),
      protocol: $('domain-proto').value,
    });
    $('domain-slug').value = '';
    $('domain-name').value = '';
    renderLocalDomains(updated);
    status('ลงทะเบียน Local Domain เรียบร้อยแล้ว');
  });
}


// === Local PASADHI VPS RAG VectorDB ===
function renderRagStatus(data) {
  if (!data) return;
  if ($('rag-docs-count')) $('rag-docs-count').textContent = String(data.documents_count ?? 0);
  if ($('rag-chunks-count')) $('rag-chunks-count').textContent = String(data.chunks_count ?? 0);
  if ($('rag-chars-count')) $('rag-chars-count').textContent = Number(data.total_chars || 0).toLocaleString();
  if ($('rag-db-size')) $('rag-db-size').textContent = ((Number(data.db_bytes || 0)) / 1024).toFixed(1) + ' KB';

  const kwBox = $('rag-keywords');
  if (kwBox) {
    kwBox.replaceChildren();
    for (const kw of (data.top_keywords || [])) {
      const chip = document.createElement('button');
      chip.type = 'button';
      chip.className = 'subtle storage-mini-btn';
      chip.textContent = `${kw.term} (${kw.count})`;
      chip.onclick = handle(async () => {
        if ($('rag-query')) $('rag-query').value = kw.term;
        await runRagSearch(kw.term);
      });
      kwBox.appendChild(chip);
    }
  }

  const docsBox = $('rag-docs-list');
  if (docsBox) {
    docsBox.replaceChildren();
    const docs = Array.isArray(data.documents) ? data.documents : [];
    if (!docs.length) {
      const note = document.createElement('p');
      note.className = 'device-note';
      note.textContent = 'ยังไม่มีเอกสารใน RAG VectorDB — สอนข้อความ นำเข้า PDF/โค้ด หรือบันทึกจาก Internal Browser ได้เลย';
      docsBox.appendChild(note);
    } else {
      for (const doc of docs) {
        const card = document.createElement('div');
        card.className = 'rag-card';
        const head = document.createElement('div');
        head.className = 'rag-card-head';

        const title = document.createElement('strong');
        title.textContent = doc.title;

        const delBtn = document.createElement('button');
        delBtn.type = 'button';
        delBtn.className = 'quiet storage-mini-btn';
        delBtn.textContent = 'ลบ';
        delBtn.onclick = handle(async () => {
          renderRagStatus(await api('rag-delete', {id: doc.id}));
          status(`ลบ "${doc.title}" ออกจาก RAG VectorDB แล้ว`);
        });
        head.append(title, delBtn);

        const meta = document.createElement('small');
        meta.className = 'hardware-detail';
        meta.textContent = `${doc.source} · ${doc.chunk_count} chunks · ${Number(doc.char_count || 0).toLocaleString()} ตัวอักษร` +
          (doc.tags ? ' · tags: ' + doc.tags : '');

        card.append(head, meta);
        docsBox.appendChild(card);
      }
    }
  }
}

async function loadRagStatus() {
  try { renderRagStatus(await api('rag')); }
  catch (error) { if ($('rag-status')) $('rag-status').textContent = error.message; }
}

async function runRagSearch(queryText) {
  const q = (queryText || '').trim();
  if (!q) return;
  const {hits} = await api('rag-query', {query: q, top_k: 6});
  const box = $('rag-results');
  if (!box) return;
  box.replaceChildren();
  if (!hits.length) {
    const empty = document.createElement('p');
    empty.className = 'device-note';
    empty.textContent = `ไม่พบเนื้อหาที่ตรงกับ "${q}" ใน RAG VectorDB`;
    box.appendChild(empty);
    return;
  }
  for (const hit of hits) {
    const card = document.createElement('div');
    card.className = 'rag-card';
    const head = document.createElement('div');
    head.className = 'rag-card-head';
    const title = document.createElement('strong');
    title.textContent = hit.title;
    const score = document.createElement('span');
    score.className = 'skill-badge ai';
    score.textContent = `ความคล้าย ${(Number(hit.score || 0) * 100).toFixed(1)}%`;
    head.append(title, score);

    const meta = document.createElement('small');
    meta.className = 'hardware-detail';
    meta.textContent = `${hit.source} · chunk #${hit.chunk_index + 1}` + (hit.tags ? ' · ' + hit.tags : '');

    const body = document.createElement('p');
    body.className = 'rag-snippet';
    body.textContent = hit.text;

    card.append(head, meta, body);
    box.appendChild(card);
  }
}

if ($('rag-refresh')) $('rag-refresh').onclick = handle(loadRagStatus);
if ($('rag-learn-form')) {
  $('rag-learn-form').onsubmit = handle(async event => {
    event.preventDefault();
    const res = await api('rag-ingest', {
      title: $('rag-title').value.trim(),
      tags: $('rag-tags').value.trim(),
      content: $('rag-content').value.trim(),
      source: 'manual',
    });
    $('rag-title').value = '';
    $('rag-tags').value = '';
    $('rag-content').value = '';
    renderRagStatus(res.rag);
    $('rag-status').textContent = res.saved.duplicate
      ? `เนื้อหานี้มีอยู่ใน RAG VectorDB แล้ว (${res.saved.title})`
      : `เรียนรู้และสร้าง Vector "${res.saved.title}" สำเร็จ (${res.saved.chunk_count} chunks)`;
    status('บันทึกเข้า RAG VectorDB แล้ว');
  });
}
if ($('rag-file-input')) {
  $('rag-file-input').onchange = handle(async event => {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    $('rag-status').textContent = `กำลังอ่านและสร้าง Vector จาก ${file.name}…`;
    const uploaded = await upload(file);
    const res = await api('rag-ingest', {attachment: uploaded, title: file.name, tags: 'file'});
    renderRagStatus(res.rag);
    $('rag-status').textContent = `นำเข้า "${res.saved.title}" สำเร็จ (${res.saved.chunk_count} chunks · ${res.saved.source})`;
    status('นำเข้าไฟล์เข้า RAG VectorDB แล้ว');
  });
}
if ($('rag-search-form')) {
  $('rag-search-form').onsubmit = handle(async event => {
    event.preventDefault();
    await runRagSearch($('rag-query').value);
  });
}


// === Multi-AI Agent Bots, Teams, Bot-to-Bot Monitor & AI Constitution ===
let agentOrgData = null;
let agentFeedFilter = 'all';

for (const btn of document.querySelectorAll('[data-agent-tab]')) {
  btn.onclick = () => {
    const tab = btn.dataset.agentTab;
    for (const b of document.querySelectorAll('[data-agent-tab]')) {
      b.classList.toggle('active', b === btn);
    }
    for (const pane of document.querySelectorAll('.agent-tab-pane')) {
      pane.hidden = pane.id !== 'agent-tab-' + tab;
    }
  };
}
for (const btn of document.querySelectorAll('[data-feed-filter]')) {
  btn.onclick = () => {
    agentFeedFilter = btn.dataset.feedFilter || 'all';
    for (const b of document.querySelectorAll('[data-feed-filter]')) {
      b.classList.toggle('active', b === btn);
    }
    renderAgentFeed();
  };
}

function renderAgentFeed() {
  const box = $('agent-feed');
  if (!box || !agentOrgData) return;
  box.replaceChildren();
  const raw = Array.isArray(agentOrgData.conversations) ? agentOrgData.conversations : [];
  const filtered = raw.filter(item => {
    if (agentFeedFilter === 'all') return true;
    if (agentFeedFilter === 'user') return item.channel === 'user-to-bot' || item.channel === 'bot-to-user';
    if (agentFeedFilter === 'bot') return item.channel === 'bot-to-bot';
    if (agentFeedFilter === 'governance') return item.channel === 'governance';
    return true;
  });
  if (!filtered.length) {
    const note = document.createElement('p');
    note.className = 'device-note';
    note.textContent = 'ยังไม่มีประวัติการสนทนา — พิมพ์เป้าหมายด้านบนแล้วกด "สั่งเดินงานทีม" เพื่อดูการทำงานร่วมกันแบบเรียลไทม์';
    box.appendChild(note);
    return;
  }
  const labels = {
    'user-to-bot': 'User → Bot',
    'bot-to-user': 'Bot → User',
    'bot-to-bot': 'Bot ↔ Bot',
    'governance': 'ธรรมนูญ AI',
  };
  for (const msg of filtered.slice(-80).reverse()) {
    const card = document.createElement('div');
    card.className = 'rag-card feed-item ch-' + (msg.channel || 'user-to-bot');

    const head = document.createElement('div');
    head.className = 'rag-card-head';
    const route = document.createElement('strong');
    route.textContent = `${msg.from_name || msg.from_id} → ${msg.to_name || msg.to_id}`;

    const badge = document.createElement('span');
    badge.className = 'skill-badge' + (msg.channel === 'bot-to-bot' || msg.channel === 'governance' ? ' ai' : '');
    const ts = msg.timestamp ? new Date(msg.timestamp * 1000).toLocaleTimeString('th-TH', {hour12: false}) : '';
    badge.textContent = `${labels[msg.channel] || msg.channel}${ts ? ' · ' + ts : ''}`;
    head.append(route, badge);

    const body = document.createElement('p');
    body.className = 'rag-snippet';
    body.textContent = msg.content || '';

    card.append(head, body);
    box.appendChild(card);
  }
}

function renderAgentOrg(data) {
  if (!data) return;
  agentOrgData = data;
  const bots = Array.isArray(data.bots) ? data.bots : [];
  const teams = Array.isArray(data.teams) ? data.teams : [];
  const constitution = Array.isArray(data.constitution) ? data.constitution : [];
  const cases = Array.isArray(data.governance_cases) ? data.governance_cases : [];
  const ranks = data.ranks || {};

  if ($('agents-subtitle')) {
    const activeCount = bots.filter(b => b.status === 'active').length;
    $('agents-subtitle').textContent =
      `Bot พร้อมทำงาน ${activeCount}/${bots.length} ตัว · ${teams.length} ทีม · ธรรมนูญ AI ${constitution.length} มาตรา · บันทึกพิจารณาโทษ ${cases.length} เคส`;
  }

  // Team picker in Mission tab
  if ($('mission-team')) {
    const prev = $('mission-team').value;
    $('mission-team').replaceChildren(
      ...teams.map(t => new Option(`${t.name} (${(t.member_ids || []).length} Bot)`, t.id)),
      new Option('Bot ที่พร้อมทำงานทั้งหมดในองค์กร', ''),
    );
    if (Array.from($('mission-team').options).some(o => o.value === prev)) $('mission-team').value = prev;
  }

  // Reports-to, Team Lead, Team Exec, Enforcement Actor & Target selects
  if ($('bot-reports-to')) {
    $('bot-reports-to').replaceChildren(
      new Option('User (ผู้ใช้งานโดยตรง)', 'user'),
      ...bots.map(b => new Option(`${b.name} (${ranks[b.governance_rank]?.label_th || b.governance_rank})`, b.id)),
    );
  }
  for (const selId of ['team-lead', 'team-exec']) {
    if ($(selId)) {
      $(selId).replaceChildren(
        new Option('อัตโนมัติ / ไม่ระบุ', ''),
        ...bots.map(b => new Option(`${b.name} (${ranks[b.governance_rank]?.label_th || b.governance_rank})`, b.id)),
      );
    }
  }
  if ($('team-members-box')) {
    $('team-members-box').replaceChildren(...bots.map(b => {
      const lbl = document.createElement('label');
      lbl.className = 'check team-member-chip';
      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.value = b.id;
      cb.checked = true;
      lbl.append(cb, document.createTextNode(`${b.name} (${b.department})`));
      return lbl;
    }));
  }
  if ($('enforce-actor')) {
    const guardians = bots.filter(b => (ranks[b.governance_rank]?.level || 0) >= 1 && b.status === 'active');
    $('enforce-actor').replaceChildren(
      new Option('User (ผู้ใช้งาน · อำนาจสูงสุด ลำดับ 4)', 'user'),
      ...guardians.map(b => new Option(`${b.name} · ${ranks[b.governance_rank]?.label_th || b.governance_rank}`, b.id)),
    );
  }
  if ($('enforce-target')) {
    $('enforce-target').replaceChildren(...bots.map(b => new Option(`${b.name} (${b.status} · คะแนน ${b.score})`, b.id)));
  }
  if ($('enforce-article')) {
    $('enforce-article').replaceChildren(...constitution.map(a => new Option(a.title, a.id)));
  }

  // Bots Roster
  const botsBox = $('agent-bots-list');
  if (botsBox) {
    botsBox.replaceChildren();
    for (const bot of bots) {
      const card = document.createElement('div');
      card.className = 'domain-card' + (bot.status !== 'active' ? ' offline' : '');
      const head = document.createElement('div');
      head.className = 'domain-card-head';

      const pos = Number(bot.rank_position || 0);
      const medal = pos === 1 ? '🥇 #1 ' : pos === 2 ? '🥈 #2 ' : pos === 3 ? '🥉 #3 ' : (pos ? `#${pos} ` : '');
      const title = document.createElement('strong');
      title.textContent = `${medal}${bot.name} (${bot.id}) · ${bot.department}`;

      const badges = document.createElement('div');
      badges.className = 'storage-drive-actions';
      const rankBadge = document.createElement('span');
      rankBadge.className = 'skill-badge ai';
      rankBadge.textContent = (ranks[bot.governance_rank]?.label_th || bot.governance_rank) + ` (+${bot.rank_bonus ?? 0})`;
      const scoreBadge = document.createElement('span');
      scoreBadge.className = 'skill-badge';
      scoreBadge.textContent = `🏆 ${bot.score} แต้ม (งาน ${bot.tasks_completed || 0} · ชม ${bot.praises || 0} · ดุ ${bot.scolds || 0}) · ${bot.status === 'active' ? 'พร้อมทำงาน' : 'หยุดชั่วคราว'}`;
      badges.append(rankBadge, scoreBadge);

      const praiseBtn = document.createElement('button');
      praiseBtn.type = 'button';
      praiseBtn.className = 'subtle storage-mini-btn';
      praiseBtn.textContent = '👍 ชม (+1)';
      praiseBtn.onclick = handle(async () => {
        const res = await api('bot-score', {bot_id: bot.id, action: 'praise', reason: 'ชมเชยผลงาน'});
        renderAgentOrg(res.org);
        status(`ชม "${bot.name}" (+1 แต้ม → รวม ${res.event.score} แต้ม)`);
      });
      const scoldBtn = document.createElement('button');
      scoldBtn.type = 'button';
      scoldBtn.className = 'quiet storage-mini-btn';
      scoldBtn.textContent = '👎 ดุ (-1)';
      scoldBtn.onclick = handle(async () => {
        const res = await api('bot-score', {bot_id: bot.id, action: 'scold', reason: 'ตำหนิผลงาน'});
        renderAgentOrg(res.org);
        status(`ดุ "${bot.name}" (-1 แต้ม → เหลือ ${res.event.score} แต้ม)`);
      });
      badges.append(praiseBtn, scoldBtn);

      const launchBtn = document.createElement('button');
      launchBtn.type = 'button';
      launchBtn.className = 'primary storage-mini-btn';
      launchBtn.textContent = '🐙 ลอยนอก App';
      launchBtn.title = 'เปิด Bot นี้เป็นแอปหน้าต่างลอยแยกอิสระนอกโปรแกรมหลัก';
      launchBtn.onclick = handle(async () => {
        const res = await api('bot-launch', {bot_id: bot.id});
        status(`เปิดแอป Bot ลอยแยก "${res.bot_name}" แล้ว (PID ${res.pid})`);
      });
      badges.appendChild(launchBtn);

      const editBtn = document.createElement('button');
      editBtn.type = 'button';
      editBtn.className = 'subtle storage-mini-btn';
      editBtn.textContent = '🎨 Profile/สี';
      editBtn.onclick = () => populateBotForm(bot);
      badges.appendChild(editBtn);

      if (bot.status !== 'active') {
        const restoreBtn = document.createElement('button');
        restoreBtn.type = 'button';
        restoreBtn.className = 'subtle storage-mini-btn';
        restoreBtn.textContent = 'ปลดพักงาน';
        restoreBtn.onclick = handle(async () => {
          renderAgentOrg(await api('agent-bot', {reinstate: bot.id, actor_id: 'user'}));
          status(`ปลดพักงาน Bot "${bot.name}" แล้ว`);
        });
        badges.appendChild(restoreBtn);
      }

      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'quiet storage-mini-btn';
      delBtn.textContent = 'ลบ';
      delBtn.onclick = handle(async () => {
        renderAgentOrg(await api('agent-bot', {delete: bot.id}));
        status(`ลบ Bot "${bot.name}" แล้ว`);
      });
      badges.appendChild(delBtn);
      head.append(title, badges);

      const meta = document.createElement('small');
      meta.className = 'hardware-detail';
      const ownSkills = (bot.bot_skills || []).length ? bot.bot_skills.join(', ') : 'ไม่มี';
      const prof = bot.profile || {};
      const avatarTag = prof.avatar_type === 'octopus' ? `ปลาหมึก (${prof.palette || 'rainbow'})` : `${(prof.avatar_type || 'png').toUpperCase()} (${prof.avatar_file || ''})`;
      const wakes = Array.isArray(prof.wake_words) ? prof.wake_words.join(', ') : bot.name;
      meta.textContent =
        `Avatar: ${avatarTag} · คำเรียกเสียง: [${wakes}] · รายงานเฉพาะ: หัวหน้าทีม (${bot.reports_to}) & User · ` +
        `หน้าที่: ${bot.primary_role} · เชี่ยวชาญ: ${bot.specialty} · นิสัย: ${bot.personality} · Skill เฉพาะ: [${ownSkills}]`;

      card.append(head, meta);
      botsBox.appendChild(card);
    }
  }
  syncDirectBotPickers(bots);

  // Teams List
  const teamsBox = $('agent-teams-list');
  if (teamsBox) {
    teamsBox.replaceChildren();
    for (const team of teams) {
      const card = document.createElement('div');
      card.className = 'domain-card';
      const head = document.createElement('div');
      head.className = 'domain-card-head';
      const title = document.createElement('strong');
      title.textContent = `${team.name} · ${team.department}`;
      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'quiet storage-mini-btn';
      delBtn.textContent = 'ลบทีม';
      delBtn.onclick = handle(async () => {
        renderAgentOrg(await api('agent-team', {delete: team.id}));
        status(`ลบทีม "${team.name}" แล้ว`);
      });
      head.append(title, delBtn);

      const meta = document.createElement('small');
      meta.className = 'hardware-detail';
      meta.textContent =
        `สมาชิก (${(team.member_ids || []).length}): ${(team.member_ids || []).join(', ')} · ` +
        `สายรายงานผล: ${(team.reporting_chain || []).join(' → ')}`;

      card.append(head, meta);
      teamsBox.appendChild(card);
    }
  }

  // Constitution List
  const constBox = $('constitution-list');
  if (constBox) {
    constBox.replaceChildren();
    for (const art of constitution) {
      const card = document.createElement('div');
      card.className = 'domain-card';
      const head = document.createElement('div');
      head.className = 'domain-card-head';
      const title = document.createElement('strong');
      title.textContent = art.title;
      const right = document.createElement('div');
      right.className = 'storage-drive-actions';
      const sev = document.createElement('span');
      sev.className = 'skill-badge ai';
      sev.textContent = `โทษขั้นต่ำระดับ ${art.severity}`;
      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'quiet storage-mini-btn';
      delBtn.textContent = 'ลบ';
      delBtn.onclick = handle(async () => {
        renderAgentOrg(await api('agent-constitution', {delete: art.id}));
        status(`ลบมาตรา ${art.title} แล้ว`);
      });
      right.append(sev, delBtn);
      head.append(title, right);

      const ruleText = document.createElement('p');
      ruleText.className = 'rag-snippet';
      ruleText.textContent = art.rule + ((art.forbidden_patterns || []).length ? ` (คำต้องห้าม: ${art.forbidden_patterns.join(', ')})` : '');

      card.append(head, ruleText);
      constBox.appendChild(card);
    }
  }

  // Governance Audit Cases
  const casesBox = $('gov-cases-list');
  if (casesBox) {
    casesBox.replaceChildren();
    if (!cases.length) {
      const note = document.createElement('p');
      note.className = 'device-note';
      note.textContent = 'ยังไม่มีประวัติการลงโทษตามธรรมนูญ AI · Bot ทุกตัวปฏิบัติงานตามกฎเรียบร้อย';
      casesBox.appendChild(note);
    } else {
      for (const c of cases.slice(-40).reverse()) {
        const card = document.createElement('div');
        card.className = 'rag-card';
        const head = document.createElement('div');
        head.className = 'rag-card-head';
        const title = document.createElement('strong');
        title.textContent = `${c.penalty_label} → ${c.target_bot_name}`;
        const badge = document.createElement('span');
        badge.className = 'skill-badge ai';
        badge.textContent = `โดย ${c.actor_label}`;
        head.append(title, badge);
        const body = document.createElement('small');
        body.className = 'hardware-detail';
        body.textContent = `${c.outcome} · เหตุผล: ${c.reason}`;
        card.append(head, body);
        casesBox.appendChild(card);
      }
    }
  }

  renderAgentFeed();
}

async function loadAgentOrg() {
  try { renderAgentOrg(await api('agent-org')); }
  catch (error) { if ($('mission-status')) $('mission-status').textContent = error.message; }
}

if ($('agent-mission-form')) {
  $('agent-mission-form').onsubmit = handle(async event => {
    event.preventDefault();
    const goal = $('mission-goal').value.trim();
    if (!goal) return;
    const modeVal = $('preset')?.value || '';
    const selected = modeVal.startsWith(chatModelPrefix) ? modeVal.slice(chatModelPrefix.length).trim() : modelPicker.value.trim();
    const useVps = selected.startsWith(vpsPrefix);
    const model = useVps ? selected.slice(vpsPrefix.length) : selected;
    $('mission-status').textContent = 'กำลังเริ่มเดินงานทีม AI Bot…';
    await start({
      kind: 'agent-mission',
      goal,
      team_id: $('mission-team').value,
      mode: $('mission-mode').value,
      workspace: $('workspace').value.trim(),
      model,
      runtime: useVps ? 'vps' : 'local',
    }, 'mission-status');
  });
}
if ($('agent-clear-log')) {
  $('agent-clear-log').onclick = handle(async () => {
    renderAgentOrg(await api('agent-clear-log', {}));
    status('ล้างบันทึกการสนทนาทีม Bot แล้ว');
  });
}
let pendingBotAvatarFile = null;
let botAvatarTypeOverride = 'octopus';

function currentTentacleColors() {
  return Array.from(document.querySelectorAll('.bot-tent-color')).map(inp => inp.value || '#ff6b9d');
}

function applyPaletteToForm(palKey) {
  const pals = cachedAgentOrg?.palettes || {};
  const pal = pals[palKey];
  if (!pal) return;
  if ($('bot-head-color')) $('bot-head-color').value = pal.head_color;
  if ($('bot-body-color')) $('bot-body-color').value = pal.body_color;
  if ($('bot-cheek-color')) $('bot-cheek-color').value = pal.cheek_color;
  const inputs = Array.from(document.querySelectorAll('.bot-tent-color'));
  inputs.forEach((inp, idx) => {
    if (pal.tentacle_colors && pal.tentacle_colors[idx]) inp.value = pal.tentacle_colors[idx];
  });
}

function populateBotForm(bot) {
  if (!bot) return;
  if ($('bot-edit-id')) $('bot-edit-id').value = bot.id || '';
  $('bot-name').value = bot.name || '';
  $('bot-dept').value = bot.department || '';
  $('bot-rank').value = bot.governance_rank || 'member';
  $('bot-role').value = bot.primary_role || '';
  $('bot-specialty').value = bot.specialty || '';
  $('bot-personality').value = bot.personality || '';
  if ($('bot-reports-to')) $('bot-reports-to').value = bot.reports_to || 'user';
  $('bot-skills').value = (bot.bot_skills || []).join(', ');
  fillAgentModelSelect($('bot-model'), bot.model || '');
  $('bot-shared-skills').checked = bot.use_shared_skills !== false;
  $('bot-autonomous').checked = bot.autonomous !== false;
  const prof = bot.profile || {};
  if ($('bot-wake-words')) $('bot-wake-words').value = (prof.wake_words || [bot.name]).join(', ');
  if ($('bot-palette')) $('bot-palette').value = prof.palette || 'rainbow';
  if ($('bot-head-color') && prof.head_color) $('bot-head-color').value = prof.head_color;
  if ($('bot-body-color') && prof.body_color) $('bot-body-color').value = prof.body_color;
  if ($('bot-cheek-color') && prof.cheek_color) $('bot-cheek-color').value = prof.cheek_color;
  if (Array.isArray(prof.tentacle_colors)) {
    document.querySelectorAll('.bot-tent-color').forEach((inp, idx) => {
      if (prof.tentacle_colors[idx]) inp.value = prof.tentacle_colors[idx];
    });
  }
  if ($('bot-report-isolated')) $('bot-report-isolated').checked = prof.report_only_to_lead_and_user !== false;
  botAvatarTypeOverride = prof.avatar_type || 'octopus';
  pendingBotAvatarFile = null;
  if ($('bot-avatar-note')) {
    $('bot-avatar-note').textContent = prof.avatar_type === 'octopus'
      ? 'ตัวการ์ตูนปลาหมึกเคลื่อนไหวหนวดอิสระ'
      : `กำลังใช้ไฟล์ ${prof.avatar_file} (${prof.avatar_type.toUpperCase()})`;
  }
  $('bot-name').focus();
  status(`กำลังแก้ไข Profile ของ "${bot.name}"`);
}

function syncDirectBotPickers(bots = []) {
  const sel = $('direct-bot-select');
  const peer = $('direct-bot-peer');
  if (!sel || !peer) return;
  const prev = sel.value;
  const prevPeer = peer.value;
  sel.replaceChildren();
  peer.replaceChildren(new Option('ไม่คุยกับ Bot อื่น (รายงานเฉพาะหัวหน้าทีม & User)', ''));
  for (const b of bots) {
    if (b.status !== 'active') continue;
    sel.add(new Option(`${b.name} (${b.id})`, b.id));
    peer.add(new Option(`อนุญาตให้คุยกับ ${b.name}`, b.id));
  }
  if (prev && Array.from(sel.options).some(o => o.value === prev)) sel.value = prev;
  else if (Array.from(sel.options).some(o => o.value === 'bot-octo')) sel.value = 'bot-octo';
  if (prevPeer && Array.from(peer.options).some(o => o.value === prevPeer)) peer.value = prevPeer;
  syncAgentModels();
}

function fillAgentModelSelect(select, selected = '', shared = false) {
  if (!select) return;
  select.replaceChildren(new Option(shared ? 'ยังไม่ได้เลือกโมเดลกลาง' : 'ใช้โมเดลกลาง (ตามการตั้งค่าหลัก)', ''));
  const installedVps = prioritizePrimaryModels(
    (vpsCatalog.models || []).filter(entry => entry.installed),
    entry => entry.id,
  );
  const orderedOllama = prioritizePrimaryModels(installedOllamaModels);
  for (const entry of installedVps.filter(e => isPrimaryModelId(e.id))) {
    select.add(new Option((entry.label || entry.id) + ' · PASADHI', vpsPrefix + entry.id));
  }
  for (const name of orderedOllama.filter(isPrimaryModelId)) {
    select.add(new Option(name + ' · Ollama', name));
  }
  for (const entry of installedVps.filter(e => !isPrimaryModelId(e.id))) {
    select.add(new Option((entry.label || entry.id) + ' · PASADHI', vpsPrefix + entry.id));
  }
  for (const name of orderedOllama.filter(name => !isPrimaryModelId(name))) {
    select.add(new Option(name + ' · Ollama', name));
  }
  if (selected && !Array.from(select.options).some(option => option.value === selected)) {
    select.add(new Option(selected + ' · บันทึกไว้ / ยังไม่พบในรายการติดตั้ง', selected));
  }
  select.value = selected;
}

function syncAgentModels() {
  const bot = agentOrgData?.bots?.find(item => item.id === $('direct-bot-select')?.value);
  fillAgentModelSelect($('direct-bot-model'), bot?.model || '');
  if ($('direct-bot-model')) $('direct-bot-model').disabled = !bot;
  fillAgentModelSelect($('bot-model'), $('bot-model')?.value || '');
  fillAgentModelSelect($('agent-shared-model'), modelPicker.value || savedWorkModel, true);
  const catalog = $('agent-install-model');
  if (catalog) {
    const selected = catalog.value;
    const orderedCatalog = prioritizePrimaryModels(vpsCatalog.models || [], entry => entry.id);
    catalog.replaceChildren(...orderedCatalog.map(entry =>
      new Option(`${entry.label || entry.id} · ${entry.size}${entry.installed ? ' · ติดตั้งแล้ว' : ''}`, entry.id)));
    if (Array.from(catalog.options).some(option => option.value === selected)) catalog.value = selected;
    syncAgentInstallButton();
  }
}

function syncAgentInstallButton() {
  const item = (vpsCatalog.models || []).find(entry => entry.id === $('agent-install-model')?.value);
  if ($('agent-install-button')) {
    $('agent-install-button').disabled = !item || item.installed || Boolean(currentTask);
    $('agent-install-button').textContent = item?.installed ? 'ติดตั้งแล้ว' : 'Install โมเดลกลาง';
  }
}

if ($('direct-bot-select')) $('direct-bot-select').addEventListener('change', syncAgentModels);
if ($('direct-bot-model')) $('direct-bot-model').onchange = handle(async () => {
  const select = $('direct-bot-model');
  select.disabled = true;
  try {
    renderAgentOrg(await api('bot-model', {bot_id: $('direct-bot-select').value, model: select.value}));
    $('agent-model-status').textContent = 'บันทึกโมเดลแยกให้ Bot แล้ว';
  } finally { syncAgentModels(); }
});
if ($('agent-shared-model')) $('agent-shared-model').onchange = handle(async () => {
  modelPicker.value = $('agent-shared-model').value;
  savedWorkModel = modelPicker.value;
  await persistWorkProfile({model: modelPicker.value});
  syncChatModeOptions(false);
  syncAgentModels();
});
if ($('agent-install-model')) $('agent-install-model').onchange = syncAgentInstallButton;
if ($('agent-install-button')) $('agent-install-button').onclick = handle(async () => {
  const model = $('agent-install-model').value;
  if (!model || (vpsCatalog.models || []).find(item => item.id === model)?.installed) return;
  $('agent-model-status').textContent = 'กำลังติดตั้งโมเดลกลาง…';
  await start({kind: 'vps-install', model}, 'agent-model-status');
  syncAgentInstallButton();
});
if ($('agent-refresh-models')) $('agent-refresh-models').onclick = handle(async () => {
  renderCatalog(await api('vps-models'));
  await refreshModels();
  syncAgentModels();
  $('agent-model-status').textContent = 'รีเฟรชรายการโมเดลแล้ว';
});

if ($('bot-palette')) {
  $('bot-palette').onchange = () => {
    if ($('bot-palette').value !== 'custom') applyPaletteToForm($('bot-palette').value);
  };
}
for (const cid of ['bot-head-color', 'bot-body-color', 'bot-cheek-color']) {
  if ($(cid)) $(cid).oninput = () => { if ($('bot-palette')) $('bot-palette').value = 'custom'; };
}
for (const inp of document.querySelectorAll('.bot-tent-color')) {
  inp.oninput = () => { if ($('bot-palette')) $('bot-palette').value = 'custom'; };
}
if ($('bot-avatar-file')) {
  $('bot-avatar-file').onchange = () => {
    const f = $('bot-avatar-file').files?.[0];
    if (!f) return;
    pendingBotAvatarFile = f;
    botAvatarTypeOverride = (f.name.split('.').pop() || 'png').toLowerCase();
    if ($('bot-avatar-note')) $('bot-avatar-note').textContent = `เลือกไฟล์พร้อมอัปโหลด: ${f.name}`;
  };
}
if ($('bot-avatar-reset')) {
  $('bot-avatar-reset').onclick = () => {
    pendingBotAvatarFile = null;
    botAvatarTypeOverride = 'octopus';
    if ($('bot-avatar-file')) $('bot-avatar-file').value = '';
    if ($('bot-avatar-note')) $('bot-avatar-note').textContent = 'กลับไปใช้ตัวการ์ตูนปลาหมึกเคลื่อนไหวหนวดอิสระ';
  };
}

// Live mini animated octopus preview right inside the Profile editor!
(() => {
  const canvas = $('bot-octo-preview');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  function frame(now) {
    if (!$('agent-tab-bots')?.hidden && !$('agents')?.hidden) {
      const t = now * 0.001, W = canvas.width, H = canvas.height;
      ctx.clearRect(0, 0, W, H);
      const cx = W / 2, cy = H * 0.44 + Math.sin(t * 2.5) * 4;
      const headColor = $('bot-head-color')?.value || '#ff77b7';
      const bodyColor = $('bot-body-color')?.value || '#a855f7';
      const cheekColor = $('bot-cheek-color')?.value || '#ffb3c6';
      const tents = currentTentacleColors();
      for (let i = 0; i < 8; i++) {
        const norm = (i - 3.5) / 3.5;
        const ph = i * 0.9, fq = 2.2 + (i % 3) * 0.5;
        const w1 = Math.sin(t * fq + ph) * 8, w2 = Math.cos(t * fq * 1.3 + ph) * 10;
        const sx = cx + norm * 28, sy = cy + 22;
        ctx.save();
        ctx.lineCap = 'round';
        ctx.strokeStyle = tents[i % tents.length];
        ctx.lineWidth = 9.5;
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        ctx.bezierCurveTo(sx + norm * 16 + w1, sy + 16, sx + norm * 30 + w2, sy + 28, sx + norm * 40 + w2, sy + 36);
        ctx.stroke();
        ctx.restore();
      }
      const g = ctx.createRadialGradient(cx - 14, cy - 16, 6, cx, cy, 46);
      g.addColorStop(0, headColor); g.addColorStop(1, bodyColor);
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.ellipse(cx, cy - 3, 40, 34, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = cheekColor; ctx.globalAlpha = 0.7;
      ctx.beginPath(); ctx.ellipse(cx - 21, cy + 8, 6.5, 4, 0, 0, Math.PI * 2);
      ctx.ellipse(cx + 21, cy + 8, 6.5, 4, 0, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 1;
      for (const s of [-1, 1]) {
        ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(cx + s * 14, cy - 3, 10, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#1b1433'; ctx.beginPath(); ctx.arc(cx + s * 14, cy - 3, 6.8, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(cx + s * 14 - 2.6, cy - 5.6, 2.7, 0, Math.PI * 2); ctx.fill();
      }
      ctx.strokeStyle = '#311a4d'; ctx.lineWidth = 2; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.arc(cx, cy + 7, 5.5, 0.2 * Math.PI, 0.8 * Math.PI); ctx.stroke();
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

if ($('direct-bot-launch')) {
  $('direct-bot-launch').onclick = handle(async () => {
    const bid = $('direct-bot-select')?.value;
    if (!bid) return;
    const res = await api('bot-launch', {bot_id: bid});
    status(`เปิดแอป Bot ลอยแยก "${res.bot_name}" นอกหน้าต่างหลักแล้ว (PID ${res.pid})`);
  });
}
if ($('direct-bot-form')) {
  $('direct-bot-form').onsubmit = handle(async event => {
    event.preventDefault();
    const bot_id = $('direct-bot-select')?.value;
    const command = ($('direct-bot-cmd')?.value || '').trim();
    const peer = $('direct-bot-peer')?.value || '';
    if (!bot_id || !command) return;
    $('direct-bot-run').disabled = true;
    $('direct-bot-status').textContent = 'กำลังส่งคำสั่งให้ Bot ทำงานอิสระ…';
    try {
      const res = await api('bot-command', {
        bot_id,
        command,
        source: 'main',
        talk_to_bot_ids: peer ? [peer] : [],
        workspace: $('workspace')?.value?.trim() || '',
      });
      $('direct-bot-cmd').value = '';
      const leadNote = res.team_lead ? `หัวหน้าทีม (${res.team_lead.name}) และ User` : 'User';
      $('direct-bot-status').textContent = `[${res.bot_name} รายงานถึง ${leadNote}]: ${res.reply}`;
      await loadAgentOrg();
      status(`Bot "${res.bot_name}" ทำงานเสร็จและรายงานถึง ${leadNote} แล้ว`);
    } finally {
      $('direct-bot-run').disabled = false;
    }
  });
}

if ($('agent-bot-form')) {
  $('agent-bot-form').onsubmit = handle(async event => {
    event.preventDefault();
    const editId = ($('bot-edit-id')?.value || '').trim();
    const savedOrg = await api('agent-bot', {
      id: editId || undefined,
      name: $('bot-name').value.trim(),
      department: $('bot-dept').value.trim(),
      governance_rank: $('bot-rank').value,
      primary_role: $('bot-role').value.trim(),
      specialty: $('bot-specialty').value.trim(),
      personality: $('bot-personality').value.trim(),
      reports_to: $('bot-reports-to').value,
      bot_skills: $('bot-skills').value.trim(),
      model: $('bot-model').value.trim(),
      use_shared_skills: $('bot-shared-skills').checked,
      autonomous: $('bot-autonomous').checked,
      profile: {
        avatar_type: botAvatarTypeOverride,
        palette: $('bot-palette')?.value || 'rainbow',
        head_color: $('bot-head-color')?.value || '#ff77b7',
        body_color: $('bot-body-color')?.value || '#a855f7',
        cheek_color: $('bot-cheek-color')?.value || '#ffb3c6',
        tentacle_colors: currentTentacleColors(),
        wake_words: $('bot-wake-words')?.value?.trim() || '',
        report_only_to_lead_and_user: $('bot-report-isolated')?.checked !== false,
      },
    });
    let finalOrg = savedOrg;
    if (pendingBotAvatarFile) {
      const targetName = $('bot-name').value.trim();
      const matchedBot = (savedOrg.bots || []).find(b => b.id === editId || b.name === targetName);
      if (matchedBot) {
        const b64 = await new Promise((resolve, reject) => {
          const r = new FileReader();
          r.onload = () => resolve(String(r.result).split(',')[1] || '');
          r.onerror = () => reject(new Error('อ่านไฟล์ Avatar ไม่สำเร็จ'));
          r.readAsDataURL(pendingBotAvatarFile);
        });
        const upRes = await api('bot-avatar', {bot_id: matchedBot.id, name: pendingBotAvatarFile.name, data: b64});
        finalOrg = upRes.org || savedOrg;
      }
      pendingBotAvatarFile = null;
    }
    if ($('bot-edit-id')) $('bot-edit-id').value = '';
    $('bot-name').value = '';
    if ($('bot-wake-words')) $('bot-wake-words').value = '';
    $('bot-role').value = '';
    $('bot-specialty').value = '';
    $('bot-personality').value = '';
    $('bot-skills').value = '';
    $('bot-model').value = '';
    botAvatarTypeOverride = 'octopus';
    if ($('bot-avatar-file')) $('bot-avatar-file').value = '';
    renderAgentOrg(finalOrg);
    status('บันทึก AI Bot & Profile อิสระเรียบร้อยแล้ว');
  });
}
if ($('agent-team-form')) {
  $('agent-team-form').onsubmit = handle(async event => {
    event.preventDefault();
    const member_ids = Array.from($('team-members-box').querySelectorAll('input[type="checkbox"]:checked')).map(cb => cb.value);
    const updated = await api('agent-team', {
      name: $('team-name').value.trim(),
      department: $('team-dept').value.trim(),
      lead_bot_id: $('team-lead').value,
      executive_bot_id: $('team-exec').value,
      member_ids,
      autonomous: $('team-autonomous').checked,
    });
    $('team-name').value = '';
    $('team-dept').value = '';
    renderAgentOrg(updated);
    status('บันทึกกลุ่ม/ทีม Bot เรียบร้อยแล้ว');
  });
}
if ($('agent-enforce-form')) {
  $('agent-enforce-form').onsubmit = handle(async event => {
    event.preventDefault();
    const res = await api('agent-enforce', {
      actor_id: $('enforce-actor').value,
      target_bot_id: $('enforce-target').value,
      penalty_code: $('enforce-penalty').value,
      article_id: $('enforce-article').value,
      reason: $('enforce-reason').value.trim(),
    });
    $('enforce-reason').value = '';
    renderAgentOrg(res.org);
    $('enforce-status').textContent = `ดำเนินการแล้ว: ${res.case.penalty_label} → ${res.case.target_bot_name} (${res.case.outcome})`;
    status(`บังคับใช้บทลงโทษ ${res.case.penalty_label} เรียบร้อยแล้ว`);
  });
}
if ($('constitution-form')) {
  $('constitution-form').onsubmit = handle(async event => {
    event.preventDefault();
    const updated = await api('agent-constitution', {
      title: $('const-title').value.trim(),
      rule: $('const-rule').value.trim(),
      severity: Number($('const-severity').value) || 2,
      forbidden_patterns: $('const-patterns').value.trim(),
    });
    $('const-title').value = '';
    $('const-rule').value = '';
    $('const-patterns').value = '';
    renderAgentOrg(updated);
    status('เพิ่มมาตราธรรมนูญ AI ใหม่แล้ว');
  });
}

// === 7 Themes + Visual Impairment & Blind Accessibility Engine (v1.1.4) ===
const THEME_META = {
  light: {label: 'สว่าง (Light)', color: '#5a389e'},
  pearl: {label: 'ขาวมุก (Pearl White)', color: '#6b5891'},
  vibrant: {label: 'สีสดใส (Vibrant)', color: '#7c3aed'},
  dark: {label: 'Dark Mode (โหมดมืด)', color: '#0d0f1a'},
  grayscale: {label: 'Gray Scale (โทนเทา)', color: '#262626'},
  bw: {label: 'ขาว-ดำ คอนทราสต์สูง (Black & White)', color: '#000000'},
  blind: {label: 'โหมดคนตาบอด (Blind / Voice & Screen Reader)', color: '#000000'},
};
const VIEW_ORDER = ['dashboard', 'chat', 'agents', 'media', 'browser', 'rag', 'workers', 'credits', 'updates', 'settings'];
let uiPrefs = {
  theme: 'light',
  tts_enabled: false,
  focus_announce: false,
  speech_rate: 1.0,
};
let lastAiSpokenText = '';
let lastFocusSpokenAt = 0;

function stopSpeech() {
  try {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  } catch { /* ignore unsupported TTS */ }
}

function speakText(text, {interrupt = true} = {}) {
  const clean = String(text || '').replace(/[`*_#>]+/g, ' ').replace(/\s+/g, ' ').trim();
  if (!clean || !('speechSynthesis' in window)) return false;
  try {
    if (interrupt) window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(clean.slice(0, 1800));
    utter.lang = /[\u0e00-\u0e7f]/.test(clean) ? 'th-TH' : 'en-US';
    utter.rate = Math.max(0.5, Math.min(2.0, Number(uiPrefs.speech_rate) || 1.0));
    window.speechSynthesis.speak(utter);
    return true;
  } catch {
    return false;
  }
}

function announceA11y(text, shouldSpeak = false) {
  const clean = String(text || '').trim();
  if (!clean) return;
  const live = $('a11y-announcer');
  if (live) {
    live.textContent = '';
    requestAnimationFrame(() => { live.textContent = clean; });
  }
  if (shouldSpeak || uiPrefs.theme === 'blind' || uiPrefs.tts_enabled) {
    speakText(clean, {interrupt: true});
  }
}

function onAiAnswerForA11y(answerText) {
  lastAiSpokenText = String(answerText || '').trim();
  if (uiPrefs.theme === 'blind' || uiPrefs.tts_enabled) {
    announceA11y('คำตอบจาก PASADHI: ' + lastAiSpokenText, true);
  }
}

function describeCurrentScreen() {
  const activeNav = document.querySelector('.nav.current');
  const activeName = activeNav ? activeNav.textContent.trim() : ($('location')?.textContent || 'แชต');
  if (lastAiSpokenText && !$('chat').hidden) {
    return `คุณอยู่ที่หน้า ${activeName} · คำตอบล่าสุดจาก PASADHI คือ: ${lastAiSpokenText}`;
  }
  const activeView = document.querySelector('.view:not([hidden])');
  const heading = activeView?.querySelector('h1')?.textContent?.trim() || activeName;
  const sub = activeView?.querySelector('.heading p, .intro p')?.textContent?.trim() || '';
  return `คุณอยู่ที่หน้า ${heading}. ${sub} กด Alt บวก H เพื่อฟังคีย์ลัดทั้งหมด`;
}

const BLIND_SHORTCUTS_GUIDE =
  'คีย์ลัดโหมดคนตาบอดของ PASADHI: ' +
  'กด Alt บวก 1 ถึง 9 และ 0 เพื่อสลับทั้ง 10 หน้าจอ, ' +
  'กด Alt บวก C เพื่อไปยังช่องพิมพ์แชตทันที, ' +
  'กด Alt บวก M เพื่อเปิดหรือปิดไมโครโฟนสั่งงานด้วยเสียง, ' +
  'กด Alt บวก R เพื่ออ่านหน้าปัจจุบันหรือคำตอบ AI ล่าสุด, ' +
  'กด Alt บวก S เพื่อหยุดเสียงอ่านทันที, ' +
  'และกด Alt บวก H เพื่อฟังคู่มือคีย์ลัดนี้อีกครั้ง';

function applyUiPreferences(prefs, {announce = false} = {}) {
  if (!prefs || typeof prefs !== 'object') return;
  const theme = Object.prototype.hasOwnProperty.call(THEME_META, prefs.theme) ? prefs.theme : 'light';
  uiPrefs = {
    theme,
    tts_enabled: Boolean(prefs.tts_enabled),
    focus_announce: Boolean(prefs.focus_announce),
    speech_rate: Math.max(0.5, Math.min(2.0, Number(prefs.speech_rate) || 1.0)),
  };
  document.documentElement.dataset.theme = theme;
  const metaTheme = document.querySelector('meta[name="theme-color"]');
  if (metaTheme) metaTheme.setAttribute('content', THEME_META[theme].color);
  try { localStorage.setItem('pasadhi-ui-prefs', JSON.stringify(uiPrefs)); } catch { /* ignore */ }

  if ($('theme-quick')) $('theme-quick').value = theme;
  for (const card of document.querySelectorAll('[data-theme-choice]')) {
    card.setAttribute('aria-checked', String(card.dataset.themeChoice === theme));
  }
  if ($('a11y-tts-enabled')) $('a11y-tts-enabled').checked = uiPrefs.tts_enabled;
  if ($('a11y-focus-announce')) $('a11y-focus-announce').checked = uiPrefs.focus_announce;
  if ($('a11y-speech-rate')) $('a11y-speech-rate').value = String(uiPrefs.speech_rate);
  if ($('a11y-speech-rate-val')) $('a11y-speech-rate-val').textContent = uiPrefs.speech_rate.toFixed(1) + '×';
  if ($('blind-bar')) $('blind-bar').hidden = theme !== 'blind';

  if (announce) {
    const label = THEME_META[theme].label;
    if ($('a11y-status')) {
      $('a11y-status').textContent = theme === 'blind'
        ? 'เปิดโหมดคนตาบอดแล้ว · เสียงอ่านอัตโนมัติและคีย์ลัดพร้อมใช้งาน (Alt+H ฟังคีย์ลัด)'
        : 'เปลี่ยนธีมเป็น ' + label + ' แล้ว';
    }
    if (theme === 'blind') {
      announceA11y('เปิดโหมดคนตาบอดของ PASADHI แล้ว ระบบจะอ่านหน้าจอและคำตอบเอไอให้อัตโนมัติ ' + BLIND_SHORTCUTS_GUIDE, true);
    } else {
      announceA11y('เปลี่ยนธีมเป็น ' + label + ' แล้ว', uiPrefs.tts_enabled);
    }
  }
}

async function saveUiPreferences(patch, {announce = true} = {}) {
  const next = {...uiPrefs, ...patch};
  if (patch.theme === 'blind' && patch.tts_enabled === undefined) {
    next.tts_enabled = true;
    next.focus_announce = true;
  }
  applyUiPreferences(next, {announce});
  if (!token) return;
  try {
    const saved = await api('ui-preferences', next);
    applyUiPreferences(saved, {announce: false});
  } catch (error) {
    status(error.message);
  }
}

// Restore saved theme immediately before network response to avoid visual flash
try {
  const cached = JSON.parse(localStorage.getItem('pasadhi-ui-prefs') || 'null');
  if (cached && typeof cached === 'object') applyUiPreferences(cached, {announce: false});
} catch { /* ignore */ }

if ($('theme-quick')) {
  $('theme-quick').onchange = () => { void saveUiPreferences({theme: $('theme-quick').value}, {announce: true}); };
}
for (const card of document.querySelectorAll('[data-theme-choice]')) {
  card.onclick = () => { void saveUiPreferences({theme: card.dataset.themeChoice}, {announce: true}); };
}
if ($('a11y-tts-enabled')) {
  $('a11y-tts-enabled').onchange = () => {
    void saveUiPreferences({tts_enabled: $('a11y-tts-enabled').checked}, {announce: false});
    announceA11y($('a11y-tts-enabled').checked ? 'เปิดเสียงอ่านอัตโนมัติแล้ว' : 'ปิดเสียงอ่านอัตโนมัติแล้ว', $('a11y-tts-enabled').checked);
  };
}
if ($('a11y-focus-announce')) {
  $('a11y-focus-announce').onchange = () => {
    void saveUiPreferences({focus_announce: $('a11y-focus-announce').checked}, {announce: false});
  };
}
if ($('a11y-speech-rate')) {
  $('a11y-speech-rate').oninput = () => {
    const rate = Number($('a11y-speech-rate').value) || 1.0;
    if ($('a11y-speech-rate-val')) $('a11y-speech-rate-val').textContent = rate.toFixed(1) + '×';
  };
  $('a11y-speech-rate').onchange = () => {
    const rate = Number($('a11y-speech-rate').value) || 1.0;
    void saveUiPreferences({speech_rate: rate}, {announce: false});
    if (uiPrefs.theme === 'blind' || uiPrefs.tts_enabled) {
      speakText(`ตั้งความเร็วเสียงอ่านเป็น ${rate.toFixed(1)} เท่าแล้ว`);
    }
  };
}
if ($('a11y-test-voice')) {
  $('a11y-test-voice').onclick = () => speakText('สวัสดีครับ นี่คือเสียงอ่านจาก PASADHI Work โหมดช่วยผู้พิการทางสายตา พร้อมใช้งานครับ');
}
if ($('a11y-speak-shortcuts')) {
  $('a11y-speak-shortcuts').onclick = () => speakText(BLIND_SHORTCUTS_GUIDE);
}
if ($('a11y-stop-voice')) $('a11y-stop-voice').onclick = stopSpeech;
if ($('blind-read-now')) $('blind-read-now').onclick = () => speakText(describeCurrentScreen());
if ($('blind-stop-speech')) $('blind-stop-speech').onclick = stopSpeech;
if ($('blind-voice-cmd')) $('blind-voice-cmd').onclick = () => { view('chat'); $('voice')?.click(); };
if ($('blind-shortcuts-help')) $('blind-shortcuts-help').onclick = () => speakText(BLIND_SHORTCUTS_GUIDE);

document.addEventListener('focusin', event => {
  if (!uiPrefs.focus_announce && uiPrefs.theme !== 'blind') return;
  const now = Date.now();
  if (now - lastFocusSpokenAt < 180) return;
  const el = event.target;
  if (!(el instanceof HTMLElement)) return;
  const label = el.getAttribute('aria-label') || el.getAttribute('title') ||
    (el.labels && el.labels[0]?.textContent) || el.textContent || el.getAttribute('placeholder') || '';
  const clean = label.replace(/\s+/g, ' ').trim();
  if (clean && clean.length <= 160) {
    lastFocusSpokenAt = now;
    speakText(clean, {interrupt: true});
  }
});

document.addEventListener('keydown', event => {
  if (!event.altKey || event.ctrlKey || event.metaKey) return;
  const key = event.key.toLowerCase();
  if (/^[0-9]$/.test(key)) {
    const idx = key === '0' ? 9 : Number(key) - 1;
    const targetView = VIEW_ORDER[idx];
    if (targetView && $(targetView)) {
      event.preventDefault();
      view(targetView);
      $('workspace-main')?.focus();
    }
    return;
  }
  if (key === 'r') {
    event.preventDefault();
    speakText(describeCurrentScreen());
  } else if (key === 's') {
    event.preventDefault();
    stopSpeech();
    announceA11y('หยุดเสียงอ่านแล้ว', false);
  } else if (key === 'm') {
    event.preventDefault();
    view('chat');
    $('voice')?.click();
  } else if (key === 'c') {
    event.preventDefault();
    view('chat');
    $('prompt')?.focus();
    announceA11y('ช่องพิมพ์ข้อความแชต กด Enter เพื่อส่งบรรทัดเดียวทันที', uiPrefs.theme === 'blind' || uiPrefs.tts_enabled);
  } else if (key === 'h') {
    event.preventDefault();
    speakText(BLIND_SHORTCUTS_GUIDE);
  }
});

// === Side Window Viewer (Image, Web, Video/Audio, PDF, Word, Excel, PPT, TXT/MD/Code, CAD/3D) & Terminal/Compiler ===
let sideOpen = false;
let sideTab = 'viewer';
let cachedAdminStatus = {configured: false, unlocked: false, remaining_sec: 0};
let lastSidePreview = null;
let termSessionId = '';
let termSinceSeq = 0;
let termPollTimer = null;
let termStarting = false;
let termHistory = [];
let termHistIdx = -1;
let sideBrowserCurrentUrl = '';
let cachedTerminalEnabled = false;

function stopTermPolling() {
  if (termPollTimer) {
    clearInterval(termPollTimer);
    termPollTimer = null;
  }
}

function setSideWindow(open, tab = null) {
  sideOpen = Boolean(open);
  if ($('side-window')) $('side-window').hidden = !sideOpen;
  if ($('side-window-toggle')) $('side-window-toggle').setAttribute('aria-expanded', String(sideOpen));
  if (!sideOpen) {
    stopTermPolling();
    return;
  }
  if (tab) switchSideTab(tab);
  else if (sideTab === 'terminal') void ensureTerminalSession(false);
}

function switchSideTab(tab) {
  sideTab = ['files', 'terminal', 'browser'].includes(tab) ? tab : 'viewer';
  for (const btn of document.querySelectorAll('[data-side-tab]')) {
    btn.classList.toggle('active', btn.dataset.sideTab === sideTab);
  }
  if ($('side-tab-viewer')) $('side-tab-viewer').hidden = sideTab !== 'viewer';
  if ($('side-tab-files')) $('side-tab-files').hidden = sideTab !== 'files';
  if ($('side-tab-terminal')) $('side-tab-terminal').hidden = sideTab !== 'terminal';
  if ($('side-tab-browser')) $('side-tab-browser').hidden = sideTab !== 'browser';
  if (sideTab !== 'terminal') stopTermPolling();
  if (sideTab === 'files') void loadWorkspaceTree();
  void loadTerminalStatus().then(() => {
    if (sideOpen && sideTab === 'terminal') void ensureTerminalSession(false);
  });
}

// === Full AI Agent Workspace Directory Hierarchy & Cross-OS Permission Flow ===
let lastAgentPerms = null;
const wsCollapsedDirs = new Set();

function formatTreeSize(bytes) {
  const n = Number(bytes) || 0;
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function renderAgentPermissions(perms) {
  if (!perms || typeof perms !== 'object') return;
  lastAgentPerms = perms;
  const osInfo = perms.os_access || {};
  const wsPath = perms.workspace || osInfo.path || '-';
  if ($('agent-ws-path')) {
    $('agent-ws-path').textContent = wsPath;
    $('agent-ws-path').title = wsPath;
  }
  if ($('ws-tree-root')) {
    $('ws-tree-root').textContent = wsPath;
    $('ws-tree-root').title = wsPath;
  }
  if ($('agent-ws-os')) {
    $('agent-ws-os').textContent = osInfo.os_name || 'OS';
    $('agent-ws-os').className = 'perm-pill ' + ((osInfo.readable && osInfo.writable) ? 'ok' : 'off');
    $('agent-ws-os').title = osInfo.hint || `${osInfo.os_name || 'OS'} · อ่าน=${osInfo.readable ? 'ได้' : 'ไม่ได้'} · เขียน=${osInfo.writable ? 'ได้' : 'ไม่ได้'}`;
  }
  const setPill = (id, label, ok) => {
    const el = $(id);
    if (!el) return;
    el.textContent = ok ? `✓ ${label}` : `✕ ${label}`;
    el.className = 'perm-pill ' + (ok ? 'ok' : 'off');
  };
  setPill('perm-pill-read', 'อ่าน', Boolean(perms.read));
  setPill('perm-pill-write', 'เขียน', Boolean(perms.write));
  setPill('perm-pill-exec', 'รันโค้ด', Boolean(perms.execute));
  if ($('ws-tree-os-status')) {
    const rwOk = Boolean(osInfo.readable && osInfo.writable);
    $('ws-tree-os-status').textContent = rwOk
      ? `${osInfo.os_name || 'OS'}: อ่าน/เขียนได้`
      : `${osInfo.os_name || 'OS'}: สิทธิ์ถูกจำกัด`;
    $('ws-tree-os-status').className = 'perm-pill ' + (rwOk ? 'ok' : 'off');
    $('ws-tree-os-status').title = osInfo.hint || osInfo.error || '';
  }
  if ($('ws-perm-os-label')) {
    $('ws-perm-os-label').textContent = `ระบบปฏิบัติการ: ${osInfo.os_name || 'OS'} — เลือกสิทธิ์ที่อนุญาตให้ AI Agent ทำงานภายใน Workspace`;
  }
  if ($('ws-perm-path')) $('ws-perm-path').textContent = wsPath;
  if ($('ws-perm-os-status')) {
    $('ws-perm-os-status').textContent =
      `สถานะจาก OS: ${osInfo.exists ? 'พบโฟลเดอร์' : 'ยังไม่มีโฟลเดอร์'} · อ่าน: ${osInfo.readable ? 'ได้' : 'ไม่ได้'} · เขียน: ${osInfo.writable ? 'ได้' : 'ไม่ได้'}`;
  }
  if ($('ws-perm-os-hint')) {
    const hintText = osInfo.hint || osInfo.error || '';
    $('ws-perm-os-hint').hidden = !hintText;
    $('ws-perm-os-hint').textContent = hintText;
  }
  if ($('ws-perm-read')) $('ws-perm-read').checked = Boolean(perms.read);
  if ($('ws-perm-write')) $('ws-perm-write').checked = Boolean(perms.write);
  if ($('ws-perm-exec')) $('ws-perm-exec').checked = Boolean(perms.execute);
  if ($('ws-perm-auto-write')) $('ws-perm-auto-write').checked = Boolean(perms.auto_approve_writes);
}

async function loadAgentPermissions() {
  if (!token) return null;
  try {
    const perms = await api('agent-permissions');
    renderAgentPermissions(perms);
    return perms;
  } catch {
    return null;
  }
}

async function openWsPermDialog() {
  await loadAgentPermissions();
  const dlg = $('ws-perm-dialog');
  if (dlg && !dlg.open) dlg.showModal();
}

async function saveAgentPermissionsFromDialog(grantAll = false) {
  const payload = grantAll
    ? {read: true, write: true, execute: true, allow_compilers: true, auto_approve_writes: true, consent_acknowledged: true}
    : {
        read: Boolean($('ws-perm-read')?.checked),
        write: Boolean($('ws-perm-write')?.checked),
        execute: Boolean($('ws-perm-exec')?.checked),
        allow_compilers: Boolean($('ws-perm-exec')?.checked),
        auto_approve_writes: Boolean($('ws-perm-auto-write')?.checked),
        consent_acknowledged: true,
      };
  const saved = await api('agent-permissions', payload);
  renderAgentPermissions(saved);
  await api('workspace-fs', {action: 'request_access'}).then(res => {
    if (res?.permissions) renderAgentPermissions(res.permissions);
    if (res?.tree) renderWorkspaceTree(res.tree);
  }).catch(() => {});
  if ($('ws-perm-dialog')?.open) $('ws-perm-dialog').close();
  void loadTerminalStatus();
  status(grantAll ? 'อนุญาต Full AI Agent (อ่าน / เขียน / รันโค้ด) เรียบร้อยแล้ว' : 'บันทึกสิทธิ์ Workspace แล้ว');
}

function buildTreeNodes(items, wsRoot) {
  const ul = document.createElement('ul');
  ul.className = 'ws-tree-list';
  for (const node of items || []) {
    const li = document.createElement('li');
    const row = document.createElement('div');
    row.className = 'ws-tree-row ' + (node.kind === 'dir' ? 'ws-tree-dir' : 'ws-tree-file');

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ws-tree-btn';
    btn.title = node.path;
    if (node.kind === 'dir') {
      const collapsed = wsCollapsedDirs.has(node.path);
      btn.textContent = `${collapsed ? '▸' : '▾'} 📁 ${node.name}/`;
      btn.onclick = () => {
        if (wsCollapsedDirs.has(node.path)) wsCollapsedDirs.delete(node.path);
        else wsCollapsedDirs.add(node.path);
        if (lastWorkspaceTree) renderWorkspaceTree(lastWorkspaceTree);
      };
      row.appendChild(btn);
      li.appendChild(row);
      if (!collapsed && Array.isArray(node.children) && node.children.length) {
        const sub = buildTreeNodes(node.children, wsRoot);
        sub.className = 'ws-tree-children';
        li.appendChild(sub);
      }
    } else {
      btn.textContent = `📄 ${node.name}`;
      btn.onclick = handle(() => previewInSideWindow({workspace: wsRoot, path: node.path}));
      const sz = document.createElement('span');
      sz.className = 'ws-tree-size';
      sz.textContent = formatTreeSize(node.size);
      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'ws-tree-del';
      del.title = `ลบไฟล์ ${node.path}`;
      del.textContent = '×';
      del.onclick = handle(async () => {
        if (!window.confirm(`ต้องการลบไฟล์ ${node.path} ใน Workspace หรือไม่?`)) return;
        const res = await api('workspace-fs', {action: 'delete_file', path: node.path});
        if (res?.tree) renderWorkspaceTree(res.tree);
        status(`ลบไฟล์ ${node.path} แล้ว`);
      });
      row.append(btn, sz, del);
      li.appendChild(row);
    }
    ul.appendChild(li);
  }
  return ul;
}

let lastWorkspaceTree = null;
function renderWorkspaceTree(data) {
  if (!data || typeof data !== 'object') return;
  lastWorkspaceTree = data;
  if (data.permissions) renderAgentPermissions(data.permissions);
  const body = $('ws-tree-body');
  if (!body) return;
  if ($('ws-tree-summary')) {
    const trunc = data.truncated ? ' (แสดงบางส่วน)' : '';
    $('ws-tree-summary').textContent = `โฟลเดอร์ ${data.total_dirs || 0} · ไฟล์ ${data.total_files || 0}${trunc}`;
  }
  body.replaceChildren();
  if (!Array.isArray(data.tree) || !data.tree.length) {
    const empty = document.createElement('p');
    empty.className = 'device-note';
    empty.textContent = data.permissions?.read === false
      ? 'ปิดสิทธิ์อ่าน Workspace อยู่ — กด “🔐 สิทธิ์ OS” เพื่ออนุญาต'
      : 'ยังไม่มีไฟล์ใน Workspace นี้ — สั่ง AI Agent ให้สร้างโปรเจกต์หรือกด “+ ไฟล์ใหม่” ได้เลย';
    body.appendChild(empty);
    return;
  }
  body.appendChild(buildTreeNodes(data.tree, data.root || $('workspace')?.value?.trim() || ''));
}

async function loadWorkspaceTree() {
  if (!token) return;
  try {
    renderWorkspaceTree(await api('workspace-tree'));
  } catch (error) {
    if ($('ws-tree-body')) {
      const p = document.createElement('p');
      p.className = 'device-note';
      p.textContent = error.message;
      $('ws-tree-body').replaceChildren(p);
    }
  }
}

if ($('chat-open-files-tree')) $('chat-open-files-tree').onclick = () => setSideWindow(true, 'files');
if ($('open-ws-perm-btn')) $('open-ws-perm-btn').onclick = handle(openWsPermDialog);
if ($('ws-tree-perm-btn')) $('ws-tree-perm-btn').onclick = handle(openWsPermDialog);
if ($('ws-perm-cancel')) $('ws-perm-cancel').onclick = () => $('ws-perm-dialog')?.close();
if ($('ws-perm-save')) $('ws-perm-save').onclick = handle(() => saveAgentPermissionsFromDialog(false));
if ($('ws-perm-grant-all')) $('ws-perm-grant-all').onclick = handle(() => saveAgentPermissionsFromDialog(true));
if ($('ws-tree-refresh')) $('ws-tree-refresh').onclick = handle(loadWorkspaceTree);
if ($('ws-tree-mkdir')) $('ws-tree-mkdir').onclick = handle(async () => {
  const rel = window.prompt('ชื่อโฟลเดอร์ใหม่ใน Workspace (เช่น src/app):', '');
  if (!rel || !rel.trim()) return;
  const res = await api('workspace-fs', {action: 'mkdir', path: rel.trim()});
  if (res?.tree) renderWorkspaceTree(res.tree);
  status(`สร้างโฟลเดอร์ ${rel.trim()} แล้ว`);
});
if ($('ws-tree-newfile')) $('ws-tree-newfile').onclick = handle(async () => {
  const rel = window.prompt('ชื่อไฟล์ใหม่ใน Workspace (เช่น hello.py):', '');
  if (!rel || !rel.trim()) return;
  const res = await api('workspace-fs', {action: 'create_file', path: rel.trim(), content: ''});
  if (res?.tree) renderWorkspaceTree(res.tree);
  status(`สร้างไฟล์ ${rel.trim()} แล้ว`);
  await previewInSideWindow({workspace: res?.tree?.root || '', path: rel.trim()});
});
if (token) void loadAgentPermissions();

if ($('side-window-toggle')) $('side-window-toggle').onclick = () => setSideWindow(!sideOpen);
if ($('side-window-close')) $('side-window-close').onclick = () => setSideWindow(false);
for (const btn of document.querySelectorAll('[data-side-tab]')) {
  btn.onclick = () => switchSideTab(btn.dataset.sideTab);
}

function renderCad3dCanvas(container, data) {
  const wrap = document.createElement('div');
  wrap.className = 'cad-canvas-wrap';
  const canvas = document.createElement('canvas');
  canvas.className = 'cad-canvas';
  canvas.width = 520;
  canvas.height = 320;
  const bar = document.createElement('div');
  bar.className = 'actions';
  const stats = document.createElement('small');
  stats.className = 'hardware-detail';
  const statPairs = Object.entries(data.stats || {}).map(([k, v]) => `${k}: ${v}`).join(' · ');
  stats.textContent = `${data.format} · ${statPairs}` + (data.bounds ? ` · Bounds [${data.bounds.min.join(', ')}] → [${data.bounds.max.join(', ')}]` : '');

  const segs = Array.isArray(data.segments) ? data.segments : [];
  if (segs.length) {
    let yaw = 0.6, pitch = 0.45, zoom = 1.0, dragging = false, lastX = 0, lastY = 0;
    const bMin = data.bounds?.min || [-1, -1, -1];
    const bMax = data.bounds?.max || [1, 1, 1];
    const cx = (bMin[0] + bMax[0]) / 2, cy = (bMin[1] + bMax[1]) / 2, cz = (bMin[2] + bMax[2]) / 2;
    const span = Math.max(bMax[0] - bMin[0], bMax[1] - bMin[1], bMax[2] - bMin[2], 0.001);

    const draw = () => {
      const ctx = canvas.getContext('2d');
      const W = canvas.width, H = canvas.height;
      ctx.fillStyle = '#0f1322';
      ctx.fillRect(0, 0, W, H);
      // subtle axes grid
      const scale = (Math.min(W, H) * 0.72 / span) * zoom;
      const cosY = Math.cos(yaw), sinY = Math.sin(yaw);
      const cosP = Math.cos(pitch), sinP = Math.sin(pitch);
      const project = (x, y, z) => {
        const dx = x - cx, dy = y - cy, dz = z - cz;
        const x1 = dx * cosY - dz * sinY;
        const z1 = dx * sinY + dz * cosY;
        const y2 = dy * cosP - z1 * sinP;
        const z2 = dy * sinP + z1 * cosP;
        const persp = 1 / (1 + Math.max(-0.6, z2 / (span * 3.5)));
        return [W / 2 + x1 * scale * persp, H / 2 - y2 * scale * persp];
      };
      ctx.strokeStyle = '#7dd3fc';
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      for (const s of segs) {
        const [x1, y1] = project(s[0], s[1], s[2]);
        const [x2, y2] = project(s[3], s[4], s[5]);
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
      }
      ctx.stroke();
    };
    canvas.onpointerdown = e => { dragging = true; lastX = e.clientX; lastY = e.clientY; canvas.setPointerCapture(e.pointerId); };
    canvas.onpointermove = e => {
      if (!dragging) return;
      yaw += (e.clientX - lastX) * 0.01;
      pitch = Math.max(-1.45, Math.min(1.45, pitch + (e.clientY - lastY) * 0.01));
      lastX = e.clientX; lastY = e.clientY;
      draw();
    };
    canvas.onpointerup = () => { dragging = false; };
    canvas.onwheel = e => {
      e.preventDefault();
      zoom = Math.max(0.25, Math.min(6, zoom * (e.deltaY < 0 ? 1.12 : 0.9)));
      draw();
    };
    const zoomIn = document.createElement('button');
    zoomIn.type = 'button'; zoomIn.className = 'subtle storage-mini-btn'; zoomIn.textContent = 'ซูมเข้า +';
    zoomIn.onclick = () => { zoom = Math.min(6, zoom * 1.2); draw(); };
    const zoomOut = document.createElement('button');
    zoomOut.type = 'button'; zoomOut.className = 'subtle storage-mini-btn'; zoomOut.textContent = 'ซูมออก −';
    zoomOut.onclick = () => { zoom = Math.max(0.25, zoom * 0.8); draw(); };
    const resetBtn = document.createElement('button');
    resetBtn.type = 'button'; resetBtn.className = 'quiet storage-mini-btn'; resetBtn.textContent = 'รีเซ็ตมุมกล้อง';
    resetBtn.onclick = () => { yaw = 0.6; pitch = 0.45; zoom = 1.0; draw(); };
    bar.append(zoomIn, zoomOut, resetBtn);
    wrap.append(canvas, bar, stats);
    draw();
  } else {
    wrap.append(stats);
  }
  if (data.summary) {
    const pre = document.createElement('pre');
    pre.className = 'side-code-pre';
    pre.textContent = data.summary;
    wrap.appendChild(pre);
  }
  container.appendChild(wrap);
}

async function previewInSideWindow(payload) {
  setSideWindow(true, 'viewer');
  const body = $('side-viewer-body');
  const hdr = $('side-viewer-header');
  if (!body) return;
  lastSidePreview = null;
  if ($('side-open-vscode')) $('side-open-vscode').disabled = true;
  body.replaceChildren();
  const loading = document.createElement('p');
  loading.className = 'device-note';
  loading.textContent = 'กำลังโหลดตัวแสดงผล…';
  body.appendChild(loading);
  try {
    const data = await api('preview-file', payload);
    lastSidePreview = {
      ...data,
      workspace: payload.workspace || $('workspace')?.value?.trim() || '',
    };
    if ($('side-open-vscode')) {
      $('side-open-vscode').disabled = !Boolean(data.openable_in_vscode && (data.workspace_path || data.attachment));
    }
    body.replaceChildren();
    if (hdr) {
      hdr.hidden = false;
      $('side-viewer-title').textContent = data.title || data.name || data.url || 'Preview';
      $('side-viewer-meta').textContent = [data.kind?.toUpperCase(), data.format, data.duration, data.size_bytes ? formatBytesShort(data.size_bytes) : ''].filter(Boolean).join(' · ');
    }

    if (data.kind === 'image' || data.kind === 'video' || data.kind === 'audio' || data.kind === 'pdf') {
      const raw = await api('file/' + encodeURIComponent(data.file));
      const blobUrl = URL.createObjectURL(new Blob([raw], {type: data.mime || (data.kind === 'pdf' ? 'application/pdf' : 'application/octet-stream')}));
      objectUrls.add(blobUrl);

      if (data.kind === 'image') {
        const img = document.createElement('img');
        img.src = blobUrl;
        img.alt = data.name || 'Image preview';
        body.appendChild(img);
      } else if (data.kind === 'video') {
        const vid = document.createElement('video');
        vid.src = blobUrl;
        vid.controls = true;
        body.appendChild(vid);
      } else if (data.kind === 'audio') {
        const aud = document.createElement('audio');
        aud.src = blobUrl;
        aud.controls = true;
        body.appendChild(aud);
      } else if (data.kind === 'pdf') {
        const frame = document.createElement('iframe');
        frame.className = 'side-pdf-frame';
        frame.src = blobUrl;
        frame.title = data.name || 'PDF preview';
        body.appendChild(frame);
        if (data.markdown) {
          const det = document.createElement('details');
          det.className = 'vps-catalog';
          const sum = document.createElement('summary');
          sum.textContent = `ดูข้อความที่อ่านจาก PDF / OCR (${data.pages || 1} หน้า)`;
          const pre = document.createElement('pre');
          pre.className = 'side-code-pre';
          pre.textContent = data.markdown;
          det.append(sum, pre);
          body.appendChild(det);
        }
      }
      return;
    }

    if (data.kind === 'web') {
      const card = document.createElement('div');
      card.className = 'side-doc-card';
      const u = document.createElement('small');
      u.className = 'hardware-detail';
      u.textContent = `${data.url} (HTTP ${data.status})`;
      const pre = document.createElement('pre');
      pre.className = 'browser-content';
      pre.textContent = data.content || '(ไม่พบข้อความบนหน้าเว็บ)';
      card.append(u, pre);
      body.appendChild(card);
      if (Array.isArray(data.links) && data.links.length) {
        const linksBox = document.createElement('div');
        linksBox.className = 'browser-links';
        for (const link of data.links.slice(0, 15)) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'subtle storage-mini-btn';
          b.textContent = (link.text || link.href || '').slice(0, 42);
          b.title = link.href || '';
          b.onclick = () => { void previewInSideWindow({url: link.href}); };
          linksBox.appendChild(b);
        }
        body.appendChild(linksBox);
      }
      return;
    }

    if (data.kind === 'word') {
      const card = document.createElement('div');
      card.className = 'side-doc-card';
      for (const p of (data.paragraphs || [])) {
        const para = document.createElement('p');
        para.textContent = p;
        para.style.margin = '0 0 8px';
        card.appendChild(para);
      }
      if (!card.childElementCount) card.textContent = data.text || '(เอกสารว่าง)';
      body.appendChild(card);
      return;
    }

    if (data.kind === 'spreadsheet') {
      for (const sheet of (data.sheets || [])) {
        const h = document.createElement('strong');
        h.textContent = sheet.name || 'Sheet';
        const wrap = document.createElement('div');
        wrap.className = 'side-table-wrap';
        const tbl = document.createElement('table');
        tbl.className = 'side-table';
        for (const row of (sheet.rows || [])) {
          const tr = document.createElement('tr');
          for (const cell of row) {
            const td = document.createElement('td');
            td.textContent = String(cell ?? '');
            tr.appendChild(td);
          }
          tbl.appendChild(tr);
        }
        wrap.appendChild(tbl);
        body.append(h, wrap);
      }
      return;
    }

    if (data.kind === 'slides') {
      for (const slide of (data.slides || [])) {
        const card = document.createElement('div');
        card.className = 'side-slide-card';
        const h = document.createElement('h4');
        h.textContent = `Slide ${slide.index}`;
        card.appendChild(h);
        for (const line of (slide.lines || [])) {
          const p = document.createElement('p');
          p.style.margin = '0 0 4px';
          p.textContent = line;
          card.appendChild(p);
        }
        body.appendChild(card);
      }
      return;
    }

    if (data.kind === 'cad3d') {
      renderCad3dCanvas(body, data);
      return;
    }

    const pre = document.createElement('pre');
    pre.className = 'side-code-pre';
    pre.textContent = data.text || '';
    body.appendChild(pre);
  } catch (error) {
    body.replaceChildren();
    const err = document.createElement('p');
    err.className = 'device-note';
    err.textContent = 'เปิดแสดงผลไม่สำเร็จ: ' + error.message;
    body.appendChild(err);
  }
}

if ($('side-open-file')) {
  $('side-open-file').onchange = handle(async event => {
    const f = event.target.files?.[0];
    if (!f) return;
    const uploaded = await upload(f);
    await previewInSideWindow({attachment: uploaded, name: f.name});
    event.target.value = '';
  });
}
if ($('side-open-go')) {
  $('side-open-go').onclick = handle(async () => {
    const val = ($('side-open-url')?.value || '').trim();
    if (!val) return;
    if (/^https?:\/\//i.test(val)) {
      await previewInSideWindow({url: val});
    } else {
      const ws = $('workspace')?.value?.trim() || '';
      await previewInSideWindow({workspace: ws, path: val});
    }
  });
}
if ($('side-open-vscode')) {
  $('side-open-vscode').onclick = handle(async () => {
    const req = {};
    const typedPath = ($('side-open-url')?.value || '').trim();
    if (lastSidePreview?.workspace && lastSidePreview?.workspace_path) {
      req.workspace = lastSidePreview.workspace;
      req.path = lastSidePreview.workspace_path;
    } else if (lastSidePreview?.attachment) {
      req.attachment = lastSidePreview.attachment;
    } else if (typedPath && !/^https?:\/\//i.test(typedPath)) {
      req.workspace = $('workspace')?.value?.trim() || '';
      req.path = typedPath;
    } else {
      throw new Error('เปิดไฟล์ในตัวแสดงผลหรือพิมพ์พาธไฟล์ Workspace ก่อน');
    }
    const res = await api('open-vscode', req);
    status(`เปิด ${res.target} ใน VS Code แล้ว`);
  });
}
if ($('side-open-ws-vscode')) {
  $('side-open-ws-vscode').onclick = handle(async () => {
    const ws = $('workspace')?.value?.trim() || '';
    if (!ws) throw new Error('ระบุโฟลเดอร์ Workspace ในหน้าตั้งค่า/แชตก่อน');
    const res = await api('open-vscode', {workspace: ws});
    status(`เปิดโฟลเดอร์ ${res.target} ใน VS Code แล้ว`);
  });
}

// === Interactive OS Terminal Emulator, OS Browser Tab, VS Code & Snapshot Capture ===
function cleanTerminalText(text) {
  return String(text || '')
    .replace(/\x1b\][^\x07]*(?:\x07|\x1b\\)/g, '')
    .replace(/\x1b\[[0-9;?]*[ -/]*[@-~]/g, '')
    .replace(/\r\n/g, '\n')
    .replace(/\r/g, '\n');
}

function appendTerminalOutput(chunk, replace = false) {
  const out = $('side-term-out');
  if (!out) return;
  const cleaned = cleanTerminalText(chunk);
  if (replace) {
    out.textContent = cleaned;
  } else if (cleaned) {
    let next = (out.textContent || '') + cleaned;
    if (next.length > 60000) next = next.slice(-60000);
    out.textContent = next;
  }
  out.scrollTop = out.scrollHeight;
}

function populateOsBrowserSelect(selectEl, browsers) {
  if (!selectEl || !Array.isArray(browsers)) return;
  const prev = selectEl.value;
  selectEl.replaceChildren();
  for (const br of browsers) {
    if (!br.available && br.id !== 'default') continue;
    selectEl.add(new Option(br.label || br.id, br.id));
  }
  if (!selectEl.options.length) selectEl.add(new Option('System Default Browser', 'default'));
  if (prev && Array.from(selectEl.options).some(o => o.value === prev)) selectEl.value = prev;
}

function applyTerminalPermissions(perms) {
  if (!perms) return;
  cachedTerminalEnabled = perms.enabled === true;
  if ($('term-perm-enabled')) $('term-perm-enabled').checked = perms.enabled === true;
  if ($('term-perm-compilers')) $('term-perm-compilers').checked = perms.allow_compilers !== false;
  if ($('term-default-shell') && perms.default_shell) $('term-default-shell').value = perms.default_shell;
  if ($('side-term-shell') && perms.default_shell && Array.from($('side-term-shell').options).some(o => o.value === perms.default_shell)) {
    $('side-term-shell').value = perms.default_shell;
  }
}

async function loadTerminalStatus() {
  if (!token) return;
  try {
    const data = await api('terminal-status');
    applyTerminalPermissions(data.permissions);

    const shellSel = $('side-term-shell');
    if (shellSel && data.os_shells && Array.isArray(data.os_shells.shells)) {
      const prev = shellSel.value || data.permissions?.default_shell || 'auto';
      shellSel.replaceChildren();
      shellSel.add(new Option(`Auto OS Shell (${data.os_shells.os || 'host'})`, 'auto'));
      for (const sh of data.os_shells.shells) {
        if (!sh.available) continue;
        shellSel.add(new Option(`✓ ${sh.label}`, sh.id));
      }
      if (prev && Array.from(shellSel.options).some(o => o.value === prev)) shellSel.value = prev;
    }

    if ($('side-vscode-badge')) {
      const vsc = data.vscode || {};
      $('side-vscode-badge').textContent = vsc.available
        ? `VS Code: ✓ พร้อม (${vsc.extensions_count || 0} extensions)`
        : 'VS Code: ไม่พบคำสั่ง code ใน PATH';
    }

    populateOsBrowserSelect($('side-os-browser-select'), data.browsers);
    populateOsBrowserSelect($('main-os-browser-select'), data.browsers);

    const badges = $('term-toolchains-badges');
    if (badges && Array.isArray(data.toolchains)) {
      badges.replaceChildren();
      for (const tc of data.toolchains) {
        const sp = document.createElement('span');
        sp.className = 'skill-badge' + (tc.available ? ' ai' : '');
        sp.textContent = (tc.available ? '✓ ' : '· ') + tc.label;
        sp.title = tc.binary || 'ยังไม่พบใน PATH';
        badges.appendChild(sp);
      }
    }
    const sel = $('side-comp-lang');
    if (sel && Array.isArray(data.toolchains)) {
      const prev = sel.value;
      sel.replaceChildren();
      for (const tc of data.toolchains) {
        sel.add(new Option((tc.available ? '✓ ' : '✗ ') + tc.label, tc.id));
      }
      if (prev && Array.from(sel.options).some(o => o.value === prev)) sel.value = prev;
    }
  } catch { /* ignore */ }
}

async function pollTerminalSession() {
  if (!termSessionId || !sideOpen || sideTab !== 'terminal') return;
  try {
    const res = await api('terminal-session/poll?id=' + encodeURIComponent(termSessionId) + '&since=' + encodeURIComponent(String(termSinceSeq)));
    if (Array.isArray(res.chunks) && res.chunks.length) {
      let combined = '';
      for (const c of res.chunks) {
        combined += c.text || '';
        if (typeof c.seq === 'number' && c.seq > termSinceSeq) termSinceSeq = c.seq;
      }
      if (combined) appendTerminalOutput(combined, false);
    }
    if (typeof res.next_seq === 'number' && res.next_seq > termSinceSeq) termSinceSeq = res.next_seq;
    if ($('side-term-status')) {
      $('side-term-status').textContent = res.alive
        ? `🟢 ${res.shell} · ${res.cwd}`
        : `⚪ ${res.shell} ปิดแล้ว (exit ${res.exit_code ?? 0})`;
    }
    if (!res.alive) stopTermPolling();
  } catch {
    stopTermPolling();
  }
}

async function ensureTerminalSession(forceRestart = false) {
  if (termStarting) return null;
  if (!forceRestart && termSessionId) {
    if (!termPollTimer && sideOpen && sideTab === 'terminal') {
      termPollTimer = setInterval(() => { void pollTerminalSession(); }, 250);
    }
    void pollTerminalSession();
    return termSessionId;
  }
  termStarting = true;
  try {
    if (forceRestart && termSessionId) {
      try { await api('terminal-session/close', {session_id: termSessionId}); } catch { /* ignore */ }
      termSessionId = '';
      stopTermPolling();
    }
    if (!cachedTerminalEnabled) {
      if ($('side-term-status')) $('side-term-status').textContent = '🔒 เปิดสิทธิ์ Terminal ในหน้าตั้งค่าก่อนใช้งาน';
      appendTerminalOutput('⚠ ยังไม่ได้เปิดสิทธิ์รัน Terminal / PowerShell\nไปที่ ตั้งค่า → Terminal & Command Permissions แล้วติ๊กเปิดสิทธิ์ก่อนเริ่มใช้งาน\n', true);
      return null;
    }
    const res = await api('terminal-session/start', {
      shell: $('side-term-shell')?.value || 'auto',
      target: $('side-term-target')?.value || 'vps',
      workspace: $('workspace')?.value?.trim() || '',
    });
    termSessionId = res.session_id;
    termSinceSeq = 0;
    const modeTag = res.target === 'vps' ? `PASADHI VPS (${res.vps_mode || 'native'})` : 'OS Terminal';
    appendTerminalOutput(`[${modeTag}: ${res.shell} @ ${res.cwd}]\n`, true);
    if ($('side-term-prompt-label')) $('side-term-prompt-label').textContent = res.prompt || '>';
    if ($('side-term-status')) $('side-term-status').textContent = `🟢 ${modeTag} · ${res.shell} · ${res.cwd}`;
    stopTermPolling();
    termPollTimer = setInterval(() => { void pollTerminalSession(); }, 250);
    setTimeout(() => { void pollTerminalSession(); }, 80);
    return termSessionId;
  } catch (err) {
    if ($('side-term-status')) $('side-term-status').textContent = '⚠ ' + err.message;
    appendTerminalOutput('⚠ เปิด Terminal ไม่สำเร็จ: ' + err.message + '\n', true);
    return null;
  } finally {
    termStarting = false;
  }
}

async function sendInteractiveTerminalCommand(commandText) {
  const cmd = String(commandText || '');
  if (!cmd.trim()) return;
  termHistory.unshift(cmd);
  if (termHistory.length > 80) termHistory.pop();
  termHistIdx = -1;
  const sid = await ensureTerminalSession(false);
  if (!sid) throw new Error('ยังไม่ได้เชื่อมต่อ OS Terminal (เปิดสิทธิ์ Terminal ในหน้าตั้งค่าก่อน)');
  const promptPrefix = $('side-term-prompt-label')?.textContent || '>';
  appendTerminalOutput(`\n${promptPrefix} ${cmd}\n`, false);
  try {
    await api('terminal-session/input', {session_id: sid, command: cmd});
  } catch (err) {
    appendTerminalOutput(`\n⚠ ${err.message}\n`, false);
    if (/ไม่พบ Session|ปิดทำงานแล้ว/i.test(err.message)) {
      termSessionId = '';
    }
    throw err;
  }
  setTimeout(() => { void pollTerminalSession(); }, 70);
  setTimeout(() => { void pollTerminalSession(); }, 220);
  setTimeout(() => { void pollTerminalSession(); }, 550);
}

async function saveTerminalPermissions() {
  const saved = await api('terminal-permissions', {
    enabled: Boolean($('term-perm-enabled')?.checked),
    allow_compilers: Boolean($('term-perm-compilers')?.checked),
    default_shell: $('term-default-shell')?.value || 'auto',
  });
  applyTerminalPermissions(saved.permissions);
  if ($('term-perm-status')) {
    $('term-perm-status').textContent = saved.permissions.enabled
      ? 'เปิดสิทธิ์รัน Terminal / PowerShell / Compiler แล้ว (บันทึก Audit Log เข้ารหัสทุกคำสั่ง)'
      : 'ปิดสิทธิ์รัน Terminal และ Compiler แล้ว';
  }
  status($('term-perm-status')?.textContent || 'บันทึกสิทธิ์ Terminal แล้ว');
}
if ($('term-perm-enabled')) $('term-perm-enabled').onchange = handle(saveTerminalPermissions);
if ($('term-perm-compilers')) $('term-perm-compilers').onchange = handle(saveTerminalPermissions);
if ($('term-default-shell')) $('term-default-shell').onchange = handle(saveTerminalPermissions);
if ($('open-side-terminal')) $('open-side-terminal').onclick = () => setSideWindow(true, 'terminal');

if ($('side-term-shell')) {
  $('side-term-shell').onchange = handle(async () => {
    if (sideOpen && sideTab === 'terminal') await ensureTerminalSession(true);
  });
}
if ($('side-term-target')) {
  $('side-term-target').onchange = handle(async () => {
    if (sideOpen && sideTab === 'terminal') await ensureTerminalSession(true);
  });
}
if ($('side-term-restart')) $('side-term-restart').onclick = handle(() => ensureTerminalSession(true));
if ($('side-term-clear')) {
  $('side-term-clear').onclick = () => {
    if ($('side-term-out')) $('side-term-out').textContent = '';
  };
}
if ($('side-term-stop')) {
  $('side-term-stop').onclick = handle(async () => {
    if (termSessionId) {
      await api('terminal-session/close', {session_id: termSessionId});
      termSessionId = '';
    }
    stopTermPolling();
    if ($('side-term-status')) $('side-term-status').textContent = '⏹ หยุด Session แล้ว';
    appendTerminalOutput('\n[Session ปิดแล้ว — กด "▶ เริ่มใหม่" เพื่อเปิด Terminal อีกครั้ง]\n', false);
  });
}
if ($('side-term-native')) {
  $('side-term-native').onclick = handle(async () => {
    const res = await api('terminal-open-native', {
      shell: $('side-term-shell')?.value || 'auto',
      target: $('side-term-target')?.value || 'vps',
      workspace: $('workspace')?.value?.trim() || '',
    });
    status(`เปิดหน้าต่าง ${res.terminal || res.shell} ของ OS แล้ว`);
  });
}
if ($('side-term-out')) {
  $('side-term-out').onclick = () => { $('side-term-cmd')?.focus(); };
}
if ($('side-term-cmd')) {
  $('side-term-cmd').onkeydown = handle(async event => {
    const el = $('side-term-cmd');
    if (event.key === 'Enter') {
      event.preventDefault();
      const val = el.value;
      el.value = '';
      await sendInteractiveTerminalCommand(val);
    } else if (event.key === 'ArrowUp') {
      if (!termHistory.length) return;
      event.preventDefault();
      termHistIdx = Math.min(termHistory.length - 1, termHistIdx + 1);
      el.value = termHistory[termHistIdx] || '';
    } else if (event.key === 'ArrowDown') {
      event.preventDefault();
      termHistIdx = Math.max(-1, termHistIdx - 1);
      el.value = termHistIdx >= 0 ? (termHistory[termHistIdx] || '') : '';
    } else if (event.ctrlKey && event.key.toLowerCase() === 'l') {
      event.preventDefault();
      if ($('side-term-out')) $('side-term-out').textContent = '';
    }
  });
}
if ($('side-term-run')) {
  $('side-term-run').onclick = handle(async () => {
    const el = $('side-term-cmd');
    const command = (el?.value || '');
    if (!command.trim()) return;
    if (el) el.value = '';
    await sendInteractiveTerminalCommand(command);
  });
}

async function loadSideBrowserUrl(rawUrl) {
  const url = String(rawUrl || '').trim();
  if (!url) throw new Error('ระบุ URL ที่ต้องการเปิด');
  sideBrowserCurrentUrl = url;
  if ($('side-browser-url')) $('side-browser-url').value = url;
  const body = $('side-browser-body');
  if (!body) return;
  const mode = $('side-browser-mode')?.value || 'safe';
  if (mode === 'frame') {
    let parsed;
    try {
      parsed = new URL(url);
    } catch {
      throw new Error('รูปแบบ URL ไม่ถูกต้อง (ต้องขึ้นต้นด้วย http:// หรือ https://)');
    }
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
      throw new Error('รองรับเฉพาะ http:// และ https://');
    }
    body.replaceChildren();
    const note = document.createElement('small');
    note.className = 'hardware-detail';
    note.textContent = 'Live Frame: หากเว็บปลายทางบล็อก iframe ให้สลับเป็น Safe Reader หรือกด “🌐 เปิดใน OS Browser”';
    const frame = document.createElement('iframe');
    frame.className = 'side-browser-frame';
    frame.setAttribute('sandbox', 'allow-scripts allow-forms allow-popups');
    frame.setAttribute('referrerpolicy', 'no-referrer');
    frame.src = parsed.href;
    frame.title = parsed.href;
    body.append(note, frame);
    if ($('side-browser-status')) $('side-browser-status').textContent = `Live Frame · ${parsed.href}`;
    return;
  }

  if ($('side-browser-status')) $('side-browser-status').textContent = `กำลังโหลด ${url} …`;
  const page = await api('browser-fetch', {url});
  sideBrowserCurrentUrl = page.url || url;
  if ($('side-browser-url')) $('side-browser-url').value = sideBrowserCurrentUrl;
  if ($('side-browser-status')) {
    $('side-browser-status').textContent = `${page.is_local ? 'Local / LAN' : 'Internet'} · HTTP ${page.status ?? 200}`;
  }
  body.replaceChildren();
  const card = document.createElement('div');
  card.className = 'side-doc-card';
  const titleEl = document.createElement('strong');
  titleEl.textContent = page.title || page.url || url;
  const uEl = document.createElement('small');
  uEl.className = 'hardware-detail';
  uEl.style.display = 'block';
  uEl.textContent = `${page.url || url} (HTTP ${page.status ?? 200})`;
  const pre = document.createElement('pre');
  pre.className = 'browser-content';
  pre.textContent = page.content || '(ไม่มีข้อความบนหน้าเว็บ)';
  card.append(titleEl, uEl, pre);
  body.appendChild(card);
  if (Array.isArray(page.links) && page.links.length) {
    const linksBox = document.createElement('div');
    linksBox.className = 'browser-links';
    for (const item of page.links.slice(0, 18)) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'subtle storage-mini-btn';
      btn.textContent = (item.text || item.url || '').slice(0, 44);
      btn.title = item.url || '';
      btn.onclick = handle(() => loadSideBrowserUrl(item.url));
      linksBox.appendChild(btn);
    }
    body.appendChild(linksBox);
  }
}

if ($('side-browser-go')) {
  $('side-browser-go').onclick = handle(() => loadSideBrowserUrl($('side-browser-url')?.value || ''));
}
if ($('side-browser-url')) {
  $('side-browser-url').onkeydown = handle(async event => {
    if (event.key === 'Enter') {
      event.preventDefault();
      await loadSideBrowserUrl($('side-browser-url').value);
    }
  });
}
if ($('side-browser-mode')) {
  $('side-browser-mode').onchange = handle(async () => {
    const target = ($('side-browser-url')?.value || sideBrowserCurrentUrl || '').trim();
    if (target) await loadSideBrowserUrl(target);
  });
}
if ($('side-browser-os-open')) {
  $('side-browser-os-open').onclick = handle(async () => {
    const raw = ($('side-browser-url')?.value || sideBrowserCurrentUrl || '').trim();
    if (!raw) throw new Error('พิมพ์ URL ที่ต้องการเปิดใน OS Browser ก่อน');
    const res = await api('open-os-browser', {
      url: raw,
      browser: $('side-os-browser-select')?.value || 'default',
    });
    status(`เปิด ${res.url} ใน ${res.label || 'OS Browser'} แล้ว`);
  });
}

function wrapCanvasTextLines(ctx, text, maxWidth) {
  const lines = [];
  for (const para of String(text || '').split(/\r?\n/)) {
    if (!para) { lines.push(''); continue; }
    let line = '';
    for (const ch of para) {
      const probe = line + ch;
      if (ctx.measureText(probe).width > maxWidth && line) {
        lines.push(line);
        line = ch;
      } else {
        line = probe;
      }
    }
    if (line) lines.push(line);
    if (lines.length >= 48) break;
  }
  return lines;
}

async function renderSidePaneSnapshotFile() {
  const ts = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  const fileName = `side-${sideTab}-${ts}.png`;

  if (sideTab === 'viewer') {
    const viewerBody = $('side-viewer-body');
    const cadCanvas = viewerBody?.querySelector('canvas.cad-canvas');
    if (cadCanvas) {
      const blob = await new Promise(res => cadCanvas.toBlob(res, 'image/png'));
      if (blob) return new File([blob], fileName, {type: 'image/png'});
    }
    const imgEl = viewerBody?.querySelector('img');
    if (imgEl && imgEl.naturalWidth > 0) {
      const c = document.createElement('canvas');
      c.width = imgEl.naturalWidth;
      c.height = imgEl.naturalHeight;
      c.getContext('2d').drawImage(imgEl, 0, 0);
      const blob = await new Promise(res => c.toBlob(res, 'image/png'));
      if (blob) return new File([blob], fileName, {type: 'image/png'});
    }
    const vidEl = viewerBody?.querySelector('video');
    if (vidEl && vidEl.videoWidth > 0 && vidEl.readyState >= 2) {
      const c = document.createElement('canvas');
      c.width = vidEl.videoWidth;
      c.height = vidEl.videoHeight;
      c.getContext('2d').drawImage(vidEl, 0, 0);
      const blob = await new Promise(res => c.toBlob(res, 'image/png'));
      if (blob) return new File([blob], fileName, {type: 'image/png'});
    }
  }

  const c = document.createElement('canvas');
  c.width = 1160;
  c.height = 720;
  const ctx = c.getContext('2d');
  const isTerm = sideTab === 'terminal';
  ctx.fillStyle = isTerm ? '#0c0f1c' : '#faf8fe';
  ctx.fillRect(0, 0, c.width, c.height);

  // Header strip
  ctx.fillStyle = isTerm ? '#181e36' : '#5a389e';
  ctx.fillRect(0, 0, c.width, 52);
  ctx.fillStyle = '#ffffff';
  ctx.font = 'bold 20px "Segoe UI", system-ui, sans-serif';
  let headerTitle = 'PASADHI Side Window';
  let bodyText = '';
  if (sideTab === 'terminal') {
    headerTitle = `Terminal · ${$('side-term-status')?.textContent || 'OS Shell'}`;
    bodyText = ($('side-term-out')?.textContent || '').slice(-4200);
  } else if (sideTab === 'browser') {
    headerTitle = `Browser · ${$('side-browser-url')?.value || sideBrowserCurrentUrl || 'Preview'}`;
    bodyText = ($('side-browser-body')?.innerText || '').slice(0, 4200);
  } else {
    headerTitle = `Viewer · ${$('side-viewer-title')?.textContent || 'Document / File Preview'}`;
    const meta = $('side-viewer-meta')?.textContent || '';
    const txt = ($('side-viewer-body')?.innerText || '').slice(0, 4000);
    bodyText = (meta ? meta + '\n\n' : '') + txt;
  }
  ctx.fillText(headerTitle.slice(0, 95), 24, 33);

  ctx.fillStyle = isTerm ? '#dbe7ff' : '#1d1830';
  ctx.font = isTerm ? '15px Consolas, "Cascadia Code", monospace' : '16px "Segoe UI", system-ui, sans-serif';
  const lines = wrapCanvasTextLines(ctx, bodyText || '(Empty)', c.width - 48);
  let y = 84;
  for (const ln of lines.slice(0, 29)) {
    ctx.fillText(ln, 24, y);
    y += 22;
  }

  const blob = await new Promise(res => c.toBlob(res, 'image/png'));
  if (!blob) throw new Error('สร้างภาพ Snapshot ไม่สำเร็จ');
  return new File([blob], fileName, {type: 'image/png'});
}

if ($('side-capture-chat')) {
  $('side-capture-chat').onclick = handle(async () => {
    const file = await renderSidePaneSnapshotFile();
    await addMultiFiles([file]);
    $('prompt')?.focus();
    status(`📸 Capture Side Window (${file.name}) ส่งเข้าช่องแชตแล้ว`);
  });
}
if ($('side-comp-run')) {
  $('side-comp-run').onclick = handle(async () => {
    const language = $('side-comp-lang')?.value || 'python';
    const code = $('side-comp-code')?.value || '';
    const file_path = ($('side-comp-file')?.value || '').trim();
    $('side-comp-out').textContent = `กำลังคอมไพล์และรัน (${language})…`;
    const res = await api('compiler-run', {
      language,
      code,
      file_path,
      workspace: $('workspace')?.value?.trim() || '',
    });
    $('side-comp-out').textContent = `[${res.language} · ${res.stage || 'run'} · exit ${res.exit_code} · ${res.duration_ms} ms]\n${res.stdout || ''}${res.stderr ? '\n--- STDERR ---\n' + res.stderr : ''}`;
    status(`คอมไพล์/รัน ${res.language} เสร็จแล้ว (exit ${res.exit_code})`);
  });
}

// === Admin Governance & Default Skills Override + Encrypted Activity Audit Log ===
function applyAdminStatus(adm) {
  if (!adm) return;
  cachedAdminStatus = adm;
  const badge = $('admin-badge');
  if (badge) {
    badge.className = 'dash-pill' + (adm.unlocked ? '' : ' paused');
    badge.textContent = adm.unlocked
      ? `Admin: ปลดล็อกแล้ว (${Math.ceil((adm.remaining_sec || 0) / 60)} นาที)`
      : (adm.configured ? 'Admin: ล็อกอยู่' : 'Admin: ยังไม่ได้ตั้งรหัสผ่าน');
  }
  if ($('admin-lock-btn')) $('admin-lock-btn').hidden = !adm.unlocked;
  renderDefaultSkillsAdmin(cachedSkills);
}

function renderDefaultSkillsAdmin(items = []) {
  const box = $('default-skills-admin-list');
  if (!box) return;
  box.replaceChildren();
  const defaults = (items || []).filter(s => s.is_default);
  for (const sk of defaults) {
    const row = document.createElement('div');
    row.className = 'default-skill-row';
    const info = document.createElement('div');
    info.className = 'skill-info';
    const head = document.createElement('div');
    head.className = 'skill-head';
    const title = document.createElement('strong');
    title.textContent = sk.name;
    const badge = document.createElement('span');
    badge.className = 'skill-badge' + (sk.mandatory ? ' ai' : '');
    badge.textContent = sk.mandatory ? 'บังคับ (CVE/PDPA/Encryption/Law)' : 'Default (Host)';
    head.append(title, badge);
    const desc = document.createElement('small');
    desc.className = 'hardware-detail';
    desc.textContent = sk.description || sk.slug;
    info.append(head, desc);

    const toggleWrap = document.createElement('label');
    toggleWrap.className = 'check';
    const cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.checked = sk.enabled !== false;
    cb.disabled = !cachedAdminStatus.unlocked && cb.checked;
    cb.title = cachedAdminStatus.unlocked ? 'Admin สามารถเปิด/ปิด Default Skill นี้ได้' : 'ปลดล็อกสิทธิ์ Admin ด้านบนเพื่อปิด Default Skill';
    cb.onchange = handle(async () => {
      try {
        const res = await api('default-skill-toggle', {slug: sk.slug, enabled: cb.checked});
        if (res.admin) applyAdminStatus(res.admin);
        if (Array.isArray(res.skills)) {
          renderSkills(res.skills);
          renderDefaultSkillsAdmin(res.skills);
        }
        status(`${cb.checked ? 'เปิด' : 'ปิด'} Default Skill "${sk.name}" แล้ว`);
        void loadAuditLogs();
      } catch (error) {
        cb.checked = !cb.checked;
        throw error;
      }
    });
    const lbl = document.createElement('span');
    lbl.textContent = cb.checked ? 'เปิด' : 'ปิด';
    toggleWrap.append(cb, lbl);
    row.append(info, toggleWrap);
    box.appendChild(row);
  }
}

if ($('admin-unlock-btn')) {
  $('admin-unlock-btn').onclick = handle(async () => {
    const pass = $('admin-passphrase')?.value || '';
    const adm = await api('admin-auth', {action: 'unlock', passphrase: pass});
    $('admin-passphrase').value = '';
    applyAdminStatus(adm);
    $('admin-auth-status').textContent = 'ปลดล็อกสิทธิ์ Admin สำเร็จ (15 นาที) — สามารถเปิด/ปิด Default Skill ด้านล่างได้แล้ว';
    void loadAuditLogs();
  });
}
if ($('admin-set-btn')) {
  $('admin-set-btn').onclick = handle(async () => {
    const pass = $('admin-passphrase')?.value || '';
    const current = cachedAdminStatus.configured ? (window.prompt('กรอกรหัสผ่าน Admin เดิมเพื่อยืนยันการเปลี่ยนรหัส:') || '') : '';
    const adm = await api('admin-auth', {action: 'set', passphrase: pass, current_passphrase: current});
    $('admin-passphrase').value = '';
    applyAdminStatus(adm);
    $('admin-auth-status').textContent = 'ตั้งรหัสผ่าน Admin (PBKDF2-HMAC-SHA256) และปลดล็อกสิทธิ์แล้ว';
    void loadAuditLogs();
  });
}
if ($('admin-lock-btn')) {
  $('admin-lock-btn').onclick = handle(async () => {
    const adm = await api('admin-auth', {action: 'lock'});
    applyAdminStatus(adm);
    $('admin-auth-status').textContent = 'ล็อกสิทธิ์ Admin แล้ว (Default Skills ทั้งหมดถูกป้องกัน)';
    void loadAuditLogs();
  });
}

async function loadAuditLogs() {
  if (!token || !$('audit-logs-list')) return;
  try {
    const cat = encodeURIComponent($('audit-category-filter')?.value || '');
    const q = encodeURIComponent(($('audit-search')?.value || '').trim());
    const data = await api(`audit-logs?limit=120&category=${cat}&q=${q}`);
    if ($('audit-suite-info')) {
      $('audit-suite-info').textContent = `การเข้ารหัส: ${data.suite} · รวม ${data.total_entries} รายการ` + (data.pqc_fp ? ` · PQC: ${data.pqc_fp}` : '');
    }
    if ($('audit-chain-badge')) {
      $('audit-chain-badge').className = 'dash-pill' + (data.chain_verified ? '' : ' paused');
      $('audit-chain-badge').textContent = data.chain_verified ? '✓ Chain Verified' : '⚠ ตรวจพบการแก้ไขไฟล์ Log!';
    }
    const box = $('audit-logs-list');
    box.replaceChildren();
    if (!data.entries?.length) {
      const p = document.createElement('p');
      p.className = 'device-note';
      p.textContent = 'ยังไม่มีบันทึกกิจกรรมที่ตรงเงื่อนไข';
      box.appendChild(p);
      return;
    }
    for (const item of data.entries) {
      const row = document.createElement('div');
      row.className = 'audit-row';
      const head = document.createElement('div');
      head.className = 'audit-row-head';
      const left = document.createElement('strong');
      const dt = new Date((item.ts || 0) * 1000).toLocaleString('th-TH');
      left.textContent = `#${item.seq} · [${item.category}] ${item.action} (${item.status})`;
      const right = document.createElement('code');
      right.textContent = `${dt} · actor=${item.actor} · #${item.entry_hash}`;
      head.append(left, right);
      row.appendChild(head);
      if (item.detail) {
        const det = document.createElement('small');
        det.className = 'hardware-detail';
        det.textContent = item.detail;
        row.appendChild(det);
      }
      box.appendChild(row);
    }
  } catch (error) {
    if ($('audit-suite-info')) $('audit-suite-info').textContent = error.message;
  }
}
if ($('audit-refresh')) $('audit-refresh').onclick = handle(loadAuditLogs);
if ($('audit-category-filter')) $('audit-category-filter').onchange = handle(loadAuditLogs);
if ($('audit-search')) $('audit-search').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); void loadAuditLogs(); } };
