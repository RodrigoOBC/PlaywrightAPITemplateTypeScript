import { expect, type APIResponse } from '@playwright/test';
import Ajv from 'ajv';
import addFormats from 'ajv-formats';
import { taskListSchema } from '../schemas/task-list.schema';

const ajv = new Ajv({ allErrors: true });
addFormats(ajv);
const validateTaskList = ajv.compile(taskListSchema);

export async function expectDefaultTaskPage(
  response: APIResponse,
  expectedTaskId?: string,
): Promise<void> {
  expect(response.status(), 'GET /task/ status').toBe(200);
  expect(response.headers()['content-type']).toMatch(/^application\/json(?:\s*;|$)/i);

  const body = await response.json();
  const valid = validateTaskList(body);
  expect(valid, ajv.errorsText(validateTaskList.errors)).toBe(true);
  expect(body.pagination).toMatchObject({ page: 1, limit: 10 });
  expect(body.items.length).toBeLessThanOrEqual(10);

  if (expectedTaskId) {
    expect(body.items, 'GET /task/ must include the task created by CI setup')
      .toContainEqual(expect.objectContaining({ _id: expectedTaskId }));
  }
}
