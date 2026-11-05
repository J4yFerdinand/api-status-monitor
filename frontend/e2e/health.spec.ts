import { test, expect } from '@playwright/test';

test.describe('E2E - Application Health', () => {
  test('backend should respond successfully', async ({ request }) => {
    const response = await request.get(
      'http://localhost:8000/health',
    );

    expect(response.status()).toBe(200);
    expect(await response.json()).toEqual({
      status: 'ok',
    });
  });

  test('frontend should load successfully', async ({ page }) => {
    const response = await page.goto('/');

    expect(response?.status()).toBe(200);
    await expect(page.locator('#root')).toBeVisible();
  });
});
