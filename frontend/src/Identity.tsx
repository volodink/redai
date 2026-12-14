import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "./components/ui/button";

export type Principal = {
  id: string;
  email: string;
  display_name: string;
  is_admin: boolean;
};

type AuthState =
  | { kind: "checking" | "anonymous" | "unavailable" }
  | { kind: "authenticated"; user: Principal };

function isPrincipal(value: unknown): value is Principal {
  return typeof value === "object" && value !== null
    && "id" in value && typeof value.id === "string"
    && "email" in value && typeof value.email === "string"
    && "display_name" in value && typeof value.display_name === "string"
    && "is_admin" in value && typeof value.is_admin === "boolean";
}

export function useIdentity() {
  const [auth, setAuth] = useState<AuthState>({ kind: "checking" });
  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/v1/auth/me", { cache: "no-store", signal: controller.signal })
      .then(async response => {
        if (response.status === 401) {
          setAuth({ kind: "anonymous" });
          return;
        }
        if (!response.ok) throw new Error("Identity unavailable");
        const data: unknown = await response.json();
        if (!isPrincipal(data)) throw new Error("Invalid principal");
        setAuth({ kind: "authenticated", user: data });
      })
      .catch(() => {
        if (!controller.signal.aborted) setAuth({ kind: "unavailable" });
      });
    return () => controller.abort();
  }, []);
  return {
    auth,
    authenticated: (user: Principal) => setAuth({ kind: "authenticated", user }),
    signedOut: () => setAuth({ kind: "anonymous" }),
  };
}

export function LoginPanel({ onLogin }: { onLogin: (user: Principal) => void }) {
  const { t } = useTranslation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<"invalidCredentials" | "tryLater" | "identityUnavailable" | null>(null);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    setPending(true);
    setError(null);
    try {
      const response = await fetch("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        cache: "no-store",
        body: JSON.stringify({ email, password }),
      });
      if (response.status === 401) {
        setError("invalidCredentials");
      } else if (response.status === 429) {
        setError("tryLater");
      } else if (response.ok) {
        const data: unknown = await response.json();
        if (!isPrincipal(data)) throw new Error("Invalid principal");
        onLogin(data);
      } else {
        setError("identityUnavailable");
      }
    } catch {
      setError("identityUnavailable");
    } finally {
      setPassword("");
      setPending(false);
    }
  }

  return (
    <div className="mx-auto mt-12 max-w-md rounded-lg border border-border surface p-6">
      <h2 className="mb-2 text-xl font-semibold">{t("signIn")}</h2>
      <p className="mb-6 text-sm text-[var(--muted-foreground)]">{t("localLoginHint")}</p>
      <form className="space-y-4" onSubmit={submit}>
        <div className="space-y-1">
          <label className="block text-sm" htmlFor="login-email">{t("email")}</label>
          <input id="login-email" type="email" autoComplete="username" required maxLength={254}
            value={email} onChange={event => setEmail(event.target.value)}
            className="w-full rounded-md border border-border bg-background px-3 py-2" />
        </div>
        <div className="space-y-1">
          <label className="block text-sm" htmlFor="login-password">{t("password")}</label>
          <input id="login-password" type="password" autoComplete="current-password" required
            maxLength={256} value={password} onChange={event => setPassword(event.target.value)}
            className="w-full rounded-md border border-border bg-background px-3 py-2" />
        </div>
        {error && <p role="alert" className="text-sm">{t(error)}</p>}
        <Button type="submit" className="w-full" disabled={pending}>
          {pending ? t("signingIn") : t("signIn")}
        </Button>
      </form>
    </div>
  );
}

export function ProfileControl({ user, onLogout }: { user: Principal; onLogout: () => void }) {
  const { t } = useTranslation();
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);
  async function logout() {
    setPending(true);
    setFailed(false);
    try {
      const response = await fetch("/api/v1/auth/logout", { method: "POST", cache: "no-store" });
      if (!response.ok) throw new Error("Logout failed");
      onLogout();
    } catch {
      setFailed(true);
    } finally {
      setPending(false);
    }
  }
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <span className="font-medium">{user.display_name}</span>
      {user.is_admin && <span className="text-xs text-[var(--muted-foreground)]">{t("administrator")}</span>}
      <Button variant="outline" type="button" disabled={pending} onClick={() => void logout()}>
        {t("signOut")}
      </Button>
      {failed && <span role="alert">{t("logoutFailed")}</span>}
    </div>
  );
}
