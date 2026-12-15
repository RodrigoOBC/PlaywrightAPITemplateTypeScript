import { settings } from '../../../config/settings';
import { test } from '../fixtures';
import { expectDefaultTaskPage } from '../assertions/task-list.assertions';

test.describe('GET /task/', () => {
  test('returns the default task page', { tag: '@contract' }, async ({ taskClient }) => {
    const response = await taskClient.list();
    await expectDefaultTaskPage(response, settings.expectedTaskId);
  });
});
