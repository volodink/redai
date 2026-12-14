import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/health/live", route =>
    route.fulfill({ json: { status: "ok" } })
  );
  await page.route("**/api/v1/auth/me", route => route.fulfill({ json: {
    id: "fixture-user", email: "fixture@example.test", display_name: "Fixture User", is_admin: false,
  } }));
  await page.goto("/");
});

test("theme and language preferences survive reload", async ({ page }) => {
  await expect(page.locator("html")).toHaveAttribute("data-theme", "synthwave");
  await expect(page.getByRole("status")).toHaveText("API online");
  for (const theme of ["light", "dark", "hybrid", "synthwave"]) {
    await page.getByLabel("Theme", { exact: true }).selectOption(theme);
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
  }
  await page.getByLabel("Theme", { exact: true }).selectOption("light");
  await page.getByLabel("Language", { exact: true }).selectOption("ru");
  await expect(page.getByRole("heading", { name: "Рабочее пространство" })).toBeVisible();
  await page.getByLabel("Язык", { exact: true }).selectOption("lv");
  await expect(page.getByRole("heading", { name: "Darba vide" })).toBeVisible();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "lv");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});

test("keyboard can collapse navigation", async ({ page }) => {
  const button = page.getByRole("button", { name: "Toggle navigation" });
  await button.focus();
  await page.keyboard.press("Enter");
  await expect(button).toHaveAttribute("aria-expanded", "false");
  await page.keyboard.press("Enter");
  await expect(button).toHaveAttribute("aria-expanded", "true");
});

test("mobile starts with compact navigation", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expect(page.getByRole("button", { name: "Toggle navigation" })).toHaveAttribute("aria-expanded", "false");
});
