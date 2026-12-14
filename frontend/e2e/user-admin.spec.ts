import { expect, test } from "@playwright/test";

const actor = { id: "fixture-admin", email: "admin@example.test", display_name: "Fixture Admin", is_admin: true, is_active: true, revision: 1 };

test("admin creates and blocks a local user", async ({ page }) => {
  let users = [actor];
  await page.route("**/api/v1/health/live", route => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/auth/me", route => route.fulfill({ json: actor }));
  await page.route("**/api/v1/admin/users?*", route => route.fulfill({ json: { items: users, next_offset: null } }));
  await page.route("**/api/v1/admin/users", async route => {
    const { password, ...metadata } = route.request().postDataJSON();
    expect(password.length).toBeGreaterThanOrEqual(15);
    users = [...users, { ...metadata, id: "fixture-member", revision: 1 }];
    await route.fulfill({ status: 201, json: users[1] });
  });
  await page.route("**/api/v1/admin/users/fixture-member", async route => {
    const data = route.request().postDataJSON();
    expect(data.revision).toBe(1);
    expect(data.is_active).toBe(false);
    expect(data.password).toBeUndefined();
    users = [actor, { ...data, id: "fixture-member", revision: 2 }];
    await route.fulfill({ json: users[1] });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Administration" }).click();
  await expect(page.getByRole("heading", { name: "Users", exact: true })).toBeVisible();
  await expect(page.getByRole("row").filter({ hasText: "admin@example.test" }).getByRole("button", { name: "Edit" })).toBeDisabled();
  await page.getByRole("button", { name: "Create user" }).click();
  await page.getByLabel("Display name", { exact: true }).fill("Fixture Member");
  await page.getByLabel("Email", { exact: true }).fill("member@example.test");
  await page.getByRole("button", { name: "Generate password" }).click();
  await expect(page.getByLabel("Password", { exact: true })).toHaveValue(/^[0-9a-f]{48}$/);
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("row").filter({ hasText: "member@example.test" })).toBeVisible();
  await page.getByRole("row").filter({ hasText: "member@example.test" }).getByRole("button", { name: "Edit" }).click();
  await page.getByRole("checkbox", { name: "Active", exact: true }).uncheck();
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("row").filter({ hasText: "member@example.test" })).toContainText("Blocked");
});

test("ordinary users do not see administration", async ({ page }) => {
  await page.route("**/api/v1/health/live", route => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/auth/me", route => route.fulfill({ json: { ...actor, is_admin: false } }));
  await page.goto("/");
  await expect(page.getByText("Project data is not available yet.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Administration" })).toHaveCount(0);
});

test("server-side denial hides administration data", async ({ page }) => {
  await page.route("**/api/v1/health/live", route => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/auth/me", route => route.fulfill({ json: actor }));
  await page.route("**/api/v1/admin/users?*", route => route.fulfill({ status: 403, json: { detail: "admin_required" } }));
  await page.goto("/");
  await page.getByRole("button", { name: "Administration" }).click();
  await expect(page.getByRole("alert")).toHaveText("Administrator access is required.");
  await expect(page.getByRole("button", { name: "Create user" })).toHaveCount(0);
  await expect(page.getByRole("table")).toHaveCount(0);
});
