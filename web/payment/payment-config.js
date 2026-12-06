/**
 * PASADHI Global Center Payment Configuration
 * Edit these merchant details BEFORE uploading web/payment/ to:
 *   https://campong.co.th/projects/pasadhi/payment/
 *
 * SECURITY NOTE:
 * - Never put secret API keys (Stripe secret, Omise secret, DB tokens) in this file.
 * - Only public merchant display info and HTTPS server endpoints belong here.
 */
window.PASADHI_PAYMENT_CONFIG = {
  // Set to false when ready to open live credit purchases after Free Beta testing.
  freeTestingMode: true,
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
  // Official PASADHI Stripe Recurring Monthly Subscription Product IDs (1 unit = 1 Credit):
  stripeProducts: {
    starter: 'prod_VlGaS1DOQYQZ2G',     // ฿300 / month · 300 Credits (units)
    pro: 'prod_VlGb0QJ3ibquPl',         // ฿1,490 / month · 1,640 Credits (units)
    team: 'prod_VlGdvc2x7541d1',        // ฿4,900 / month · 5,880 Credits (units)
    enterprise: 'prod_VlGh8rH7xwcYMS',  // ฿18,900 / month · 24,570 Credits (units)
  },
  // Paste your 4 Stripe Payment Link URLs (https://buy.stripe.com/...) from Stripe Dashboard:
  // Product -> Pricing -> "..." -> Create payment link
  stripePaymentLinks: {
    starter: '',
    pro: '',
    team: '',
    enterprise: '',
  },
};
