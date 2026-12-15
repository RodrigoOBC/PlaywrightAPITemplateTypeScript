import { test as base } from '@playwright/test';
import { TaskClient } from '../clients/task.client';

export const test = base.extend<{ taskClient: TaskClient }>({
  taskClient: async ({ request }, use) => {
    await use(new TaskClient(request));
  },
});
