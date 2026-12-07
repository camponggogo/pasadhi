'use strict';

const $ = id => document.getElementById(id);
const botId = decodeURIComponent(location.pathname.replace(/^\/bot\//, '').split('/')[0] || 'bot-octo');
let token = location.hash.slice(1) || sessionStorage.getItem('pasadhi-session') || '';
if (location.hash) {
  sessionStorage.setItem('pasadhi-session', token);
  history.replaceState(null, '', location.pathname + location.search);
}

let botData = null;
let avatarObjData = null;
let avatarBlobUrl = null;
let lastAvatarKey = '';
let lastReplyAt = 0;
let mood = 'idle'; // idle | listening | thinking | speaking
let speakReplies = true;
let mouseX = 0, mouseY = 0;
let objYaw = 0.6, objPitch = 0.4, objDragging = false, lastDragX = 0, lastDragY = 0;
let busy = false;
let recognition = null;
let voiceActive = false;

async function api(path, payload) {
  const opts = {headers: {'X-Pasadhi-Session': token}};
  if (payload !== undefined) {
    opts.method = 'POST';
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(payload);
  }
  const res = await fetch('/api/' + path, opts);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.error || res.statusText);
  }
  return res;
}

function setMood(next) {
  mood = next;
  const dot = $('state-dot');
  if (dot) dot.className = 'state-dot' + (next === 'listening' ? ' listening' : next === 'thinking' ? ' thinking' : '');
}

