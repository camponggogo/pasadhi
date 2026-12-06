'use strict';

(() => {
  const cfg = Object.assign({
    freeTestingMode: true,
    merchantName: 'PASADHI Global Center',
    promptPayId: '000-000-0000',
    promptPayQrImage: './qr-promptpay.png',
    bankName: '-',
    bankAccountName: '-',
    bankAccountNo: '-',
    supportEmail: 'hello@pasadhi.tech',
    orderEndpoint: '',
    gatewayCheckoutEndpoint: '',
    stripeProducts: {
      starter: 'prod_VlGaS1DOQYQZ2G',
      pro: 'prod_VlGb0QJ3ibquPl',
      team: 'prod_VlGdvc2x7541d1',
      enterprise: 'prod_VlGh8rH7xwcYMS',
    },
    stripePaymentLinks: {
      starter: '',
      pro: '',
      team: '',
      enterprise: '',
    },
  }, window.PASADHI_PAYMENT_CONFIG || {});

  const PLANS = {
    starter: {label: 'Starter (รายเดือน)', thb: 300, credits: 300, interval: 'month', stripeProduct: cfg.stripeProducts?.starter || 'prod_VlGaS1DOQYQZ2G'},
    pro: {label: 'Pro (+10% · รายเดือน)', thb: 1490, credits: 1640, interval: 'month', stripeProduct: cfg.stripeProducts?.pro || 'prod_VlGb0QJ3ibquPl'},
    team: {label: 'Team / Business (+20% · รายเดือน)', thb: 4900, credits: 5880, interval: 'month', stripeProduct: cfg.stripeProducts?.team || 'prod_VlGdvc2x7541d1'},
    enterprise: {label: 'Enterprise / Org (+30% · รายเดือน)', thb: 18900, credits: 24570, interval: 'month', stripeProduct: cfg.stripeProducts?.enterprise || 'prod_VlGh8rH7xwcYMS'},
  };

  const I18N = {
    th: {
      localFreeBadge: 'Local / LAN ฟรีเสมอ',
      eyebrow: 'PASADHI GLOBAL CENTER · SELECT CREDIT PACKAGE',
      title: 'เลือกแพ็กเกจเครดิตและผูก Token ประจำเครื่อง',
      lead: 'ส่งค่า Machine Token ประจำเครื่องมาจากแอป PASADHI Work เพื่อให้ระบบจดจำการชำระของเครื่องนี้โดยเฉพาะ เมื่อชำระเสร็จจะได้รับ Internet Pool Token กลับไปวางในแอปเพื่อออนไลน์ทรัพยากรรวมเข้าสู่ Internet Pool',
      betaTitle: 'ช่วงทดสอบ (Free Beta) · ใช้งานฟรีทั้งหมด',
      betaDesc: 'ระบบปิดการกดปุ่มซื้อเครดิตชั่วคราวในช่วงทดสอบ เพื่อให้ทุกเครื่องใช้งานฟรีจนกว่าจะมีการแจ้งอัปเดตเวอร์ชันถัดไป',
      boundDeviceLabel: 'Device ID ประจำเครื่อง',
      boundTokenLabel: 'Machine Binding Token (ใช้จดจำการชำระของเครื่องนี้)',
      poolReturnTitle: 'Internet Pool Token สำหรับเครื่องนี้ (นำกลับไปวางในแอป PASADHI Work)',
      poolReturnHint: 'นำ Token นี้ไปวางในแอป PASADHI Work → ซื้อเครดิต → Internet Pool Token เพื่อออนไลน์ทรัพยากรเข้าสู่ Internet Pool',
      step1: 'เลือกแพ็กเกจเครดิต',
      recommended: 'แนะนำ · โบนัส +10%',
      starterDesc: 'เหมาะสำหรับทดลองเชื่อมต่อ Global Center และงาน burst ขนาดเล็ก',
      proDesc: 'คุ้มค่าสำหรับการใช้งานต่อเนื่องรายเดือน (1–3 เครื่อง)',
      teamDesc: 'รองรับหลายเครื่องในทีมและแบ่งโควตาแบบ Sexagesimal 60^4',
      entDesc: 'สำหรับองค์กร/หน่วยงาน รองรับออกใบกำกับภาษีเต็มรูปแบบและ SLA',
      customLabel: 'หรือระบุยอดเติมเครดิตเอง (บาท · ขั้นต่ำ ฿100)',
      applyCustom: 'ใช้ยอดนี้',
      step2: 'ข้อมูลผู้รับเครดิตและใบกำกับภาษี',
      emailLabel: 'อีเมลรับรหัสเครดิต / ใบเสร็จ *',
      nameLabel: 'ชื่อ-นามสกุล หรือ ชื่อองค์กร *',
      deviceLabel: 'PASADHI Device / Group ID (ถ้ามี)',
      phoneLabel: 'เบอร์โทรศัพท์ติดต่อ *',
      taxToggle: 'ต้องการออกใบกำกับภาษีเต็มรูปแบบ (บวก VAT 7%)',
      taxNameLabel: 'ชื่อนิติบุคคล / ผู้เสียภาษี',
      taxIdLabel: 'เลขประจำตัวผู้เสียภาษี (13 หลัก)',
      taxAddrLabel: 'ที่อยู่สำหรับออกใบกำกับภาษี',
      step3: 'ช่องทางชำระเงิน',
      tabPromptPay: 'Thai QR PromptPay',
      tabBank: 'โอนบัญชีธนาคาร',
      tabCard: 'Stripe Subscription (รายเดือน)',
      merchantLabel: 'ชื่อผู้รับเงิน:',
      ppIdLabel: 'หมายเลขพร้อมเพย์:',
      refLabel: 'รหัสอ้างอิงคำสั่งซื้อ:',
      copy: 'คัดลอก',
      ppNote: 'กรุณาระบุรหัสอ้างอิงในบันทึกช่วยจำตอนโอน แล้วแนบสลิปด้านล่าง',
      bankNameLabel: 'ธนาคาร:',
      bankAccNameLabel: 'ชื่อบัญชี:',
      bankAccNoLabel: 'เลขที่บัญชี:',
      cardTitle: 'Stripe Subscription รายเดือน (Recurring · PCI-DSS Safe)',
      cardNote: 'เพื่อความปลอดภัยสูงสุด หน้าเว็บนี้จะไม่จัดเก็บหมายเลขบัตรเครดิตโดยตรง เมื่อตั้งค่า Stripe Payment Link (https://buy.stripe.com/...) หรือ Checkout Endpoint ใน payment-config.js ระบบจะพาไปยังหน้าชำระเงิน Stripe โดยตรง',
      cardGo: 'สมัครสมาชิกผ่าน Stripe (รายเดือน) ↗',
      slipLabel: 'แนบสลิปการโอนเงิน (PNG / JPG / WebP · ไม่เกิน 5 MB)',
      submitBtn: 'ยืนยันคำสั่งซื้อและรับเครดิต',
      copySummaryBtn: 'คัดลอกสรุปคำสั่งซื้อ',
      summaryTitle: 'สรุปรายการสั่งซื้อ',
      sumPlan: 'แพ็กเกจ',
      sumCredits: 'เครดิตที่ได้รับ',
      sumSubtotal: 'ยอดก่อนภาษี',
      sumVat: 'ภาษีมูลค่าเพิ่ม (VAT 7%)',
      sumTotal: 'ยอดชำระสุทธิ',
      trustTitle: 'มาตรฐานความปลอดภัย PASADHI',
      trust1: 'ใช้งาน Local / Offline และ LAN ฟรีตลอดชีพ ไม่ต้องเติมเครดิต',
      trust2: 'เชื่อมต่อ Global Center ผ่าน TLS 1.3 Post-Quantum (X25519MLKEM768)',
      trust3: 'ไม่เก็บข้อมูลบัตรเครดิตบนหน้าเว็บและไม่เปิดเผยข้อมูลแชตส่วนตัว',
      supportLabel: 'ติดต่อฝ่ายสนับสนุน:',
    },
    en: {
      localFreeBadge: 'Local / LAN Always Free',
      eyebrow: 'PASADHI GLOBAL CENTER · SELECT CREDIT PACKAGE',
      title: 'Select Credit Package & Bind Machine Token',
      lead: 'PASADHI Work passes your per-machine binding token so payment is remembered for this exact computer. After checkout you receive an Internet Pool Token to connect online resources into the Internet Pool.',
      betaTitle: 'Free Beta Testing — All Features Free',
      betaDesc: 'Credit purchase buttons are temporarily disabled during Free Beta testing until the next release update.',
      boundDeviceLabel: 'Bound Machine Device ID',
      boundTokenLabel: 'Machine Binding Token (links payment to this machine)',
      poolReturnTitle: 'Your Internet Pool Token (paste back into PASADHI Work)',
      poolReturnHint: 'Paste this token in PASADHI Work -> Buy Credits -> Internet Pool Token to join the Internet Pool.',
      step1: 'Select a Credit Package',
      recommended: 'Recommended · +10% Bonus',
      starterDesc: 'Ideal for trying Global Center connectivity and small burst jobs.',
      proDesc: 'Best value for regular monthly usage (1–3 machines).',
      teamDesc: 'Multi-machine team workloads with zero-drift Sexagesimal 60^4 quotas.',
      entDesc: 'Organizations & agencies with full VAT invoice and SLA options.',
      customLabel: 'Or enter a custom top-up amount (THB · min ฿100)',
      applyCustom: 'Apply amount',
      step2: 'Recipient & Tax Invoice Details',
      emailLabel: 'Email for Credit Key / Receipt *',
      nameLabel: 'Full Name or Organization *',
      deviceLabel: 'PASADHI Device / Group ID (optional)',
      phoneLabel: 'Contact Phone *',
      taxToggle: 'Request full Thai Tax Invoice (+7% VAT)',
      taxNameLabel: 'Legal Entity / Taxpayer Name',
      taxIdLabel: 'Tax ID (13 digits)',
      taxAddrLabel: 'Registered Tax Address',
      step3: 'Payment Method',
      tabPromptPay: 'Thai QR PromptPay',
      tabBank: 'Bank Transfer',
      tabCard: 'Stripe Subscription (Monthly)',
      merchantLabel: 'Recipient:',
      ppIdLabel: 'PromptPay ID:',
      refLabel: 'Order Reference:',
      copy: 'Copy',
      ppNote: 'Include the Order Reference in your transfer memo and attach your slip below.',
      bankNameLabel: 'Bank:',
      bankAccNameLabel: 'Account Name:',
      bankAccNoLabel: 'Account No.:',
      cardTitle: 'Stripe Monthly Subscription (Recurring · PCI-DSS Safe)',
      cardNote: 'For security, this page never stores raw card numbers. Add your Stripe Payment Links (https://buy.stripe.com/...) or Checkout Session endpoint in payment-config.js to redirect directly to Stripe.',
      cardGo: 'Subscribe via Stripe (Monthly) ↗',
      slipLabel: 'Attach transfer slip (PNG / JPG / WebP · max 5 MB)',
      submitBtn: 'Confirm Order & Submit',
      copySummaryBtn: 'Copy Order Summary',
      summaryTitle: 'Order Summary',
      sumPlan: 'Package',
      sumCredits: 'Credits',
      sumSubtotal: 'Subtotal',
      sumVat: 'VAT (7%)',
      sumTotal: 'Total Due',
      trustTitle: 'PASADHI Security Guarantees',
      trust1: 'Local offline & LAN pool remain free forever — no credit required.',
      trust2: 'Global Center links use TLS 1.3 Post-Quantum (X25519MLKEM768).',
      trust3: 'No card data stored on static pages; private chat stays RAM-only.',
      supportLabel: 'Support:',
    },
  };

  const $ = id => document.getElementById(id);
  const freeTestingMode = cfg.freeTestingMode !== false;
  let lang = 'th';
  let activePlanKey = 'pro';
  let customThb = null;
  let activeMethod = 'card';
  let boundDeviceId = '';
  let boundMachineToken = '';
  let boundPqcFp = '';
  let boundClientMlkemPub = '';
  let boundPqcVerified = false;

  function b64uDecode(text) {
    if (typeof text !== 'string' || !/^[A-Za-z0-9_-]{1,131072}$/.test(text)) {
      throw new Error('Invalid base64url');
    }
    const pad = '='.repeat((4 - (text.length % 4)) % 4);
    const bin = atob(text.replace(/-/g, '+').replace(/_/g, '/') + pad);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i += 1) out[i] = bin.charCodeAt(i);
    return out;
  }

  function concatBytes(...arrays) {
    const total = arrays.reduce((acc, a) => acc + a.length, 0);
    const out = new Uint8Array(total);
    let offset = 0;
    for (const a of arrays) {
      out.set(a, offset);
      offset += a.length;
    }
    return out;
  }

  async function hmacSha256(keyBytes, messageBytes) {
    const key = await crypto.subtle.importKey('raw', keyBytes, {name: 'HMAC', hash: 'SHA-256'}, false, ['sign']);
    return new Uint8Array(await crypto.subtle.sign('HMAC', key, messageBytes));
  }

  function constantTimeEqual(a, b) {
    if (a.length !== b.length) return false;
    let diff = 0;
    for (let i = 0; i < a.length; i += 1) diff |= a[i] ^ b[i];
    return diff === 0;
  }

  async function openPqcFragmentBox(box) {
    if (!window.crypto || !crypto.subtle) throw new Error('WebCrypto unavailable');
    const parts = String(box || '').split('.');
    if (parts.length !== 4 || parts[0] !== 'v1') throw new Error('Unsupported PQC box version');
    const blob = b64uDecode(parts[1]);
    const givenMac = b64uDecode(parts[2]);
    const masterKey = b64uDecode(parts[3]);
    if (blob.length < 17 || givenMac.length !== 32 || masterKey.length !== 32) {
      throw new Error('Invalid PQC box sizes');
    }
    const nonce = blob.slice(0, 16);
    const ciphertext = blob.slice(16);
    const enc = new TextEncoder();
    const encKey = await hmacSha256(masterKey, concatBytes(enc.encode('pasadhi.pqc.pay.enc.v1:'), nonce));
    const macKey = await hmacSha256(masterKey, concatBytes(enc.encode('pasadhi.pqc.pay.mac.v1:'), nonce));
    const expectedMac = await hmacSha256(macKey, concatBytes(enc.encode('pasadhi.pqc.pay.v1:'), nonce, ciphertext));
    if (!constantTimeEqual(expectedMac, givenMac)) {
      throw new Error('PQC HMAC verification failed');
    }
    const plaintext = new Uint8Array(ciphertext.length);
    const blocks = Math.ceil(ciphertext.length / 32);
    for (let counter = 0; counter < blocks; counter += 1) {
      const ctr = new Uint8Array(4);
      new DataView(ctr.buffer).setUint32(0, counter, false);
      const block = new Uint8Array(await crypto.subtle.digest('SHA-256', concatBytes(encKey, nonce, ctr)));
      const start = counter * 32;
      const end = Math.min(start + 32, ciphertext.length);
      for (let i = start; i < end; i += 1) {
        plaintext[i] = ciphertext[i] ^ block[i - start];
      }
    }
    const data = JSON.parse(new TextDecoder().decode(plaintext));
    if (!data || data.v !== 'pasadhi.pqc.payment.v1') throw new Error('Invalid PQC payment schema');
    return data;
  }

  function generateOrderRef() {
    const now = new Date();
    const ymd = String(now.getFullYear())
      + String(now.getMonth() + 1).padStart(2, '0')
      + String(now.getDate()).padStart(2, '0');
    const bytes = new Uint8Array(3);
    if (window.crypto && window.crypto.getRandomValues) {
      window.crypto.getRandomValues(bytes);
    } else {
      for (let i = 0; i < 3; i += 1) bytes[i] = Math.floor(Math.random() * 256);
    }
    const hex = Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('').toUpperCase();
    return `PSD-${ymd}-${hex}`;
  }

  const orderRef = generateOrderRef();

  function formatThb(amount) {
    return '฿' + Number(amount).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
  }

  function currentSelection() {
    if (activePlanKey === 'custom' && customThb) {
      const bonus = customThb >= 18900 ? 1.3 : customThb >= 4900 ? 1.2 : customThb >= 1490 ? 1.1 : 1.0;
      return {
        plan: 'custom',
        label: lang === 'th' ? 'กำหนดเอง (ครั้งเดียว)' : 'Custom (One-time)',
        thb: customThb,
        credits: Math.round(customThb * bonus),
        interval: 'once',
        stripeProduct: '-',
      };
    }
    const p = PLANS[activePlanKey] || PLANS.pro;
    return {
      plan: activePlanKey,
      label: p.label,
      thb: p.thb,
      credits: p.credits,
      interval: p.interval || 'month',
      stripeProduct: p.stripeProduct || '-',
    };
  }

  function validStripePaymentLink(planKey) {
    const raw = cfg.stripePaymentLinks && typeof cfg.stripePaymentLinks[planKey] === 'string'
      ? cfg.stripePaymentLinks[planKey].trim() : '';
    if (!raw || !raw.startsWith('https://buy.stripe.com/')) return '';
    try {
      const parsed = new URL(raw);
      return parsed.origin === 'https://buy.stripe.com' ? parsed.toString() : '';
    } catch {
      return '';
    }
  }

  function syncStripeCheckoutButton(sel) {
    const gwBtn = $('gateway-checkout-btn');
    const submitBtn = $('submit-btn');
    const hint = $('stripe-link-hint');
    const prodEl = $('stripe-product-id');
    const betaBanner = $('beta-lock-banner');
    if (betaBanner) betaBanner.hidden = !freeTestingMode;
    if (prodEl) prodEl.textContent = sel.stripeProduct || '-';
    if (freeTestingMode) {
      gwBtn.hidden = false;
      gwBtn.disabled = true;
      gwBtn.textContent = lang === 'th' ? 'ปิดการซื้อเครดิตชั่วคราว (ช่วงทดสอบฟรี)' : 'Purchases Paused (Free Beta Testing)';
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = lang === 'th' ? 'ปิดการชำระเงินชั่วคราว (ช่วงทดสอบฟรี)' : 'Checkout Paused (Free Beta)';
      }
      if (hint) {
        hint.textContent = lang === 'th'
          ? 'ช่วงทดสอบเปิดให้ใช้งานฟรีทั้งหมด — ปุ่มซื้อเครดิตจะเปิดใช้งานอัตโนมัติหลังประกาศอัปเดต'
          : 'Free Beta testing is active — credit purchases will open in an upcoming update.';
      }
      return;
    }
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = I18N[lang].submitBtn;
    }
    const directLink = validStripePaymentLink(sel.plan);
    const hasEndpoint = typeof cfg.gatewayCheckoutEndpoint === 'string' && cfg.gatewayCheckoutEndpoint.startsWith('https://');
    if (directLink || hasEndpoint) {
      gwBtn.hidden = false;
      gwBtn.disabled = false;
      gwBtn.textContent = I18N[lang].cardGo;
      if (hint) hint.textContent = '';
    } else {
      gwBtn.hidden = true;
      if (hint) {
        hint.textContent = sel.stripeProduct && sel.stripeProduct !== '-'
          ? (lang === 'th'
            ? `พร้อมเชื่อม Stripe Product ${sel.stripeProduct} — สร้าง Payment Link (buy.stripe.com/...) ใน Stripe Dashboard แล้ววางใน payment-config.js`
            : `Ready for Stripe Product ${sel.stripeProduct} — paste your buy.stripe.com Payment Link in payment-config.js.`)
          : '';
      }
    }
  }

  function updateSummary() {
    const sel = currentSelection();
    const needVat = $('need-tax-invoice').checked;
    const vat = needVat ? Math.round(sel.thb * 7) / 100 : 0;
    const total = sel.thb + vat;
    const perMonth = sel.interval === 'month' ? (lang === 'th' ? ' / เดือน' : ' / mo') : '';
    $('sum-plan').textContent = sel.label;
    if ($('sum-device')) $('sum-device').textContent = boundDeviceId || $('device-id').value.trim() || '-';
    if ($('sum-machine-token')) $('sum-machine-token').textContent = boundMachineToken || '-';
    if ($('sum-pqc-fp')) $('sum-pqc-fp').textContent = boundPqcFp || '-';
    const sumStripe = $('sum-stripe-product');
    if (sumStripe) sumStripe.textContent = sel.stripeProduct || '-';
    $('sum-credits').textContent = sel.credits.toLocaleString('en-US') + ' Credits' + perMonth;
    $('sum-subtotal').textContent = formatThb(sel.thb) + perMonth;
    $('sum-vat').textContent = formatThb(vat);
    $('sum-total').textContent = formatThb(total) + perMonth;
    syncStripeCheckoutButton(sel);
    return {...sel, needVat, vat, total};
  }

  function selectPlan(planKey) {
    activePlanKey = planKey;
    document.querySelectorAll('.plan-card').forEach(card => {
      const active = card.dataset.plan === planKey;
      card.classList.toggle('active', active);
      card.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    updateSummary();
  }

  function applyLanguage() {
    const dict = I18N[lang];
    document.documentElement.lang = lang;
    $('lang-toggle').textContent = lang === 'th' ? 'EN' : 'TH';
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.dataset.i18n;
      if (dict[key]) el.textContent = dict[key];
    });
    updateSummary();
  }

  function buildOrderSummaryText() {
    const s = updateSummary();
    return [
      `PASADHI Global Center Credit Order`,
      `Order Ref: ${orderRef}`,
      `Package: ${s.label} (${s.credits.toLocaleString('en-US')} Credits${s.interval === 'month' ? '/month' : ''})`,
      `Stripe Product ID: ${s.stripeProduct || '-'}`,
      `Subtotal: ${formatThb(s.thb)} | VAT: ${formatThb(s.vat)} | Total: ${formatThb(s.total)}`,
      `Payment Method: ${activeMethod.toUpperCase()}`,
      `Buyer: ${$('buyer-name').value.trim() || '-'} (${$('buyer-email').value.trim() || '-'})`,
      `Phone: ${$('buyer-phone').value.trim() || '-'}`,
      `Device/Group ID: ${boundDeviceId || $('device-id').value.trim() || '-'}`,
      `Machine Binding Token: ${boundMachineToken || '-'}`,
      `PQC Key Fingerprint: ${boundPqcFp || '-'}`,
      s.needVat ? `Tax Invoice: ${$('tax-name').value.trim()} | Tax ID: ${$('tax-id').value.trim()} | ${$('tax-address').value.trim()}` : 'Tax Invoice: No',
    ].join('\n');
  }

  function setStatus(text, ok) {
    const el = $('form-status');
    el.textContent = text;
    el.className = 'status-msg ' + (ok ? 'ok' : 'err');
  }

  // Hydrate merchant details safely via textContent
  $('pp-name').textContent = cfg.merchantName;
  $('pp-id').textContent = cfg.promptPayId;
  $('bank-name').textContent = cfg.bankName;
  $('bank-account-name').textContent = cfg.bankAccountName;
  $('bank-account-no').textContent = cfg.bankAccountNo;
  $('summary-ref').textContent = orderRef;
  $('order-ref-inline').textContent = orderRef;
  $('order-ref-bank').textContent = orderRef;
  $('support-email').textContent = cfg.supportEmail;
  $('support-email').href = 'mailto:' + cfg.supportEmail;

  // Load optional PromptPay QR image if present
  if (cfg.promptPayQrImage) {
    const qrImg = $('qr-img');
    qrImg.onload = () => {
      qrImg.hidden = false;
      $('qr-placeholder').hidden = true;
    };
    qrImg.src = cfg.promptPayQrImage;
  }

  function buildClientReferenceId() {
    const dev = (boundDeviceId || $('device-id').value.trim() || '').replace(/[^A-Za-z0-9_-]/g, '');
    const tok = (boundMachineToken || '').replace(/[^a-f0-9]/gi, '');
    const fp = (boundPqcFp || '').replace(/[^A-Za-z0-9_-]/g, '');
    const joined = [dev, tok, fp, orderRef].filter(Boolean).join('__');
    return joined.slice(0, 180);
  }

  // Handle Stripe Payment Link (https://buy.stripe.com/...) or hosted Checkout Session endpoint
  $('gateway-checkout-btn').addEventListener('click', () => {
    if (freeTestingMode) {
      setStatus(lang === 'th' ? 'ช่วงทดสอบเปิดให้ใช้งานฟรีทั้งหมด — ปิดการชำระเงินชั่วคราว' : 'Purchases are paused during Free Beta testing.', true);
      return;
    }
    const s = updateSummary();
    const email = $('buyer-email').value.trim();
    const clientRef = buildClientReferenceId();
    const directLink = validStripePaymentLink(s.plan);
    if (directLink) {
      const target = new URL(directLink);
      target.searchParams.set('client_reference_id', clientRef);
      if (email && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        target.searchParams.set('prefilled_email', email);
      }
      window.location.assign(target.toString());
      return;
    }
    if (typeof cfg.gatewayCheckoutEndpoint === 'string' && cfg.gatewayCheckoutEndpoint.startsWith('https://')) {
      const target = new URL(cfg.gatewayCheckoutEndpoint);
      target.searchParams.set('ref', orderRef);
      target.searchParams.set('client_reference_id', clientRef);
      if (boundDeviceId) target.searchParams.set('device', boundDeviceId);
      if (boundMachineToken) target.searchParams.set('machine_token', boundMachineToken);
      if (boundPqcFp) target.searchParams.set('pqc_fp', boundPqcFp);
      if (boundClientMlkemPub) target.searchParams.set('client_mlkem768_pub', boundClientMlkemPub);
      target.searchParams.set('amount_thb', String(s.total));
      target.searchParams.set('plan', s.plan);
      target.searchParams.set('billing', s.interval || 'month');
      if (s.stripeProduct && s.stripeProduct !== '-') {
        target.searchParams.set('product', s.stripeProduct);
      }
      window.location.assign(target.toString());
    }
  });

  function setActiveMethodTab(method) {
    activeMethod = method;
    document.querySelectorAll('.method-tab').forEach(t => {
      const on = t.dataset.method === method;
      t.classList.toggle('active', on);
      t.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    $('pane-promptpay').hidden = method !== 'promptpay';
    $('pane-bank').hidden = method !== 'bank';
    $('pane-card').hidden = method !== 'card';
    $('slip-section').hidden = method === 'card';
  }

  // Safely read optional query params (?plan=pro&billing=monthly&method=stripe&device=psd_...&machine_token=...&pool_token=...)
  const params = new URLSearchParams(window.location.search);
  const urlPlan = params.get('plan');
  if (urlPlan && Object.prototype.hasOwnProperty.call(PLANS, urlPlan)) {
    selectPlan(urlPlan);
  }
  const urlDevice = params.get('device');
  if (urlDevice && /^[A-Za-z0-9._-]{1,64}$/.test(urlDevice)) {
    boundDeviceId = urlDevice;
    $('device-id').value = urlDevice;
    if ($('bound-device-id')) $('bound-device-id').textContent = urlDevice;
  }
  const urlMachineToken = params.get('machine_token');
  if (urlMachineToken && /^[a-f0-9]{16,64}$/i.test(urlMachineToken)) {
    boundMachineToken = urlMachineToken.toLowerCase();
    if ($('bound-machine-token')) $('bound-machine-token').textContent = boundMachineToken;
  }
  const urlPqcFp = params.get('pqc_fp');
  if (urlPqcFp && /^mlkem768_[a-f0-9]{16,32}$/i.test(urlPqcFp)) {
    boundPqcFp = urlPqcFp.toLowerCase();
    if ($('bound-pqc-fp')) $('bound-pqc-fp').textContent = boundPqcFp;
  }
  const urlPoolToken = params.get('pool_token');
  if (urlPoolToken && /^[A-Za-z0-9._:-]{16,4096}$/.test(urlPoolToken)) {
    if ($('returned-pool-token')) $('returned-pool-token').textContent = urlPoolToken;
    if ($('pool-return-box')) $('pool-return-box').hidden = false;
  }

  // Decrypt & verify PQC-encrypted URL fragment (#pqc_box=...) natively via WebCrypto
  const hashParams = new URLSearchParams(window.location.hash.replace(/^#/, ''));
  const pqcBox = hashParams.get('pqc_box');
  if (pqcBox) {
    openPqcFragmentBox(pqcBox).then(pqcData => {
      boundPqcVerified = true;
      if (pqcData.device_id && /^psd_[a-f0-9]{16}$/.test(pqcData.device_id)) {
        boundDeviceId = pqcData.device_id;
        $('device-id').value = boundDeviceId;
        if ($('bound-device-id')) $('bound-device-id').textContent = boundDeviceId;
      }
      if (pqcData.machine_token && /^[a-f0-9]{16,64}$/i.test(pqcData.machine_token)) {
        boundMachineToken = pqcData.machine_token.toLowerCase();
        if ($('bound-machine-token')) $('bound-machine-token').textContent = boundMachineToken;
      }
      if (pqcData.pqc_pub_fp && /^mlkem768_[a-f0-9]{16,32}$/i.test(pqcData.pqc_pub_fp)) {
        boundPqcFp = pqcData.pqc_pub_fp.toLowerCase();
        if ($('bound-pqc-fp')) $('bound-pqc-fp').textContent = boundPqcFp;
      }
      if (typeof pqcData.client_mlkem768_pub === 'string' && /^[A-Za-z0-9_-]{1000,2048}$/.test(pqcData.client_mlkem768_pub)) {
        boundClientMlkemPub = pqcData.client_mlkem768_pub;
      }
      if (pqcData.plan && Object.prototype.hasOwnProperty.call(PLANS, pqcData.plan)) {
        selectPlan(pqcData.plan);
      }
      if ($('bound-pqc-status')) {
        $('bound-pqc-status').textContent = `PQC Verified (${pqcData.pqc_suite || 'ML-KEM-768+AES-256-GCM'} + HMAC-SHA-256)`;
      }
      if (window.history && window.history.replaceState) {
        window.history.replaceState(null, '', window.location.pathname + window.location.search);
      }
      updateSummary();
    }).catch(() => {
      if ($('bound-pqc-status')) {
        $('bound-pqc-status').textContent = 'PQC Verification Failed (ข้อมูลเข้ารหัสไม่ถูกต้อง)';
      }
    });
  } else if (boundDeviceId && boundMachineToken && $('bound-pqc-status')) {
    $('bound-pqc-status').textContent = 'TLS 1.3 Transport Bound (เปิดจากแอป v1.1.2+ เพื่อรับ PQC Box)';
  }
  setActiveMethodTab(params.get('method') === 'promptpay' ? 'promptpay' : params.get('method') === 'bank' ? 'bank' : 'card');
  const urlSource = params.get('source');
  const urlVersion = params.get('v');
  if (urlSource === 'pasadhi-work') {
    const verText = urlVersion && /^[0-9.]{1,16}$/.test(urlVersion) ? ` v${urlVersion}` : '';
    $('source-banner').textContent = `Connected from PASADHI Work${verText}` + (boundDeviceId ? ` · ${boundDeviceId}` : '');
    $('source-banner').hidden = false;
  }

  // Event listeners
  document.querySelectorAll('.plan-card').forEach(card => {
    card.addEventListener('click', () => {
      customThb = null;
      $('custom-thb').value = '';
      selectPlan(card.dataset.plan);
    });
  });

  $('apply-custom').addEventListener('click', () => {
    const val = Math.round(Number($('custom-thb').value));
    if (!Number.isFinite(val) || val < 100 || val > 500000) {
      setStatus(lang === 'th' ? 'กรุณาระบุจำนวนเงินระหว่าง ฿100 ถึง ฿500,000' : 'Enter an amount between ฿100 and ฿500,000.', false);
      return;
    }
    customThb = val;
    selectPlan('custom');
    setStatus('', true);
  });

  $('need-tax-invoice').addEventListener('change', () => {
    $('tax-fields').hidden = !$('need-tax-invoice').checked;
    updateSummary();
  });

  document.querySelectorAll('.method-tab').forEach(tab => {
    tab.addEventListener('click', () => {
      activeMethod = tab.dataset.method;
      document.querySelectorAll('.method-tab').forEach(t => {
        const on = t === tab;
        t.classList.toggle('active', on);
        t.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      $('pane-promptpay').hidden = activeMethod !== 'promptpay';
      $('pane-bank').hidden = activeMethod !== 'bank';
      $('pane-card').hidden = activeMethod !== 'card';
      $('slip-section').hidden = activeMethod === 'card';
    });
  });

  document.querySelectorAll('[data-copy]').forEach(btn => {
    btn.addEventListener('click', async () => {
      const target = $(btn.dataset.copy);
      if (!target) return;
      const orig = btn.textContent;
      try {
        await navigator.clipboard.writeText(target.textContent.trim());
        btn.textContent = lang === 'th' ? 'คัดลอกแล้ว' : 'Copied';
        setTimeout(() => { btn.textContent = orig; }, 1600);
      } catch { /* ignore clipboard errors */ }
    });
  });

  $('slip-file').addEventListener('change', () => {
    const file = $('slip-file').files?.[0];
    if (!file) { $('slip-info').textContent = ''; return; }
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) {
      $('slip-file').value = '';
      $('slip-info').textContent = lang === 'th' ? 'รองรับเฉพาะไฟล์ PNG, JPG หรือ WebP' : 'Only PNG, JPG, or WebP images are supported.';
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      $('slip-file').value = '';
      $('slip-info').textContent = lang === 'th' ? 'ไฟล์สลิปต้องมีขนาดไม่เกิน 5 MB' : 'Slip image must be 5 MB or smaller.';
      return;
    }
    $('slip-info').textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
  });

  $('copy-summary-btn').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(buildOrderSummaryText());
      setStatus(lang === 'th' ? `คัดลอกสรุปคำสั่งซื้อ (${orderRef}) แล้ว สามารถส่งพร้อมสลิปให้ทีมงานได้ทันที` : `Copied order summary (${orderRef}).`, true);
    } catch {
      setStatus(lang === 'th' ? 'ไม่สามารถคัดลอกอัตโนมัติได้ กรุณาบันทึกหน้าจอสรุปรายการ' : 'Clipboard unavailable.', false);
    }
  });

  $('payment-form').addEventListener('submit', async event => {
    event.preventDefault();
    if (freeTestingMode) {
      setStatus(lang === 'th' ? 'ช่วงทดสอบเปิดให้ใช้งานฟรีทั้งหมด — ปิดการชำระเงินชั่วคราวจนกว่าจะมีการแจ้งอัปเดต' : 'Purchases are paused during Free Beta testing.', true);
      return;
    }
    const email = $('buyer-email').value.trim();
    const name = $('buyer-name').value.trim();
    const phone = $('buyer-phone').value.trim();
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setStatus(lang === 'th' ? 'กรุณากรอกอีเมลให้ถูกต้อง' : 'Please enter a valid email address.', false);
      return;
    }
    if (!name || !phone) {
      setStatus(lang === 'th' ? 'กรุณากรอกชื่อและเบอร์โทรศัพท์ติดต่อ' : 'Please enter your name and contact phone.', false);
      return;
    }
    const needVat = $('need-tax-invoice').checked;
    if (needVat && !/^\d{13}$/.test($('tax-id').value.trim())) {
      setStatus(lang === 'th' ? 'กรุณากรอกเลขประจำตัวผู้เสียภาษี 13 หลัก' : 'Please enter a 13-digit Tax ID.', false);
      return;
    }

    const summary = updateSummary();
    if (typeof cfg.orderEndpoint === 'string' && cfg.orderEndpoint.startsWith('https://')) {
      $('submit-btn').disabled = true;
      try {
        const fd = new FormData();
        fd.append('order_ref', orderRef);
        fd.append('plan', summary.plan);
        fd.append('credits', String(summary.credits));
        fd.append('subtotal_thb', String(summary.thb));
        fd.append('vat_thb', String(summary.vat));
        fd.append('total_thb', String(summary.total));
        fd.append('method', activeMethod);
        fd.append('email', email);
        fd.append('name', name);
        fd.append('phone', phone);
        fd.append('device_id', $('device-id').value.trim());
        fd.append('need_tax_invoice', needVat ? '1' : '0');
        if (needVat) {
          fd.append('tax_name', $('tax-name').value.trim());
          fd.append('tax_id', $('tax-id').value.trim());
          fd.append('tax_address', $('tax-address').value.trim());
        }
        const slip = $('slip-file').files?.[0];
        if (slip) fd.append('slip', slip);
        const resp = await fetch(cfg.orderEndpoint, {method: 'POST', body: fd, credentials: 'omit'});
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        setStatus(lang === 'th' ? `ส่งคำสั่งซื้อ ${orderRef} เรียบร้อยแล้ว ทีมงานจะยืนยันเครดิตทางอีเมล ${email}` : `Order ${orderRef} submitted. Credits will be confirmed via ${email}.`, true);
      } catch (err) {
        setStatus((lang === 'th' ? 'ส่งคำสั่งซื้อไม่สำเร็จ: ' : 'Submission failed: ') + err.message, false);
      } finally {
        $('submit-btn').disabled = false;
      }
    } else {
      try { await navigator.clipboard.writeText(buildOrderSummaryText()); } catch { /* ignore */ }
      const mailSubject = encodeURIComponent(`PASADHI Credit Order ${orderRef} (${formatThb(summary.total)})`);
      const mailBody = encodeURIComponent(buildOrderSummaryText() + '\n\n(กรุณาแนบสลิปการโอนเงินในอีเมลนี้)');
      setStatus(
        lang === 'th'
          ? `สร้างคำสั่งซื้อ ${orderRef} และคัดลอกสรุปแล้ว — ส่งสลิปพร้อมรหัสอ้างอิงมาที่ ${cfg.supportEmail}`
          : `Order ${orderRef} prepared & copied — send your slip to ${cfg.supportEmail}.`,
        true,
      );
      window.location.href = `mailto:${cfg.supportEmail}?subject=${mailSubject}&body=${mailBody}`;
    }
  });

  $('lang-toggle').addEventListener('click', () => {
    lang = lang === 'th' ? 'en' : 'th';
    applyLanguage();
  });

  applyLanguage();
})();
