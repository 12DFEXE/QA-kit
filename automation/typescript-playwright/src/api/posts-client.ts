import { APIRequestContext, APIResponse } from '@playwright/test';

export interface Post {
  userId: number;
  id: number;
  title: string;
  body: string;
}

export type NewPost = Omit<Post, 'id'>;

/** Cliente del recurso /posts. Los tests hablan con la API solo a través de clientes como este. */
export class PostsClient {
  constructor(private readonly request: APIRequestContext) {}

  get(id: number): Promise<APIResponse> {
    return this.request.get(`/posts/${id}`);
  }

  create(post: NewPost): Promise<APIResponse> {
    return this.request.post('/posts', { data: post });
  }
}
