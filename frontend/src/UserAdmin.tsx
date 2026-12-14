import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "./components/ui/button";

type ManagedUser = {
  id: string;
  email: string;
  display_name: string;
  is_admin: boolean;
  is_active: boolean;
  revision: number;
};
type UserPage = { items: ManagedUser[]; next_offset: number | null };
type FormState = { email: string; display_name: string; is_admin: boolean; is_active: boolean; password: string };
const emptyForm = (): FormState => ({ email: "", display_name: "", is_admin: false, is_active: true, password: "" });
const fieldStyle = "w-full rounded-md border border-border bg-background px-3 py-2";
const endpoint = "/api/v1/admin/users";
const pageSize = 50;
const errorKeys: Record<string, string> = {
  unauthorized: "adminAccessDenied",
  admin_required: "adminAccessDenied",
  origin_denied: "adminAccessDenied",
  self_management_denied: "adminSelfDenied",
  duplicate_email: "adminDuplicate",
  stale_revision: "adminStale",
  user_not_found: "adminStale",
  invalid_user_input: "adminInvalid",
  "Invalid request": "adminInvalid",
  try_later: "tryLater",
  identity_unavailable: "identityUnavailable",
};
async function errorKey(response: Response): Promise<string> {
  try {
    const data: unknown = await response.json();
    if (typeof data === "object" && data !== null && "detail" in data && typeof data.detail === "string")
      return Object.hasOwn(errorKeys, data.detail) ? (errorKeys[data.detail] ?? "adminError") : "adminError";
  } catch { /* do not display untrusted server body */ }
  return response.status === 401 || response.status === 403 ? "adminAccessDenied" : "adminError";
}

