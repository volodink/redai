import { expect, test } from "@playwright/test";

test("admin creates a group and a project role template", async ({ page }) => {
  const admin = { id: "fixture-admin", display_name: "Admin", email: "admin@example.test", is_admin: true, is_active: true, revision: 1 };
  const member = { id: "fixture-member", display_name: "Member", email: "member@example.test", is_admin: false, is_active: true, revision: 1 };
  const records: Record<string, unknown[]> = { group: [], role: [] };
  await page.route("**/api/v1/health/live", route => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/auth/me", route => route.fulfill({ json: admin }));
  await page.route("**/api/v1/admin/users?*", route => route.fulfill({ json: { items: [admin, member], next_offset: null } }));
  await page.route("**/api/v1/admin/access/*", async route => {
    const kind = new URL(route.request().url()).pathname.split("/").pop()!;
    if (route.request().method() === "GET") {
      await route.fulfill({ json: { items: records[kind], next_offset: null } });
    } else {
      const payload = route.request().postDataJSON();
      if (kind === "group") expect(payload.member_ids).toEqual([member.id]);
      if (kind === "role") expect(payload.permissions).toEqual(["project.view"]);
      const created = { ...payload, id: "fixture-" + kind, kind, revision: 1 };
      records[kind] = [created];
      await route.fulfill({ status: 201, json: created });
    }
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Administration" }).click();
  await page.getByRole("button", { name: "Groups", exact: true }).click();
  await page.getByRole("button", { name: "Create group" }).click();
  await page.getByLabel("Display name", { exact: true }).fill("Engineering");
  await page.getByRole("checkbox", { name: "Member (member@example.test)" }).check();
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("row").filter({ hasText: "Engineering" })).toBeVisible();
  await page.getByRole("button", { name: "Roles", exact: true }).click();
  await page.getByRole("button", { name: "Create role" }).click();
  await page.getByLabel("Display name", { exact: true }).fill("Reader");
  await page.getByRole("checkbox", { name: "View project", exact: true }).check();
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("row").filter({ hasText: "Reader" })).toBeVisible();
});