function speakOut(text) {
  if (!speakReplies || !text || !('speechSynthesis' in window)) return;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(String(text).replace(/[`*_#>]+/g, ' ').slice(0, 600));
    u.lang = /[\u0e00-\u0e7f]/.test(text) ? 'th-TH' : 'en-US';
    u.onstart = () => setMood('speaking');
    u.onend = () => setMood(voiceActive ? 'listening' : 'idle');
    window.speechSynthesis.speak(u);
  } catch { /* ignore */ }
}

async function loadBotProfile() {
  try {
    const res = await api('bot-profile/' + encodeURIComponent(botId));
    const data = await res.json();
    botData = data;
    document.title = data.name + ' · PASADHI Bot';
    const rankPos = data.rank_position ? `#${data.rank_position} · ` : '';
    const scoreVal = Number.isFinite(Number(data.score)) ? Number(data.score) : 0;
    $('bot-name').textContent = `${data.name} (${rankPos}${scoreVal} แต้ม)`;
    const prof = data.profile || {};
    speakReplies = prof.speak_replies !== false;
    $('tts-toggle').textContent = speakReplies ? '🔊' : '🔇';
    const wakes = Array.isArray(prof.wake_words) ? prof.wake_words : [data.name];
    $('wake-hint').textContent = 'คำเรียกชื่อ: ' + wakes.join(' · ') + ' · รายงานเฉพาะหัวหน้าทีม & User';
    const leadLabel = data.team_lead_name ? `หัวหน้าทีม (${data.team_lead_name}) & User` : 'User เท่านั้น';
    $('speech-meta').textContent = 'อิสระ · รายงานเฉพาะ ' + leadLabel;

    if (data.last_reply && data.last_reply_at && data.last_reply_at > lastReplyAt) {
      lastReplyAt = data.last_reply_at;
      $('speech-text').textContent = data.last_reply;
      if (!busy) speakOut(data.last_reply);
    }

    const avatarKey = `${prof.avatar_type || 'octopus'}|${prof.avatar_file || ''}`;
    if (avatarKey !== lastAvatarKey) {
      lastAvatarKey = avatarKey;
      await loadAvatarVisual(prof);
    }
  } catch (err) {
    $('speech-text').textContent = 'เชื่อมต่อ Main App ไม่สำเร็จ: ' + err.message;
  }
}

async function loadAvatarVisual(prof) {
  const canvas = $('mascot-canvas');
  const img = $('mascot-img');
  avatarObjData = null;
  if (avatarBlobUrl) { URL.revokeObjectURL(avatarBlobUrl); avatarBlobUrl = null; }
  if (prof.avatar_type === 'png' || prof.avatar_type === 'gif') {
    const res = await api('bot-avatar/' + encodeURIComponent(botId));
    const blob = await res.blob();
    avatarBlobUrl = URL.createObjectURL(blob);
    img.src = avatarBlobUrl;
    img.hidden = false;
    canvas.hidden = true;
  } else if (prof.avatar_type === 'obj') {
    const res = await api('bot-avatar/' + encodeURIComponent(botId) + '?format=json');
    avatarObjData = await res.json();
    img.hidden = true;
    canvas.hidden = false;
  } else {
    img.hidden = true;
    canvas.hidden = false;
  }
}

async function sendBotCommand(command, source = 'float') {
  const clean = String(command || '').trim();
  if (!clean || busy) return;
  busy = true;
  $('cmd-send').disabled = true;
  setMood('thinking');
  $('speech-text').textContent = `กำลังทำงาน: "${clean}"…`;
  try {
    const res = await api('bot-command', {bot_id: botId, command: clean, source});
    const data = await res.json();
    lastReplyAt = data.timestamp || Math.floor(Date.now() / 1000);
    const leadNote = data.team_lead ? ` (ส่งรายงานถึง ${data.team_lead.name} & User แล้ว)` : ' (ส่งรายงานถึง User แล้ว)';
    $('speech-meta').textContent = 'เสร็จสิ้น' + leadNote;
    $('speech-text').textContent = data.reply || 'ดำเนินการเรียบร้อยแล้วครับ';
    speakOut(data.reply);
  } catch (err) {
    $('speech-text').textContent = 'เกิดข้อผิดพลาด: ' + err.message;
    setMood(voiceActive ? 'listening' : 'idle');
  } finally {
    busy = false;
    $('cmd-send').disabled = false;
    if (mood === 'thinking') setMood(voiceActive ? 'listening' : 'idle');
  }
}

$('cmd-form').onsubmit = e => {
  e.preventDefault();
  const val = $('cmd-input').value.trim();
  if (!val) return;
  $('cmd-input').value = '';
  void sendBotCommand(val, 'float');
};

$('tts-toggle').onclick = () => {
  speakReplies = !speakReplies;
  $('tts-toggle').textContent = speakReplies ? '🔊' : '🔇';
  if (!speakReplies && 'speechSynthesis' in window) window.speechSynthesis.cancel();
};

$('close-btn').onclick = () => window.close();
if ($('praise-btn')) {
  $('praise-btn').onclick = async () => {
    try {
      const res = await api('bot-score', {bot_id: botId, action: 'praise', reason: 'ชมจากหน้าต่างลอย'});
      const data = await res.json();
      $('speech-text').textContent = `เย้! ขอบคุณสำหรับคำชมครับ (+1 แต้ม · รวม ${data.event.score} แต้ม) 🐙✨`;
      speakOut('ขอบคุณสำหรับคำชมครับ ได้รับเพิ่มหนึ่งแต้มครับ');
      await loadBotProfile();
    } catch (err) { $('speech-text').textContent = err.message; }
  };
}
if ($('scold-btn')) {
  $('scold-btn').onclick = async () => {
    try {
      const res = await api('bot-score', {bot_id: botId, action: 'scold', reason: 'ดุจากหน้าต่างลอย'});
      const data = await res.json();
      $('speech-text').textContent = `ขอโทษครับ จะรีบปรับปรุงให้ดีขึ้น (-1 แต้ม · เหลือ ${data.event.score} แต้ม)`;
      speakOut('ขอโทษครับ โดนหักหนึ่งแต้ม จะรีบปรับปรุงครับ');
      await loadBotProfile();
    } catch (err) { $('speech-text').textContent = err.message; }
  };
}

function extractWakeCommand(transcript) {
  const raw = String(transcript || '').trim();
  if (!raw) return null;
  const lower = raw.toLowerCase();
  const wakes = (botData?.profile?.wake_words || [botData?.name || 'น้องหมึก', 'น้องหมึก', 'ปลาหมึก'])
    .map(w => String(w || '').trim().toLowerCase())
    .filter(Boolean);
  for (const w of wakes) {
    const idx = lower.indexOf(w);
    if (idx !== -1) {
      const after = raw.slice(idx + w.length).replace(/^[\s,:;!?]+/, '').trim();
      return after || 'ทักทายและรายงานสถานะการทำงานปัจจุบัน';
    }
  }
  return null;
}

function toggleVoiceWake() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    $('speech-text').textContent = 'เบราว์เซอร์นี้ไม่รองรับ Wake-Word Speech API — สามารถพิมพ์คำสั่งด้านล่างหรือสั่งผ่าน Main Program ได้ทันทีครับ';
    return;
  }
  if (voiceActive && recognition) {
    voiceActive = false;
    try { recognition.stop(); } catch { /* ignore */ }
    $('voice-toggle').classList.remove('active');
    $('voice-toggle').textContent = '🎙 ฟังชื่อ';
    setMood('idle');
    return;
  }
  recognition = new SR();
  recognition.lang = 'th-TH';
  recognition.continuous = true;
  recognition.interimResults = false;
  recognition.onstart = () => {
    voiceActive = true;
    $('voice-toggle').classList.add('active');
    $('voice-toggle').textContent = '🎙 กำลังฟัง';
    setMood('listening');
    const wakes = (botData?.profile?.wake_words || ['น้องหมึก']).slice(0, 2).join(' หรือ ');
    $('speech-text').textContent = `กำลังฟังเสียงเรียกชื่อ (${wakes})… พูดชื่อตามด้วยคำสั่งได้เลยครับ!`;
  };
  recognition.onresult = event => {
    const last = event.results[event.results.length - 1];
    if (!last || !last.isFinal) return;
    const heard = last[0]?.transcript || '';
    const cmd = extractWakeCommand(heard);
    if (cmd) {
      void sendBotCommand(cmd, 'voice');
    }
  };
  recognition.onerror = event => {
    if (event.error === 'not-allowed') {
      voiceActive = false;
      $('voice-toggle').classList.remove('active');
      $('voice-toggle').textContent = '🎙 ฟังชื่อ';
      $('speech-text').textContent = 'ไม่ได้รับสิทธิ์ไมโครโฟน กรุณาอนุญาตการใช้ไมค์ก่อนครับ';
      setMood('idle');
    }
  };
  recognition.onend = () => {
    if (voiceActive) {
      try { recognition.start(); } catch { /* ignore */ }
    }
  };
  try { recognition.start(); } catch (err) { $('speech-text').textContent = err.message; }
}
$('voice-toggle').onclick = toggleVoiceWake;

