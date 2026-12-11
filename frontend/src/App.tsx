import { useEffect, useState } from "react";
import { CalendarDays, Clock, Folder, House, LayoutGrid, ListTodo, PanelLeft, Settings } from "lucide-react";
import { Button } from "./components/ui/button";
import en from "./locales/en.json";
import ru from "./locales/ru.json";
import lv from "./locales/lv.json";

const messages = { en, ru, lv };
const themes = ["synthwave", "light", "dark", "hybrid"] as const;
type Theme = typeof themes[number];
type Locale = keyof typeof messages;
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
function initialLocale(): Locale {
  const value = readPreference("redai.locale");
  return value === "ru" || value === "lv" ? value : "en";
}

export function App() {
  const [theme, setTheme] = useState(initialTheme);
  const [locale, setLocale] = useState(initialLocale);
  const [collapsed, setCollapsed] = useState(false);
  const [status, setStatus] = useState<"checking" | "live" | "offline">("checking");
  const t = messages[locale];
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
        <nav aria-label={t.projects} className="space-y-1">
          {nav.map(([key, Icon]) => (
            <div key={key} className={`flex items-center gap-3 rounded-md px-2 py-2 text-sm ${key === "home" ? "nav-active" : "opacity-60"}`} title={t[key]}>
              <Icon size={18} aria-hidden />{!collapsed && t[key]}
            </div>
          ))}
        </nav>
      </aside>
      <main className="min-w-0 flex-1">
        <header className="surface flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border)] px-4 py-3">
          <div className="flex items-center gap-3">
            <Button aria-label={t.collapse} aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}><PanelLeft size={17} /></Button>
            <span className="text-sm">RedAI / {t.home}</span>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <label className="text-sm">{t.language} <select value={locale} onChange={e => setLocale(e.target.value as Locale)}><option value="en">EN</option><option value="ru">RU</option><option value="lv">LV</option></select></label>
            <label className="text-sm">{t.theme} <select value={theme} onChange={e => setTheme(e.target.value as Theme)}>{themes.map(v => <option key={v} value={v}>{t[v]}</option>)}</select></label>
          </div>
        </header>
        <section className="p-5">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <h1 className="text-2xl font-semibold">{t.foundation}</h1>
            <span role="status" className="rounded-full border border-[var(--border)] px-3 py-1 text-xs">{t[status]}</span>
          </div>
          <div className="surface rounded-lg border border-[var(--border)]">
            <div className="flex flex-wrap gap-5 border-b border-[var(--border)] px-4 py-3 text-sm">
              {[t.table,t.kanban,t.gantt,t.calendar].map(v => <span className="opacity-60" key={v}>{v}</span>)}
            </div>
            <div className="flex min-h-72 flex-col items-center justify-center gap-2 px-5 text-center">
              <ListTodo size={34} aria-hidden className="text-[var(--accent)]" />
              <h2 className="font-semibold">{t.empty}</h2>
              <p className="max-w-md text-sm text-[var(--muted-foreground)]">{t.detail}</p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
