import { expect, test } from "@playwright/test";

test("local login errors, sign-in, session reload and sign-out", async ({ page }) => {
  const user = { id: "fixture-id", email: "demo@example.test", display_name: "Fixture Admin", is_admin: true };
  let signedIn = false;
  await page.route("**/api/v1/health/live", route => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/auth/me", route => signedIn
    ? route.fulfill({ json: user }) : route.fulfill({ status: 401, json: { detail: "Unauthorized" } }));
  await page.route("**/api/v1/auth/login", async route => {
    const payload = route.request().postDataJSON();
    if (payload.password !== "synthetic-browser-password") {
      await route.fulfill({ status: 401, json: { detail: "Invalid credentials" } });
    } else {
      signedIn = true;
      await route.fulfill({ json: user });
    }
  });
  await page.route("**/api/v1/auth/logout", route => {
    signedIn = false;
    return route.fulfill({ status: 204 });
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await expect(page.getByText("Project data is not available yet.")).not.toBeVisible();
  await page.getByLabel("Email", { exact: true }).fill(user.email);
  await page.getByLabel("Password", { exact: true }).fill("incorrect");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("alert")).toHaveText("Incorrect email or password.");
  await expect(page.getByLabel("Password", { exact: true })).toHaveValue("");
  await page.getByLabel("Password", { exact: true }).fill("synthetic-browser-password");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByText("Fixture Admin")).toBeVisible();
  await expect(page.getByText("Project data is not available yet.")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Fixture Admin")).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("identity unavailable does not show workspace", async ({ page }) => {
  await page.route("**/api/v1/auth/me", route => route.fulfill({ status: 503 }));
  await page.goto("/");
  await expect(page.getByRole("alert")).toHaveText("Identity service is unavailable. Try again later.");
  await expect(page.getByText("Project data is not available yet.")).not.toBeVisible();
});
