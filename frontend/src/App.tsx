import { useEffect, useState } from "react";
import { CalendarDays, Clock, Folder, House, LayoutGrid, ListTodo, PanelLeft, Settings, Shield } from "lucide-react";
import { Button } from "./components/ui/button";
import { LoginPanel, ProfileControl, useIdentity } from "./Identity";
import { UserAdmin } from "./UserAdmin";
import { AccessAdmin } from "./AccessAdmin";
import { useTranslation } from "react-i18next";
import "./i18n";
const themes = ["synthwave", "light", "dark", "hybrid"] as const;
type Theme = typeof themes[number];
const nav = [
  ["home", House], ["projects", Folder], ["issues", ListTodo],
  ["boards", LayoutGrid], ["calendar", CalendarDays], ["time", Clock], ["settings", Settings],
] as const;
function readPreference(key: string): string | null {
  try { return localStorage.getItem(key); } catch { return null; }
}
function persistPreference(key: string, value: string) {
  try { localStorage.setItem(key, value); } catch { /* private browsing */ }
}
function initialTheme(): Theme {
  const value = readPreference("redai.theme");
  return themes.find(t => t === value) ?? "synthwave";
}

export function App() {
  const [theme, setTheme] = useState(initialTheme);
  const [view, setView] = useState<"home" | "admin">("home");
  const [adminTab, setAdminTab] = useState<"users" | "group" | "role">("users");
  const { auth, authenticated, signedOut } = useIdentity();
  const adminUser = auth.kind === "authenticated" && auth.user.is_admin ? auth.user : null;
  const adminView = view === "admin" && adminUser !== null;
  const { t, i18n } = useTranslation();
  const locale = i18n.resolvedLanguage ?? "en";
  const [collapsed, setCollapsed] = useState(() => window.matchMedia("(max-width: 640px)").matches);
  const [status, setStatus] = useState<"checking" | "live" | "offline">("checking");
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    persistPreference("redai.theme", theme);
  }, [theme]);
  useEffect(() => {
    document.documentElement.lang = locale;
    persistPreference("redai.locale", locale);
  }, [locale]);
  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/v1/health/live", { signal: controller.signal })
      .then(async r => {
        if (!r.ok) throw new Error("API unavailable");
        const body: unknown = await r.json();
        if (typeof body !== "object" || body === null || !("status" in body) || body.status !== "ok") {
          throw new Error("Invalid health response");
        }
        setStatus("live");
      })
      .catch(() => { if (!controller.signal.aborted) setStatus("offline"); });
    return () => controller.abort();
  }, []);
  return (
    <div className="flex min-h-screen">
      <aside className={`sidebar shrink-0 border-r border-[var(--border)] p-3 ${collapsed ? "w-16" : "w-56"}`}>
        <div className="mb-7 flex items-center gap-2 px-2 py-2 font-bold">
          <span className="brand rounded-md px-2 py-1">R</span>{!collapsed && "RedAI"}
        </div>
        <nav aria-label={t("navigation")} className="space-y-1">
          {nav.map(([key, Icon]) => key === "home" ? (
            <button key={key} type="button" className={`flex w-full items-center gap-3 rounded-md px-2 py-2 text-sm ${!adminView ? "nav-active" : "opacity-80"}`} title={t(key)} aria-current={!adminView ? "page" : undefined} onClick={() => setView("home")}>
              <Icon size={18} aria-hidden />{!collapsed && t(key)}
            </button>
          ) : (
            <div key={key} className={`flex items-center gap-3 rounded-md px-2 py-2 text-sm opacity-80`} title={t(key)}>
              <Icon size={18} aria-hidden />{!collapsed && t(key)}
            </div>
          ))}
          {adminUser && <button type="button" className={`flex w-full items-center gap-3 rounded-md px-2 py-2 text-sm ${adminView ? "nav-active" : "opacity-80"}`} title={t("adminSection")} aria-label={t("adminSection")} aria-current={adminView ? "page" : undefined} onClick={() => setView("admin")}>
            <Shield size={18} aria-hidden />{!collapsed && t("adminSection")}
          </button>}
        </nav>
      </aside>
      <main className="min-w-0 flex-1">
        <header className="surface flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border)] px-4 py-3">
          <div className="flex items-center gap-3">
            <Button variant="outline" type="button" aria-label={t("collapse")} aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}><PanelLeft size={17} /></Button>
            <span className="text-sm">RedAI / {t(adminView ? "adminSection" : "home")}</span>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2 text-sm"><label htmlFor="redai-language">{t("language")}</label><select id="redai-language" value={locale} onChange={e => { void i18n.changeLanguage(e.target.value); }}><option value="en">EN</option><option value="ru">RU</option><option value="lv">LV</option></select></div>
            <div className="flex items-center gap-2 text-sm"><label htmlFor="redai-theme">{t("theme")}</label><select id="redai-theme" value={theme} onChange={e => setTheme(e.target.value as Theme)}>{themes.map(v => <option key={v} value={v}>{t(v)}</option>)}</select></div>
            {auth.kind === "authenticated" && <ProfileControl user={auth.user} onLogout={() => { setView("home"); setAdminTab("users"); signedOut(); }} />}
          </div>
        </header>
        <section className="p-5">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <h1 className="text-2xl font-semibold">{t(adminView ? "adminSection" : "foundation")}</h1>
            <span role="status" className="rounded-full border border-[var(--border)] px-3 py-1 text-xs">{t(status)}</span>
          </div>
          {auth.kind === "checking" && <p>{t("checkingIdentity")}</p>}
          {auth.kind === "unavailable" && <p role="alert">{t("identityUnavailable")}</p>}
          {auth.kind === "anonymous" && <LoginPanel onLogin={authenticated} />}
          {adminView && adminUser && <div className="space-y-4">
            <nav aria-label={t("adminSection")} className="flex flex-wrap gap-2">
              {(["users", "group", "role"] as const).map(tab => <Button key={tab} type="button" variant={adminTab === tab ? "default" : "outline"} aria-pressed={adminTab === tab} onClick={() => setAdminTab(tab)}>{t(tab === "users" ? "adminUsers" : tab === "group" ? "accessGroups" : "accessRoles")}</Button>)}
            </nav>
            {adminTab === "users" ? <UserAdmin actorId={adminUser.id} /> : <AccessAdmin key={adminTab} kind={adminTab} />}
          </div>}
          {auth.kind === "authenticated" && !adminView && <div className="surface rounded-lg border border-[var(--border)]">
            <div className="flex flex-wrap gap-5 border-b border-[var(--border)] px-4 py-3 text-sm">
              {[t("table"),t("kanban"),t("gantt"),t("calendar")].map(v => <span className="opacity-80" key={v}>{v}</span>)}
            </div>
            <div className="flex min-h-72 flex-col items-center justify-center gap-2 px-5 text-center">
              <ListTodo size={34} aria-hidden className="text-[var(--accent)]" />
              <h2 className="font-semibold">{t("empty")}</h2>
              <p className="max-w-md text-sm text-[var(--muted-foreground)]">{t("detail")}</p>
            </div>
          </div>}
        </section>
      </main>
    </div>
  );
}
