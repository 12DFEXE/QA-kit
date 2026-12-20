import { Locator, Page } from '@playwright/test';

/** Page object de /dropdown. */
export class DropdownPage {
  readonly dropdown: Locator;

  constructor(private readonly page: Page) {
    this.dropdown = page.locator('#dropdown');
  }

  async open(): Promise<void> {
    await this.page.goto('/dropdown');
  }

  async select(label: string): Promise<void> {
    await this.dropdown.selectOption({ label });
  }
}
