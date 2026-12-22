import { Locator, Page } from '@playwright/test';

/** Page object de /secure (requiere sesión). */
export class SecurePage {
  readonly welcome: Locator;

  constructor(private readonly page: Page) {
    this.welcome = page.locator('#welcome');
  }

  async open(): Promise<void> {
    await this.page.goto('/secure');
  }
}
