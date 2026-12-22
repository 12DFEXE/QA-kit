import { randomBytes } from 'node:crypto';
import { expect } from '@playwright/test';
import { NewPost, Post, PostsClient } from '../api/posts-client';

/** Sufijo único por llamada: evita choques entre tests en paralelo y corridas repetidas. */
export function uniqueSuffix(): string {
  return `${Date.now().toString(36)}-${randomBytes(3).toString('hex')}`;
}

/** Builder de un post válido con datos únicos. Se pisan solo los campos que importan al test. */
export function newPost(overrides: Partial<NewPost> = {}): NewPost {
  return { userId: 1, title: `qa-kit ${uniqueSuffix()}`, body: 'post de prueba del kit', ...overrides };
}

/**
 * Datos de prueba de posts: los crea por API (precondición del test) y borra
 * todo lo creado o registrado cuando el test termina, pase o falle.
 */
export class PostData {
  private readonly created: number[] = [];

  constructor(private readonly posts: PostsClient) {}

  /** Crea un post por API y lo registra para borrarlo al final. */
  async create(overrides: Partial<NewPost> = {}): Promise<Post> {
    const response = await this.posts.create(newPost(overrides));
    expect(response.status(), 'precondición: crear el post de prueba').toBe(201);
    const post: Post = await response.json();
    this.created.push(post.id);
    return post;
  }

  /** Registra un post que creó el propio test, para borrarlo al final. */
  track(id: number): void {
    this.created.push(id);
  }

  async cleanup(): Promise<void> {
    for (const id of this.created.splice(0)) {
      const response = await this.posts.delete(id);
      if (![204, 404].includes(response.status())) console.warn(`No se pudo borrar el post ${id}: ${response.status()}`);
    }
  }
}
