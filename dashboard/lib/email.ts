import { Resend } from "resend";

const RESEND_API_KEY = process.env.RESEND_API_KEY;
const RESEND_FROM = process.env.RESEND_FROM ?? "CapTrader <noreply@example.com>";

let cached: Resend | null = null;
function client(): Resend {
  if (!RESEND_API_KEY) throw new Error("RESEND_API_KEY not set");
  if (!cached) cached = new Resend(RESEND_API_KEY);
  return cached;
}

const SUBJECT = "Sign in to CapTrader";

const renderHtml = (url: string): string => `
  <div style="font-family: monospace; padding: 1.5rem; background: #14140f; color: #c9c6bd;">
    <p style="margin: 0 0 1rem;">&gt; CAPTRADER · sign-in link</p>
    <p style="margin: 0 0 1rem;">Click within 5 minutes:</p>
    <p>
      <a href="${url}" style="color: #d4af37; text-decoration: underline;">${url}</a>
    </p>
    <p style="margin: 1rem 0 0; color: #6b7a8f; font-size: 0.8rem;">
      If you didn't request this, ignore the email.
    </p>
  </div>
`;

const renderText = (url: string): string =>
  `> CAPTRADER · sign-in link\n\nClick within 5 minutes:\n${url}\n\nIf you didn't request this, ignore.`;

export async function sendMagicLink(email: string, url: string): Promise<void> {
  await client().emails.send({
    from: RESEND_FROM,
    to: [email],
    subject: SUBJECT,
    html: renderHtml(url),
    text: renderText(url),
  });
}
