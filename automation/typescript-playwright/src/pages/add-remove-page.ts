import { Locator, Page } from '@playwright/test';

/** Page object de /add_remove_elements/. */
export class AddRemovePage {
  readonly addButton: Locator;
  readonly deleteButtons: Locator;

  constructor(private readonly page: Page) {
    this.addButton = page.getByRole('button', { name: 'Add Element' });
    this.deleteButtons = page.locator('#elements').getByRole('button', { name: 'Delete' });
  }

  async open(): Promise<void> {
    await this.page.goto('/add_remove_elements/');
  }

  async addElement(): Promise<void> {
    await this.addButton.click();
  }

  async deleteFirst(): Promise<void> {
    await this.deleteButtons.first().click();
  }
}