export function UserAdmin({ actorId }: { actorId: string }) {
  const { t } = useTranslation();
  const [offset, setOffset] = useState(0);
  const [reload, setReload] = useState(0);
  const [page, setPage] = useState<UserPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);
  const [listError, setListError] = useState<string | null>(null);
  const [editor, setEditor] = useState<ManagedUser | "new" | null>(null);
  const [form, setForm] = useState<FormState>(emptyForm);
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [notice, setNotice] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setListError(null);
    setPage(null);
    fetch(endpoint + "?offset=" + offset + "&limit=" + pageSize, { cache: "no-store", signal: controller.signal })
      .then(async response => {
        if (!response.ok) {
          const key = await errorKey(response);
          if (!controller.signal.aborted) {
            setDenied(response.status === 401 || response.status === 403);
            setListError(key);
          }
          return;
        }
        const data = await response.json() as UserPage;
        if (!controller.signal.aborted) {
          setDenied(false);
          setPage(data);
        }
      })
      .catch(() => { if (!controller.signal.aborted) setListError("adminError"); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [offset, reload]);

  function openEditor(user: ManagedUser | "new") {
    setEditor(user);
    setForm(user === "new" ? emptyForm() : {
      email: user.email, display_name: user.display_name, is_admin: user.is_admin, is_active: user.is_active, password: "",
    });
    setShowPassword(false);
    setFormError(null);
    setNotice(false);
  }
  function closeEditor() {
    setEditor(null);
    setForm(emptyForm());
    setShowPassword(false);
    setFormError(null);
  }
  function generatePassword() {
    const bytes = crypto.getRandomValues(new Uint8Array(24));
    setForm(current => ({ ...current, password: Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("") }));
    setShowPassword(true);
  }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editor || busy || denied) return;
    if ((editor === "new" || form.password !== "") && form.password.length < 15) {
      setFormError("adminPasswordHint");
      return;
    }
    const { password, ...metadata } = form;
    const creating = editor === "new";
    const payload = creating ? { ...metadata, password } : {
      ...metadata, revision: editor.revision, ...(password ? { password } : {}),
    };
    setBusy(true);
    setFormError(null);
    try {
      const response = await fetch(creating ? endpoint : endpoint + "/" + editor.id, {
        method: creating ? "POST" : "PUT", headers: { "Content-Type": "application/json" },
        cache: "no-store", body: JSON.stringify(payload),
      });
      if (!response.ok) {
        const key = await errorKey(response);
        setFormError(key);
        if (response.status === 401 || response.status === 403) {
          setDenied(true);
          setPage(null);
          setListError(key);
          closeEditor();
        }
        return;
      }
      closeEditor();
      setNotice(true);
      if (creating) setOffset(0);
      setReload(value => value + 1);
    } catch {
      setFormError("adminError");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">{t("adminUsers")}</h2>
          <p className="text-sm text-[var(--muted-foreground)]">{t("adminUsersHint")}</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" type="button" disabled={loading || busy} onClick={() => setReload(value => value + 1)}>{t("adminRefresh")}</Button>
          {!denied && page && <Button type="button" disabled={busy} onClick={() => openEditor("new")}>{t("adminNew")}</Button>}
        </div>
      </div>
      {listError && <p role="alert" className="rounded border border-border p-3">{t(listError)}</p>}
      {notice && <p role="status">{t("adminSaved")}</p>}
      {loading && <p>{t("adminLoading")}</p>}
      {page && !denied && <div className="surface overflow-x-auto rounded-lg border border-border">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-border text-[var(--muted-foreground)]">
            <tr>{["adminName", "email", "adminRole", "adminState", "adminActions"].map(key =>
              <th key={key} scope="col" className="px-4 py-3 font-medium">{t(key)}</th>)}</tr>
          </thead>
          <tbody>{page.items.map(user => <tr key={user.id} className="border-b border-border last:border-b-0">
            <td className="px-4 py-3 font-medium">{user.display_name}{user.id === actorId && <span className="ml-2 text-xs text-[var(--muted-foreground)]">({t("adminYou")})</span>}</td>
            <td className="px-4 py-3">{user.email}</td>
            <td className="px-4 py-3">{t(user.is_admin ? "administrator" : "adminMember")}</td>
            <td className="px-4 py-3">{t(user.is_active ? "adminActive" : "adminInactive")}</td>
            <td className="px-4 py-3"><Button type="button" variant="outline" size="sm" disabled={busy || user.id === actorId} onClick={() => openEditor(user)}>{t("adminEdit")}</Button></td>
          </tr>)}</tbody>
        </table>
        {!page.items.length && <p className="p-4">{t("adminEmpty")}</p>}
        <div className="flex items-center justify-end gap-3 p-3">
          <Button type="button" variant="outline" size="sm" disabled={offset === 0 || busy} onClick={() => { closeEditor(); setOffset(Math.max(0, offset - pageSize)); }}>{t("adminPrevious")}</Button>
          <span className="text-sm">{Math.floor(offset / pageSize) + 1}</span>
          <Button type="button" variant="outline" size="sm" disabled={page.next_offset === null || busy} onClick={() => { if (page.next_offset !== null) { closeEditor(); setOffset(page.next_offset); } }}>{t("adminNext")}</Button>
        </div>
      </div>}
      {editor && !denied && <div className="surface rounded-lg border border-border p-5">
        <h3 className="mb-4 text-lg font-semibold">{t(editor === "new" ? "adminNew" : "adminEdit")}</h3>
        <form className="max-w-xl space-y-4" onSubmit={save}>
          <div className="space-y-1">
            <label htmlFor="admin-name">{t("adminName")}</label>
            <input id="admin-name" className={fieldStyle} required maxLength={100} value={form.display_name} disabled={busy}
              onChange={event => setForm({ ...form, display_name: event.target.value })} />
          </div>
          <div className="space-y-1">
            <label htmlFor="admin-email">{t("email")}</label>
            <input id="admin-email" className={fieldStyle} type="email" required maxLength={254} value={form.email} disabled={busy}
              onChange={event => setForm({ ...form, email: event.target.value })} />
          </div>
          <div className="space-y-1">
            <label htmlFor="admin-password">{t(editor === "new" ? "password" : "adminNewPassword")}</label>
            <input id="admin-password" className={fieldStyle} type={showPassword ? "text" : "password"}
              autoComplete="new-password" required={editor === "new"} minLength={15} maxLength={256} value={form.password} disabled={busy}
              onChange={event => setForm({ ...form, password: event.target.value })} />
            <p className="text-xs text-[var(--muted-foreground)]">{t("adminPasswordHint")}{editor !== "new" && " " + t("adminPasswordOptional")}</p>
            <div className="flex flex-wrap gap-2">
              <Button type="button" variant="outline" size="sm" disabled={busy} onClick={generatePassword}>{t("adminGenerate")}</Button>
              <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => setShowPassword(value => !value)}>{t(showPassword ? "adminHide" : "adminShow")}</Button>
            </div>
          </div>
          <label className="flex items-center gap-2"><input type="checkbox" checked={form.is_admin} disabled={busy}
            onChange={event => setForm({ ...form, is_admin: event.target.checked })} />{t("adminGlobal")}</label>
          {form.is_admin && <p className="text-xs text-[var(--muted-foreground)]">{t("adminPrivilegeWarning")}</p>}
          <label className="flex items-center gap-2"><input type="checkbox" checked={form.is_active} disabled={busy}
            onChange={event => setForm({ ...form, is_active: event.target.checked })} />{t("adminActive")}</label>
          {formError && <p role="alert">{t(formError)}</p>}
          <div className="flex gap-2"><Button type="submit" disabled={busy}>{t("adminSave")}</Button>
            <Button type="button" variant="outline" disabled={busy} onClick={closeEditor}>{t("adminCancel")}</Button></div>
        </form>
      </div>}
    </section>
  );
}
