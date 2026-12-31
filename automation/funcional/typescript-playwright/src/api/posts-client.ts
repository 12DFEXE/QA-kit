import { APIRequestContext, APIResponse } from '@playwright/test';

export interface Post {
  userId: number;
  id: number;
  title: string;
  body: string;
}

export type NewPost = Omit<Post, 'id'>;

/**
 * Cliente del recurso /api/posts. Los tests hablan con la API solo a través de clientes como este.
 * Con token, envía Authorization: Bearer; sin token, sirve para probar los 401.
 */
export class PostsClient {
  constructor(
    private readonly request: APIRequestContext,
    private readonly token?: string,
  ) {}

  private get headers(): Record<string, string> {
    return this.token ? { Authorization: `Bearer ${this.token}` } : {};
  }

  list(): Promise<APIResponse> {
    return this.request.get('/api/posts', { headers: this.headers });
  }

  get(id: number): Promise<APIResponse> {
    return this.request.get(`/api/posts/${id}`, { headers: this.headers });
  }

  create(post: NewPost): Promise<APIResponse> {
    return this.request.post('/api/posts', { data: post, headers: this.headers });
  }

  delete(id: number): Promise<APIResponse> {
    return this.request.delete(`/api/posts/${id}`, { headers: this.headers });
  }
}
