(function () {
  "use strict";

  var stage = document.getElementById("mf3d-three-stage");
  if (!stage) return;

  var lang = stage.getAttribute("data-lang") === "th" ? "th" : "en";
  var COUNT = 4096;
  var STEP_DURATION_MS = 4500;
  var MORPH_MS = 1150;

  var STEPS = [
    {
      badge: "01 / 06",
      enTitle: "1. Hardware Probe & Opt-In Office Mesh",
      enDesc: "Ageless PCs probe CPU/RAM/VRAM sliders and form an opt-in local compute pool.",
      thTitle: "1. ตรวจสเปกและเชื่อมต่อเครือข่ายออฟฟิศ (Opt-In Mesh)",
      thDesc: "PC เครื่องเก่าตรวจวัด CPU/RAM/VRAM จริง แล้วรวมเป็นกลุ่มประมวลผลในออฟฟิศ",
    },
    {
      badge: "02 / 06",
      enTitle: "2. PQC TLS 1.3 (X25519MLKEM768) & RAM-Only Core",
      enDesc: "Hybrid post-quantum lattice shield + mTLS protects isolated containers; chat stays in RAM.",
      thTitle: "2. เกราะเข้ารหัส PQC (X25519MLKEM768) + mTLS & RAM-Only",
      thDesc: "แลกกุญแจหลังควอนตัมป้องกันการดักจับ และเก็บหน่วยความจำแชตเฉพาะใน RAM",
    },
    {
      badge: "03 / 06",
      enTitle: "3. Sub-2ms Bit-Sliced Ternary Routing (512-Trit / 60×60)",
      enDesc: "Prompts project onto 3 ternary planes (-1, 0, +1): 12.47 KB weights, 1.443 ms POPCNT.",
      thTitle: "3. คัดแยกงานระดับ <2 ms ด้วย 512-Trit / 60×60 Ternary QAT",
      thDesc: "ยิงข้อมูลลงระนาบไตรภาค (-1, 0, +1) ขนาดเพียง 12.47 KB ใช้คำสั่ง POPCNT ใน 1.443 ms",
    },
    {
      badge: "04 / 06",
      enTitle: "4. Base-60 Volumetric 3D Cube (60³ = 216,000 bits)",
      enDesc: "Folded into 3,375 exact uint64 words (remainder 0) with AVX2 SIMD sweeps at 0.486 ms/cube.",
      thTitle: "4. ลูกบาศก์ฐานหกสิบ 3 มิติ (60×60×60 = 3,375 × uint64)",
      thDesc: "กางข้อมูล 216,000 บิต (เศษ 0) ประมวลผลพร้อมกันทั้งลูกบาศก์ใน 0.486 ms (AVX2)",
    },
    {
      badge: "05 / 06",
      enTitle: "5. Constant-Time Branchmask RSA-2048 (105 Keys/Cube)",
      enDesc: "Branchless (b & mask) | (a & ~mask) eliminates timing leaks at 0.0427 ms (62.44M keys/s).",
      thTitle: "5. ตรวจรหัสแบบเวลาคงที่ Branchmask RSA-2048 (105 กุญแจ/ลูกบาศก์)",
      thDesc: "มาสก์บิตไร้เงื่อนไขกระโดด ป้องกัน Timing Side-Channel ที่ 0.0427 ms (62.44M keys/s)",
    },
    {
      badge: "06 / 06",
      enTitle: "6. 10-Worker Barrier Sync · 300 Runs (0 Errors, SD = 0)",
      enDesc: "Containerized workers converge to deterministic zero-drift consensus across all runs.",
      thTitle: "6. ซิงก์ 10 Workers · ทดสอบ 300 งานพร้อมกัน (0 Error, SD = 0)",
      thDesc: "โหนดผู้ช่วยใน Docker รวมผลลัพธ์ตรงกัน 100% ทุกเครื่องโดยไม่มีความคลาดเคลื่อน",
    },
  ];

  // Palette: deep violet, bright iris, scientific teal, warm gold
  var PALETTE = [
    [0.231, 0.133, 0.412], // #3B2269
    [0.427, 0.267, 0.722], // #6D44B8
    [0.051, 0.580, 0.533], // #0D9488
    [0.722, 0.541, 0.157], // #B88A28
  ];

  function hash01(i, salt) {
    var x = Math.sin(i * 12.9898 + salt * 78.233) * 43758.5453;
    return x - Math.floor(x);
  }

  function buildLayouts() {
    var layouts = [];
    for (var s = 0; s < 6; s++) {
      layouts.push({
        pos: new Float32Array(COUNT * 3),
        col: new Float32Array(COUNT * 3),
      });
    }

    var hubs6 = [];
    for (var h = 0; h < 6; h++) {
      var a = (h / 6) * Math.PI * 2;
      hubs6.push([Math.cos(a) * 1.65, Math.sin(a * 2) * 0.45, Math.sin(a) * 1.65]);
    }
    var hubs10 = [];
    for (var w = 0; w < 10; w++) {
      var aw = (w / 10) * Math.PI * 2;
      hubs10.push([Math.cos(aw) * 2.05, Math.sin(aw * 3) * 0.35, Math.sin(aw) * 2.05]);
    }

    var side = 16; // 16^3 = 4096 exact
    var phi = (1 + Math.sqrt(5)) / 2;

    for (var i = 0; i < COUNT; i++) {
      var i3 = i * 3;
      var u1 = hash01(i, 1);
      var u2 = hash01(i, 2);
      var u3 = hash01(i, 3);

      // Step 1: 6 Office PC clusters + connecting streams
      if (i < 700) {
        var eIdx = i % 6;
        var nIdx = (eIdx + 1) % 6;
        var tLine = u1;
        layouts[0].pos[i3] = hubs6[eIdx][0] * (1 - tLine) + hubs6[nIdx][0] * tLine;
        layouts[0].pos[i3 + 1] = hubs6[eIdx][1] * (1 - tLine) + hubs6[nIdx][1] * tLine + Math.sin(tLine * Math.PI) * 0.25;
        layouts[0].pos[i3 + 2] = hubs6[eIdx][2] * (1 - tLine) + hubs6[nIdx][2] * tLine;
        layouts[0].col[i3] = PALETTE[2][0];
        layouts[0].col[i3 + 1] = PALETTE[2][1];
        layouts[0].col[i3 + 2] = PALETTE[2][2];
      } else {
        var cIdx = i % 6;
        var r1 = 0.42 * Math.cbrt(u1);
        var th1 = u2 * Math.PI * 2;
        var ph1 = Math.acos(2 * u3 - 1);
        layouts[0].pos[i3] = hubs6[cIdx][0] + r1 * Math.sin(ph1) * Math.cos(th1);
        layouts[0].pos[i3 + 1] = hubs6[cIdx][1] + r1 * Math.cos(ph1);
        layouts[0].pos[i3 + 2] = hubs6[cIdx][2] + r1 * Math.sin(ph1) * Math.sin(th1);
        var p0 = cIdx === 0 ? PALETTE[3] : PALETTE[i % 2];
        layouts[0].col[i3] = p0[0];
        layouts[0].col[i3 + 1] = p0[1];
        layouts[0].col[i3 + 2] = p0[2];
      }

      // Step 2: Geodesic PQC TLS Shield + RAM-Only gold core
      if (i < 900) {
        var rr = 0.58 * Math.cbrt(u1);
        var th2 = u2 * Math.PI * 2;
        var ph2 = Math.acos(2 * u3 - 1);
        layouts[1].pos[i3] = rr * Math.sin(ph2) * Math.cos(th2);
        layouts[1].pos[i3 + 1] = rr * Math.cos(ph2);
        layouts[1].pos[i3 + 2] = rr * Math.sin(ph2) * Math.sin(th2);
        layouts[1].col[i3] = PALETTE[3][0];
        layouts[1].col[i3 + 1] = PALETTE[3][1];
        layouts[1].col[i3 + 2] = PALETTE[3][2];
      } else {
        var idx2 = i - 900;
        var tot2 = COUNT - 900;
        var fy = 1 - (idx2 / (tot2 - 1)) * 2;
        var rad = Math.sqrt(Math.max(0, 1 - fy * fy));
        var theta = (idx2 * Math.PI * 2) / phi;
        var shellR = idx2 % 5 === 0 ? 1.98 : 1.72;
        layouts[1].pos[i3] = Math.cos(theta) * rad * shellR;
        layouts[1].pos[i3 + 1] = fy * shellR;
        layouts[1].pos[i3 + 2] = Math.sin(theta) * rad * shellR;
        var p1 = idx2 % 5 === 0 ? PALETTE[2] : PALETTE[1];
        layouts[1].col[i3] = p1[0];
        layouts[1].col[i3 + 1] = p1[1];
        layouts[1].col[i3 + 2] = p1[2];
      }

      // Step 3: 3 Balanced Ternary Planes (-1, 0, +1)
      var plane = i % 3; // 0, 1, 2
      var gx3 = (u1 - 0.5) * 3.1;
      var gz3 = (u2 - 0.5) * 3.1;
      var gy3 = (plane - 1) * 0.92 + Math.sin(gx3 * 2.2 + gz3 * 1.8) * 0.08;
      layouts[2].pos[i3] = gx3;
      layouts[2].pos[i3 + 1] = gy3;
      layouts[2].pos[i3 + 2] = gz3;
      var p2 = plane === 2 ? PALETTE[2] : plane === 1 ? PALETTE[3] : PALETTE[0];
      layouts[2].col[i3] = p2[0];
      layouts[2].col[i3 + 1] = p2[1];
      layouts[2].col[i3 + 2] = p2[2];

      // Step 4: Base-60 Volumetric 3D Cube (16x16x16 = 4096 grid)
      var ix = i % side;
      var iy = Math.floor(i / side) % side;
      var iz = Math.floor(i / (side * side));
      var span = 2.25;
      layouts[3].pos[i3] = (ix / (side - 1) - 0.5) * span;
      layouts[3].pos[i3 + 1] = (iy / (side - 1) - 0.5) * span;
      layouts[3].pos[i3 + 2] = (iz / (side - 1) - 0.5) * span;
      var isEdge = ix === 0 || ix === side - 1 || iy === 0 || iy === side - 1 || iz === 0 || iz === side - 1;
      var p3 = (ix + iy + iz) % 7 === 0 ? PALETTE[3] : isEdge ? PALETTE[2] : PALETTE[1];
      layouts[3].col[i3] = p3[0];
      layouts[3].col[i3 + 1] = p3[1];
      layouts[3].col[i3 + 2] = p3[2];

      // Step 5: Constant-Time Branchmask RSA-2048 Key Slices
      var slice = i % 15;
      var colIdx = Math.floor(i / 15) % 273;
      var px5 = ((colIdx % 21) / 20 - 0.5) * 2.85;
      var py5 = (Math.floor(colIdx / 21) / 12 - 0.5) * 1.95;
      var pz5 = (slice / 14 - 0.5) * 2.3;
      layouts[4].pos[i3] = px5;
      layouts[4].pos[i3 + 1] = py5;
      layouts[4].pos[i3 + 2] = pz5;
      var p4 = slice === 7 ? PALETTE[2] : slice % 4 === 0 ? PALETTE[3] : PALETTE[0];
      layouts[4].col[i3] = p4[0];
      layouts[4].col[i3 + 1] = p4[1];
      layouts[4].col[i3 + 2] = p4[2];

      // Step 6: 10 Docker Workers converging to Zero-Drift Consensus Core
      if (i < 1600) {
        var r6 = 0.72 * Math.cbrt(u1);
        var th6 = u2 * Math.PI * 2;
        var ph6 = Math.acos(2 * u3 - 1);
        layouts[5].pos[i3] = r6 * Math.sin(ph6) * Math.cos(th6);
        layouts[5].pos[i3 + 1] = r6 * Math.cos(ph6);
        layouts[5].pos[i3 + 2] = r6 * Math.sin(ph6) * Math.sin(th6);
        var pc6 = i % 3 === 0 ? PALETTE[2] : PALETTE[3];
        layouts[5].col[i3] = pc6[0];
        layouts[5].col[i3 + 1] = pc6[1];
        layouts[5].col[i3 + 2] = pc6[2];
      } else if (i < 2500) {
        var wLink = i % 10;
        var tRay = u1;
        layouts[5].pos[i3] = hubs10[wLink][0] * tRay;
        layouts[5].pos[i3 + 1] = hubs10[wLink][1] * tRay + Math.sin(tRay * Math.PI) * 0.14;
        layouts[5].pos[i3 + 2] = hubs10[wLink][2] * tRay;
        layouts[5].col[i3] = PALETTE[2][0];
        layouts[5].col[i3 + 1] = PALETTE[2][1];
        layouts[5].col[i3 + 2] = PALETTE[2][2];
      } else {
        var wIdx = i % 10;
        var rw = 0.28 * Math.cbrt(u1);
        var thw = u2 * Math.PI * 2;
        var phw = Math.acos(2 * u3 - 1);
        layouts[5].pos[i3] = hubs10[wIdx][0] + rw * Math.sin(phw) * Math.cos(thw);
        layouts[5].pos[i3 + 1] = hubs10[wIdx][1] + rw * Math.cos(phw);
        layouts[5].pos[i3 + 2] = hubs10[wIdx][2] + rw * Math.sin(phw) * Math.sin(thw);
        layouts[5].col[i3] = PALETTE[1][0];
        layouts[5].col[i3 + 1] = PALETTE[1][1];
        layouts[5].col[i3 + 2] = PALETTE[1][2];
      }
    }
    return layouts;
  }

  var layouts = buildLayouts();
  var currentPos = new Float32Array(layouts[0].pos);
  var currentCol = new Float32Array(layouts[0].col);

  var activeStep = 0;
  var prevStep = 0;
  var morphStart = performance.now();
  var stepTimerStart = performance.now();
  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var docReduced = document.documentElement.getAttribute("data-motion") === "off";
  var isPlaying = !(reduced || docReduced);

  var rotY = 0.45;
  var rotX = 0.34;
  var dragging = false;
  var lastX = 0;
  var lastY = 0;

  var hudStepEl = document.getElementById("mf3d-hud-step");
  var hudEngineEl = document.getElementById("mf3d-hud-engine");
  var capTitleEl = document.getElementById("mf3d-step-title");
  var capDescEl = document.getElementById("mf3d-step-desc");
  var progressFillEl = document.getElementById("mf3d-progress-fill");
  var playBtnEl = document.getElementById("mf3d-play-btn");
  var stepBtns = document.querySelectorAll("[data-mf3d-step]");

  function updateUI(stepIndex) {
    var meta = STEPS[stepIndex];
    if (hudStepEl) hudStepEl.textContent = meta.badge;
    if (capTitleEl) capTitleEl.textContent = lang === "th" ? meta.thTitle : meta.enTitle;
    if (capDescEl) capDescEl.textContent = lang === "th" ? meta.thDesc : meta.enDesc;
    for (var b = 0; b < stepBtns.length; b++) {
      var idx = parseInt(stepBtns[b].getAttribute("data-mf3d-step"), 10);
      if (idx === stepIndex) {
        stepBtns[b].classList.add("active");
        stepBtns[b].setAttribute("aria-pressed", "true");
      } else {
        stepBtns[b].classList.remove("active");
        stepBtns[b].setAttribute("aria-pressed", "false");
      }
    }
  }

  function goToStep(nextIndex, userClicked) {
    nextIndex = ((nextIndex % STEPS.length) + STEPS.length) % STEPS.length;
    if (nextIndex === activeStep && !userClicked) return;
    prevStep = activeStep;
    activeStep = nextIndex;
    var now = performance.now();
    morphStart = now;
    stepTimerStart = now;
    if (!isPlaying && userClicked) {
      currentPos.set(layouts[activeStep].pos);
      currentCol.set(layouts[activeStep].col);
      morphStart = now - MORPH_MS;
    }
    updateUI(activeStep);
  }

  for (var b = 0; b < stepBtns.length; b++) {
    stepBtns[b].addEventListener("click", function () {
      var idx = parseInt(this.getAttribute("data-mf3d-step"), 10);
      goToStep(idx, true);
    });
  }

  if (playBtnEl) {
    playBtnEl.textContent = isPlaying ? (lang === "th" ? "หยุดชั่วคราว" : "Pause") : (lang === "th" ? "เล่นวน" : "Play");
    playBtnEl.addEventListener("click", function () {
      isPlaying = !isPlaying;
      stepTimerStart = performance.now();
      playBtnEl.textContent = isPlaying ? (lang === "th" ? "หยุดชั่วคราว" : "Pause") : (lang === "th" ? "เล่นวน" : "Play");
    });
  }

  stage.addEventListener("pointerdown", function (e) {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    stage.style.cursor = "grabbing";
  });
  window.addEventListener("pointermove", function (e) {
    if (!dragging) return;
    var dx = e.clientX - lastX;
    var dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    rotY += dx * 0.008;
    rotX = Math.max(-1.2, Math.min(1.2, rotX + dy * 0.008));
  });
  window.addEventListener("pointerup", function () {
    dragging = false;
    stage.style.cursor = "grab";
  });

  function stepSimulation(now) {
    if (document.documentElement.getAttribute("data-motion") === "off" && isPlaying) {
      isPlaying = false;
      if (playBtnEl) playBtnEl.textContent = lang === "th" ? "เล่นวน" : "Play";
    }
    if (isPlaying && now - stepTimerStart >= STEP_DURATION_MS) {
      goToStep(activeStep + 1, false);
    }
    if (progressFillEl) {
      var pct = isPlaying ? Math.min(100, ((now - stepTimerStart) / STEP_DURATION_MS) * 100) : 100;
      progressFillEl.style.width = pct.toFixed(1) + "%";
    }

    var tRaw = Math.min(1, Math.max(0, (now - morphStart) / MORPH_MS));
    var ease = tRaw < 0.5 ? 4 * tRaw * tRaw * tRaw : 1 - Math.pow(-2 * tRaw + 2, 3) / 2;

    var srcP = layouts[prevStep].pos;
    var dstP = layouts[activeStep].pos;
    var srcC = layouts[prevStep].col;
    var dstC = layouts[activeStep].col;

    for (var k = 0; k < COUNT * 3; k++) {
      currentPos[k] = srcP[k] + (dstP[k] - srcP[k]) * ease;
      currentCol[k] = srcC[k] + (dstC[k] - srcC[k]) * ease;
    }

    if (isPlaying && !dragging) {
      rotY += 0.0055;
    }
  }

  function startCanvas2DFallback(reasonLabel) {
    if (hudEngineEl) hudEngineEl.textContent = reasonLabel || "3D Projection Canvas";
    stage.replaceChildren();
    var cvs = document.createElement("canvas");
    cvs.style.width = "100%";
    cvs.style.height = "100%";
    cvs.style.display = "block";
    stage.appendChild(cvs);
    var ctx = cvs.getContext("2d");

    function render2D(now) {
      stepSimulation(now);
      var rect = stage.getBoundingClientRect();
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      var w = Math.max(300, Math.floor(rect.width));
      var h = Math.max(200, Math.floor(rect.height));
      if (cvs.width !== w * dpr || cvs.height !== h * dpr) {
        cvs.width = w * dpr;
        cvs.height = h * dpr;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      var cosY = Math.cos(rotY);
      var sinY = Math.sin(rotY);
      var cosX = Math.cos(rotX);
      var sinX = Math.sin(rotX);
      var fov = Math.min(w, h) * 0.92;
      var camZ = 4.9;
      var cx = w * 0.5;
      var cy = h * 0.52;

      for (var i = 0; i < COUNT; i++) {
        var i3 = i * 3;
        var x = currentPos[i3];
        var y = currentPos[i3 + 1];
        var z = currentPos[i3 + 2];

        var x1 = x * cosY - z * sinY;
        var z1 = x * sinY + z * cosY;
        var y2 = y * cosX - z1 * sinX;
        var z2 = y * sinX + z1 * cosX;

        var depth = camZ - z2;
        if (depth < 0.6) continue;
        var scale = fov / depth;
        var sx = cx + x1 * scale;
        var sy = cy - y2 * scale;
        if (sx < -4 || sx > w + 4 || sy < -4 || sy > h + 4) continue;

        var alpha = Math.max(0.28, Math.min(0.95, 1.35 - depth * 0.14));
        var rDot = Math.max(1.15, Math.min(2.7, scale * 0.013));
        var rC = Math.round(currentCol[i3] * 255);
        var gC = Math.round(currentCol[i3 + 1] * 255);
        var bC = Math.round(currentCol[i3 + 2] * 255);

        ctx.fillStyle = "rgba(" + rC + "," + gC + "," + bC + "," + alpha.toFixed(2) + ")";
        ctx.fillRect(sx - rDot * 0.5, sy - rDot * 0.5, rDot, rDot);
      }
      requestAnimationFrame(render2D);
    }
    requestAnimationFrame(render2D);
  }

  function createDotTexture(THREE) {
    var c = document.createElement("canvas");
    c.width = 64;
    c.height = 64;
    var g = c.getContext("2d");
    var grad = g.createRadialGradient(32, 32, 2, 32, 32, 30);
    grad.addColorStop(0, "rgba(255,255,255,1)");
    grad.addColorStop(0.45, "rgba(255,255,255,0.92)");
    grad.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = grad;
    g.fillRect(0, 0, 64, 64);
    var tex = new THREE.CanvasTexture(c);
    return tex;
  }

  function startThree(THREE) {
    var rect = stage.getBoundingClientRect();
    var w = Math.max(320, Math.floor(rect.width));
    var h = Math.max(220, Math.floor(rect.height));

    var renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(w, h, false);
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    renderer.domElement.style.display = "block";
    stage.replaceChildren();
    stage.appendChild(renderer.domElement);
    if (hudEngineEl) hudEngineEl.textContent = "Three.js WebGL · 4,096 pts";

    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(44, w / h, 0.1, 100);
    camera.position.set(0, 0.1, 5.4);

    var geom = new THREE.BufferGeometry();
    var posAttr = new THREE.BufferAttribute(currentPos, 3);
    var colAttr = new THREE.BufferAttribute(currentCol, 3);
    geom.setAttribute("position", posAttr);
    geom.setAttribute("color", colAttr);

    var mat = new THREE.PointsMaterial({
      size: 0.085,
      map: createDotTexture(THREE),
      vertexColors: true,
      transparent: true,
      opacity: 0.94,
      depthWrite: false,
    });
    var points = new THREE.Points(geom, mat);
    scene.add(points);

    window.addEventListener("resize", function () {
      var r = stage.getBoundingClientRect();
      if (r.width < 50 || r.height < 50) return;
      camera.aspect = r.width / r.height;
      camera.updateProjectionMatrix();
      renderer.setSize(Math.floor(r.width), Math.floor(r.height), false);
    });

    function animate(now) {
      stepSimulation(now);
      points.rotation.y = rotY;
      points.rotation.x = rotX;
      posAttr.needsUpdate = true;
      colAttr.needsUpdate = true;
      renderer.render(scene, camera);
      requestAnimationFrame(animate);
    }
    requestAnimationFrame(animate);
  }

  updateUI(0);

  import("https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js")
    .then(function (THREE) {
      try {
        startThree(THREE);
      } catch (_webglErr) {
        startCanvas2DFallback("3D Canvas · 4,096 pts");
      }
    })
    .catch(function () {
      startCanvas2DFallback("3D Point Cloud · 4,096 pts");
    });
})();
