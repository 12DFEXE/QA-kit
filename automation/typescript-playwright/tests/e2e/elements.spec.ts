import { expect, test } from '@playwright/test';
import { AddRemovePage } from '../../src/pages/add-remove-page';
import { DropdownPage } from '../../src/pages/dropdown-page';

test.describe('US1 · UI de elementos', () => {
  test('@US1-S03 agregar y borrar un elemento', { tag: '@e2e' }, async ({ page }) => {
    const addRemove = new AddRemovePage(page);
    await addRemove.open();

    await addRemove.addElement();
    await expect(addRemove.deleteButtons).toHaveCount(1);

    await addRemove.deleteFirst();
    await expect(addRemove.deleteButtons).toHaveCount(0);
  });

  test('@US1-S04 elegir una opción del dropdown la deja seleccionada', { tag: '@e2e' }, async ({ page }) => {
    const dropdown = new DropdownPage(page);
    await dropdown.open();

    await dropdown.select('Option 2');

    await expect(dropdown.dropdown).toHaveValue('2');
  });
});
