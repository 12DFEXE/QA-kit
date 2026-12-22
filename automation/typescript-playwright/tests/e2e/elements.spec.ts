import { expect, test } from '../../src/fixtures';

test.describe('US1 · UI de elementos', () => {
  test('@US1-S03 agregar y borrar un elemento', { tag: '@e2e' }, async ({ addRemovePage }) => {
    await addRemovePage.open();

    await addRemovePage.addElement();
    await expect(addRemovePage.deleteButtons).toHaveCount(1);

    await addRemovePage.deleteFirst();
    await expect(addRemovePage.deleteButtons).toHaveCount(0);
  });

  test('@US1-S04 elegir una opción del dropdown la deja seleccionada', { tag: '@e2e' }, async ({ dropdownPage }) => {
    await dropdownPage.open();

    await dropdownPage.select('Option 2');

    await expect(dropdownPage.dropdown).toHaveValue('2');
  });
});
