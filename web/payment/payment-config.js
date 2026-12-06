/**
 * PASADHI Global Center Payment Configuration
 * Edit these merchant details BEFORE uploading web/payment/ to:
 *   https://campong.co.th/project/pasadhi/payment/
 *
 * SECURITY NOTE:
 * - Never put secret API keys (Stripe secret, Omise secret, DB tokens) in this file.
 * - Only public merchant display info and HTTPS server endpoints belong here.
 */
window.PASADHI_PAYMENT_CONFIG = {
  merchantName: 'PASADHI Global Center (กรอกชื่อบัญชี / บริษัทก่อนอัปโหลด)',
  promptPayId: '000-000-0000',
  promptPayQrImage: './qr-promptpay.png',
  bankName: 'ธนาคารกสิกรไทย (แก้ไขตามบัญชีจริง)',
  bankAccountName: 'ชื่อบัญชีผู้รับเงิน (แก้ไขก่อนอัปโหลด)',
  bankAccountNo: '000-0-00000-0',
  supportEmail: 'hello@pasadhi.tech',
  lineOaUrl: '',
  // Optional HTTPS backend endpoint to receive FormData (order JSON + slip image).
  // Leave empty ('') to run in zero-backend manual confirmation mode (copy summary / email / LINE).
  orderEndpoint: '',
  // Optional HTTPS server-side Checkout Session endpoint (e.g., Omise / Stripe / 2C2P).
  // Must be https:// on your own domain.
  gatewayCheckoutEndpoint: '',
};