const canvas = $('mascot-canvas');
window.addEventListener('pointermove', e => {
  const rect = canvas.getBoundingClientRect();
  mouseX = Math.max(-1, Math.min(1, ((e.clientX - (rect.left + rect.width / 2)) / (rect.width / 2 || 1))));
  mouseY = Math.max(-1, Math.min(1, ((e.clientY - (rect.top + rect.height / 2)) / (rect.height / 2 || 1))));
  if (objDragging) {
    objYaw += (e.clientX - lastDragX) * 0.015;
    objPitch = Math.max(-1.4, Math.min(1.4, objPitch + (e.clientY - lastDragY) * 0.015));
    lastDragX = e.clientX; lastDragY = e.clientY;
  }
});
canvas.addEventListener('pointerdown', e => {
  if (avatarObjData) { objDragging = true; lastDragX = e.clientX; lastDragY = e.clientY; }
});
window.addEventListener('pointerup', () => { objDragging = false; });

let blinkTimer = 0, blinkAmount = 0;
function drawOctopus(ctx, W, H, t) {
  const prof = botData?.profile || {};
  const headColor = prof.head_color || '#ff77b7';
  const bodyColor = prof.body_color || '#a855f7';
  const cheekColor = prof.cheek_color || '#ffb3c6';
  const tents = (Array.isArray(prof.tentacle_colors) && prof.tentacle_colors.length >= 8)
    ? prof.tentacle_colors
    : ['#ff6b9d', '#ff9f43', '#feca57', '#48dbfb', '#1dd1a1', '#5f27cd', '#ff6b6b', '#00d2d3'];

  const speed = mood === 'thinking' ? 2.6 : (mood === 'speaking' ? 1.9 : (mood === 'listening' ? 1.45 : 1.0));
  const bob = Math.sin(t * 2.4 * speed) * 6;
  const cx = W / 2;
  const cy = H * 0.42 + bob;

  ctx.save();
  ctx.fillStyle = 'rgba(73, 45, 124, 0.14)';
  ctx.beginPath();
  ctx.ellipse(cx, H - 12, 54 - bob * 0.5, 9, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  if (mood === 'listening' || mood === 'thinking') {
    const aura = ctx.createRadialGradient(cx, cy, 24, cx, cy, 98);
    aura.addColorStop(0, mood === 'listening' ? 'rgba(244,63,94,0.28)' : 'rgba(245,158,11,0.28)');
    aura.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = aura;
    ctx.beginPath();
    ctx.arc(cx, cy, 98, 0, Math.PI * 2);
    ctx.fill();
  }

  const order = [0, 7, 1, 6, 2, 5, 3, 4];
  for (const idx of order) {
    const norm = (idx - 3.5) / 3.5;
    const phase = idx * 0.95;
    const freq = (2.1 + (idx % 3) * 0.55) * speed;
    const wave1 = Math.sin(t * freq + phase) * (12 + (idx % 2) * 5);
    const wave2 = Math.cos(t * (freq * 1.35) + phase * 1.4) * 16;

    const sx = cx + norm * 42;
    const sy = cy + 34;
    const c1x = sx + norm * 24 + wave1 * 0.7;
    const c1y = sy + 24 + Math.sin(t * freq + phase) * 5;
    const c2x = sx + norm * 48 + wave2;
    const c2y = sy + 44 + Math.cos(t * freq + phase) * 7;
    const ex = sx + norm * 62 + wave2 * 1.15;
    const ey = sy + 52 + Math.sin(t * (freq * 1.1) + phase) * 10;

    ctx.save();
    ctx.lineCap = 'round';
    ctx.strokeStyle = tents[idx % tents.length];
    ctx.lineWidth = 15;
    ctx.beginPath();
    ctx.moveTo(sx, sy);
    ctx.bezierCurveTo(c1x, c1y, c2x, c2y, ex, ey);
    ctx.stroke();

    ctx.fillStyle = 'rgba(255,255,255,0.68)';
    for (const u of [0.35, 0.62, 0.85]) {
      const mt = 1 - u;
      const px = mt*mt*mt*sx + 3*mt*mt*u*c1x + 3*mt*u*u*c2x + u*u*u*ex;
      const py = mt*mt*mt*sy + 3*mt*mt*u*c1y + 3*mt*u*u*c2y + u*u*u*ey;
      ctx.beginPath();
      ctx.arc(px, py + 3, 2.3, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  const grad = ctx.createRadialGradient(cx - 22, cy - 26, 10, cx, cy, 74);
  grad.addColorStop(0, headColor);
  grad.addColorStop(1, bodyColor);
  ctx.save();
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.ellipse(cx, cy - 4, 62, 54, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.lineWidth = 2.5;
  ctx.strokeStyle = 'rgba(255,255,255,0.55)';
  ctx.stroke();

  ctx.fillStyle = 'rgba(255,255,255,0.34)';
  ctx.beginPath();
  ctx.ellipse(cx - 22, cy - 31, 18, 10, -0.45, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = cheekColor;
  ctx.globalAlpha = 0.72;
  ctx.beginPath();
  ctx.ellipse(cx - 33, cy + 12, 10, 6.5, 0, 0, Math.PI * 2);
  ctx.ellipse(cx + 33, cy + 12, 10, 6.5, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.globalAlpha = 1;

  blinkTimer += 0.016;
  if (blinkTimer > 3.8) {
    blinkAmount = Math.sin((blinkTimer - 3.8) * 18);
    if (blinkTimer > 3.98) { blinkTimer = 0; blinkAmount = 0; }
  }
  const eyeOpen = Math.max(0.08, 1 - Math.max(0, blinkAmount));
  const eyeScale = mood === 'listening' ? 1.12 : 1.0;

  for (const side of [-1, 1]) {
    const ex = cx + side * 22;
    const ey = cy - 4;
    const er = 15.5 * eyeScale;
    ctx.save();
    ctx.translate(ex, ey);
    ctx.scale(1, eyeOpen);
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(0, 0, er, 0, Math.PI * 2);
    ctx.fill();
    const px = mouseX * 3.8;
    const py = mouseY * 3.2;
    ctx.fillStyle = '#1b1433';
    ctx.beginPath();
    ctx.arc(px, py, er * 0.68, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(px - 4.2, py - 4.4, 4.2, 0, Math.PI * 2);
    ctx.arc(px + 3.6, py + 3.4, 2.0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  ctx.strokeStyle = '#311a4d';
  ctx.lineWidth = 2.6;
  ctx.lineCap = 'round';
  if (mood === 'speaking') {
    const openH = 4 + Math.abs(Math.sin(t * 14)) * 7;
    ctx.fillStyle = '#f43f5e';
    ctx.beginPath();
    ctx.ellipse(cx, cy + 16, 7.5, openH, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.arc(cx, cy + 12, 8, 0.2 * Math.PI, 0.8 * Math.PI);
    ctx.stroke();
  }
  ctx.restore();
}

function drawObjAvatar(ctx, W, H) {
  const segs = avatarObjData?.segments || [];
  if (!segs.length) return;
  if (!objDragging) objYaw += 0.012;
  const bMin = avatarObjData.bounds?.min || [-1, -1, -1];
  const bMax = avatarObjData.bounds?.max || [1, 1, 1];
  const cx = (bMin[0] + bMax[0]) / 2, cy = (bMin[1] + bMax[1]) / 2, cz = (bMin[2] + bMax[2]) / 2;
  const span = Math.max(bMax[0] - bMin[0], bMax[1] - bMin[1], bMax[2] - bMin[2], 0.001);
  const scale = Math.min(W, H) * 0.72 / span;
  const cosY = Math.cos(objYaw), sinY = Math.sin(objYaw);
  const cosP = Math.cos(objPitch), sinP = Math.sin(objPitch);
  const proj = (x, y, z) => {
    const dx = x - cx, dy = y - cy, dz = z - cz;
    const x1 = dx * cosY - dz * sinY;
    const z1 = dx * sinY + dz * cosY;
    const y2 = dy * cosP - z1 * sinP;
    const z2 = dy * sinP + z1 * cosP;
    const persp = 1 / (1 + Math.max(-0.6, z2 / (span * 3.5)));
    return [W / 2 + x1 * scale * persp, H / 2 - y2 * scale * persp];
  };
  ctx.strokeStyle = botData?.profile?.head_color || '#7c3aed';
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  for (const s of segs) {
    const [x1, y1] = proj(s[0], s[1], s[2]);
    const [x2, y2] = proj(s[3], s[4], s[5]);
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
  }
  ctx.stroke();
}

function loop(now) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  if (!canvas.hidden) {
    if (avatarObjData) drawObjAvatar(ctx, W, H);
    else drawOctopus(ctx, W, H, now * 0.001);
  }
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);

void loadBotProfile();
setInterval(() => { void loadBotProfile(); }, 2500);
