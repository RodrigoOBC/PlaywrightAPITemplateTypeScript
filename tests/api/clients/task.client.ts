import type { APIRequestContext, APIResponse } from '@playwright/test';

export class TaskClient {
  constructor(private readonly request: APIRequestContext) {}

  list(): Promise<APIResponse> {
    return this.request.get('task/');
  }
}
