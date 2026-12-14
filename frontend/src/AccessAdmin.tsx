import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "./components/ui/button";

type Kind = "group" | "role";
type Definition = { id: string; kind: Kind; name: string; revision: number; member_ids: string[]; permissions: string[] };
type User = { id: string; display_name: string; email: string; is_active: boolean };
type Page<T> = { items: T[]; next_offset: number | null };
const permissions = [
  "project.view", "project.edit", "project.members.manage", "issue.view",
  "issue.create", "issue.edit", "issue.comment", "issue.transition",
  "issue.attach", "time.log", "time.view",
] as const;
const field = "w-full rounded-md border border-border bg-background px-3 py-2";
const endpoint = "/api/v1/admin/access/";

async function failure(response: Response) {
  if (response.status === 401 || response.status === 403) return "adminAccessDenied";
  if (response.status === 422) return "accessInvalid";
  try {
    const data: unknown = await response.json();
    if (typeof data === "object" && data !== null && "detail" in data && data.detail === "duplicate_name")
      return "accessDuplicate";
  } catch { /* no raw server response in UI */ }
  return response.status === 409 || response.status === 404 ? "adminStale" : "adminError";
}

export function AccessAdmin({ kind }: { kind: Kind }) {
  const { t } = useTranslation();
  const [offset, setOffset] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const [page, setPage] = useState<Page<Definition> | null>(null);
  const [error, setError] = useState("");
  const [denied, setDenied] = useState(false);
  const [busy, setBusy] = useState(false);
  const [editor, setEditor] = useState<Definition | "new" | null>(null);
  const [name, setName] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [userOffset, setUserOffset] = useState(0);
  const [users, setUsers] = useState<Page<User> | null>(null);
  const [userError, setUserError] = useState("");
  const [notice, setNotice] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    setPage(null);
    setError("");
    fetch(endpoint + kind + "?offset=" + offset, { cache: "no-store", signal: controller.signal })
      .then(async response => {
        if (!response.ok) {
          const message = await failure(response);
          if (!controller.signal.aborted) {
            setError(message);
            setDenied(response.status === 401 || response.status === 403);
          }
          return;
        }
        const data = await response.json() as Page<Definition>;
        if (!controller.signal.aborted) { setDenied(false); setPage(data); }
      })
      .catch(() => { if (!controller.signal.aborted) setError("adminError"); });
    return () => controller.abort();
  }, [kind, offset, refresh]);
  useEffect(() => {
    if (kind !== "group" || !editor || denied) return;
    const controller = new AbortController();
    setUsers(null);
    setUserError("");
    fetch("/api/v1/admin/users?offset=" + userOffset + "&limit=50", { cache: "no-store", signal: controller.signal })
      .then(async response => {
        if (!response.ok) {
          const message = await failure(response);
          if (!controller.signal.aborted) {
            setUserError(message);
            if (response.status === 401 || response.status === 403) {
              setDenied(true); setPage(null); setEditor(null); setSelected([]); setError(message);
            }
          }
          return;
        }
        const data = await response.json() as Page<User>;
        if (!controller.signal.aborted) setUsers(data);
      })
      .catch(() => { if (!controller.signal.aborted) setUserError("adminError"); });
    return () => controller.abort();
  }, [kind, editor, userOffset, denied]);
  function open(item: Definition | "new") {
    setEditor(item);
    setName(item === "new" ? "" : item.name);
    setSelected(item === "new" ? [] : kind === "group" ? item.member_ids : item.permissions);
    setUserOffset(0); setError(""); setNotice(false);
  }
  function toggle(value: string) {
    setSelected(current => current.includes(value) ? current.filter(v => v !== value) : [...current, value]);
  }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editor || busy || denied) return;
    setBusy(true); setError("");
    const creating = editor === "new";
    const payload = {
      name, member_ids: kind === "group" ? selected : [], permissions: kind === "role" ? selected : [],
      ...(creating ? {} : { revision: editor.revision }),
    };
    try {
      const response = await fetch(endpoint + kind + (creating ? "" : "/" + editor.id), {
        method: creating ? "POST" : "PUT", cache: "no-store",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      if (!response.ok) {
        setError(await failure(response));
        if (response.status === 401 || response.status === 403) {
          setDenied(true); setPage(null); setEditor(null); setSelected([]);
        }
        return;
      }
      setEditor(null); setSelected([]); setNotice(true);
      if (creating) setOffset(0);
      setRefresh(current => current + 1);
    } catch { setError("adminError"); }
    finally { setBusy(false); }
  }
  return <section className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 className="text-xl font-semibold">{t(kind === "group" ? "accessGroups" : "accessRoles")}</h2>
        <p className="text-sm text-[var(--muted-foreground)]">{t(kind === "group" ? "accessGroupsHint" : "accessRolesHint")}</p>
      </div>
      <div className="flex gap-2">
        <Button type="button" variant="outline" disabled={busy} onClick={() => { setEditor(null); setRefresh(v => v + 1); }}>{t("adminRefresh")}</Button>
        {page && !denied && <Button type="button" disabled={busy} onClick={() => open("new")}>{t(kind === "group" ? "accessNewGroup" : "accessNewRole")}</Button>}
      </div>
    </div>
    {error && <p role="alert">{t(error)}</p>}
    {notice && <p role="status">{t("accessSaved")}</p>}
    {!page && !error && <p>{t("adminLoading")}</p>}
    {page && !denied && <div className="surface rounded-lg border border-border overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead><tr className="border-b border-border">
          <th scope="col" className="p-3">{t("adminName")}</th>
          <th scope="col" className="p-3">{t(kind === "group" ? "accessMembers" : "accessPermissions")}</th>
          <th scope="col" className="p-3">{t("adminActions")}</th>
        </tr></thead>
        <tbody>{page.items.map(item => <tr key={item.id} className="border-b border-border">
          <td className="p-3">{item.name}</td>
          <td className="p-3">{kind === "group" ? item.member_ids.length : item.permissions.length}</td>
          <td className="p-3"><Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => open(item)}>{t("adminEdit")}</Button></td>
        </tr>)}</tbody>
      </table>
      {!page.items.length && <p className="p-3">{t("accessEmpty")}</p>}
      <div className="flex justify-end gap-2 p-3">
        <Button type="button" variant="outline" disabled={offset === 0 || busy} onClick={() => { setEditor(null); setOffset(Math.max(0, offset - 25)); }}>{t("adminPrevious")}</Button>
        <Button type="button" variant="outline" disabled={page.next_offset === null || busy} onClick={() => { if (page.next_offset !== null) { setEditor(null); setOffset(page.next_offset); } }}>{t("adminNext")}</Button>
      </div>
    </div>}
    {editor && !denied && <form className="surface space-y-4 rounded-lg border border-border p-5" onSubmit={save}>
      <h3 className="font-semibold">{t(editor === "new" ? kind === "group" ? "accessNewGroup" : "accessNewRole" : "adminEdit")}</h3>
      <div><label htmlFor="access-name">{t("adminName")}</label>
        <input id="access-name" className={field} required maxLength={100} disabled={busy} value={name} onChange={event => setName(event.target.value)} />
      </div>
      {kind === "role" ? <fieldset className="space-y-2" disabled={busy}>
        <legend className="mb-2 font-medium">{t("accessPermissions")}</legend>
        {permissions.map(key => <label key={key} className="flex gap-2 items-center">
          <input type="checkbox" checked={selected.includes(key)} onChange={() => toggle(key)} />
          {t("permission_" + key, { defaultValue: key, keySeparator: false })}
        </label>)}
      </fieldset> : <fieldset className="space-y-2" disabled={busy}>
        <legend className="mb-2 font-medium">{t("accessMembers")} ({selected.length}/250)</legend>
        {userError && <p role="alert">{t(userError)}</p>}
        {users?.items.map(user => <label key={user.id} className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={selected.includes(user.id)} disabled={selected.length >= 250 && !selected.includes(user.id)} onChange={() => toggle(user.id)} />
          {user.display_name} ({user.email}){!user.is_active && " — " + t("adminInactive")}
        </label>)}
        <div className="flex gap-2">
          <Button type="button" variant="outline" disabled={userOffset === 0 || busy} onClick={() => setUserOffset(v => Math.max(0, v - 50))}>{t("adminPrevious")}</Button>
          <Button type="button" variant="outline" disabled={!users || users.next_offset === null || busy} onClick={() => { if (users?.next_offset != null) setUserOffset(users.next_offset); }}>{t("adminNext")}</Button>
          <Button type="button" variant="outline" disabled={busy} onClick={() => setSelected([])}>{t("accessClearMembers")}</Button>
        </div>
      </fieldset>}
      <div className="flex gap-2">
        <Button type="submit" disabled={busy}>{t("adminSave")}</Button>
        <Button type="button" variant="outline" disabled={busy} onClick={() => { setEditor(null); setSelected([]); setError(""); }}>{t("adminCancel")}</Button>
      </div>
    </form>}
  </section>;
}
