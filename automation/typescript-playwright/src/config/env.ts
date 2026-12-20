/**
 * Configuración por variables de entorno. Nunca escribir credenciales acá:
 * los secretos se pasan por el entorno (o por el gestor de secretos del CI).
 */
export const env = {
  uiBaseUrl: process.env.UI_BASE_URL ?? 'https://the-internet.herokuapp.com',
  apiBaseUrl: process.env.API_BASE_URL ?? 'https://jsonplaceholder.typicode.com',
  headless: (process.env.HEADLESS ?? 'true') !== 'false',
};
