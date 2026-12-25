import { expect, test } from "@playwright/test";

test("unauthenticated visitors cannot access admin portal", async ({ page }) => {
  await page.goto("/admin");
  await expect(page).toHaveURL(/\/login$/);
});

test("admin login flow reaches metadata-only dashboard when credentials are configured", async ({
  page,
}) => {
  const adminEmail = process.env.E2E_ADMIN_EMAIL;
  const adminPassword = process.env.E2E_ADMIN_PASSWORD;
  test.skip(!adminEmail || !adminPassword, "E2E_ADMIN_EMAIL / E2E_ADMIN_PASSWORD not set.");

  await page.goto("/login");
  await page.getByLabel(/Email address/i).fill(adminEmail!);
  await page.getByLabel(/Password/i).fill(adminPassword!);
  await page.getByRole("button", { name: /Sign In/i }).click();
  await expect(page).toHaveURL(/\/admin$/);
  await expect(page.getByRole("heading", { name: /Admin Dashboard/i })).toBeVisible();
  await expect(page.getByText(/No user report content is shown here/i)).toBeVisible();
});
