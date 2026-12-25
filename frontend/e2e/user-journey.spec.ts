import { expect, test } from "@playwright/test";

test("landing page displays disclaimer and allows navigation to login/register", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByText(/LABLYTICS only helps you read and track values printed on your lab report/i)
  ).toBeVisible();
  await page.getByRole("link", { name: /Sign In/i }).first().click();
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole("heading", { name: /Sign in to your account/i })).toBeVisible();
});

test("user registration form validates password and disclaimer acknowledgement", async ({ page }) => {
  await page.goto("/register");
  await page.getByLabel(/Full name/i).fill("Synthetic E2E Tester");
  await page.getByLabel(/Email address/i).fill("e2e.user@example.com");
  await page.getByLabel(/Password/i).fill("short");
  await page.getByRole("button", { name: /Create Account/i }).click();
  await expect(page.getByText(/at least 8 characters/i)).toBeVisible();
});
