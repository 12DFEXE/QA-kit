import { APIRequestContext, APIResponse } from '@playwright/test';
import { Credentials } from '../config/env';

/** Cliente de /api/auth. */
export class AuthClient {
  constructor(private readonly request: APIRequestContext) {}

  login(credentials: Credentials): Promise<APIResponse> {
    return this.request.post('/api/auth/login', { data: credentials });
  }

  /** Ingresa y devuelve el token; falla con un mensaje claro si no puede. */
  async token(credentials: Credentials): Promise<string> {
    const response = await this.login(credentials);
    if (response.status() !== 200) {
      throw new Error(`No se pudo obtener un token: ${response.status()} ${await response.text()}`);
    }
    return (await response.json()).token;
  }
}
