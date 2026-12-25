import { Card } from "@/components/Card";
import { LoginForm } from "@/components/LoginForm";
import { SystemFingerprint } from "@/components/SystemFingerprint";

const ERROR_REASONS: Record<string, string> = {
  missing: "No token in link",
  invalid: "Link expired or tampered",
  replay: "Link already used",
};

// SystemFingerprint reads KV per request — needs request-time rendering.
export const dynamic = "force-dynamic";

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ error?: string }>;
}) {
  const { error } = await searchParams;
  const errorLabel = error ? ERROR_REASONS[error] ?? "Auth failed" : null;

  return (
    <div className="mx-auto flex max-w-md flex-col items-center gap-6 py-8 sm:py-12">
      <div className="text-center">
        <h1 className="font-display text-3xl font-semibold text-gray-900 dark:text-gray-50 sm:text-4xl">
          Sign in to CapTrader
        </h1>
        <p className="mt-2 text-sm text-muted">
          Enter your email — we&apos;ll send a magic link.
        </p>
      </div>

      <Card className="w-full">
        {errorLabel && (
          <p
            role="alert"
            className="mb-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-500/10 dark:text-red-300"
          >
            {errorLabel}
          </p>
        )}
        <LoginForm />
        <p className="mt-4 text-xs text-muted">
          You must be on the allowlist. Other addresses get a 200 and no email.
        </p>
      </Card>

      <SystemFingerprint className="border-t border-gray-200 pt-4 dark:border-gray-800" />
    </div>
  );
}
