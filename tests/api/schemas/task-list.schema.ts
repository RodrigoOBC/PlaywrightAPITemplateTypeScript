// Based on the HTTP 200 schema for GET /task/ in FARM Task Lab.
export const taskListSchema = {
  type: 'object',
  required: ['items', 'pagination'],
  properties: {
    items: {
      type: 'array',
      items: {
        type: 'object',
        required: ['_id', 'name', 'completed', 'priority', 'is_overdue', 'created_at'],
        properties: {
          _id: { type: 'string' },
          name: { type: 'string', minLength: 3, maxLength: 100 },
          description: { type: 'string', maxLength: 500 },
          completed: { type: 'boolean' },
          status: { type: 'string', enum: ['pending', 'in_progress', 'completed'] },
          priority: { type: 'string', enum: ['low', 'medium', 'high'] },
          tags: {
            type: 'array',
            maxItems: 5,
            uniqueItems: true,
            items: { type: 'string', minLength: 2, maxLength: 30 },
          },
          due_date: { type: 'string', format: 'date' },
          is_overdue: { type: 'boolean' },
          // The current FARM serializer may omit the timezone after a BSON round trip.
          created_at: { type: 'string', format: 'iso-date-time' },
        },
      },
    },
    pagination: {
      type: 'object',
      required: ['page', 'limit', 'total_items', 'total_pages', 'has_next', 'has_previous'],
      properties: {
        page: { type: 'integer' },
        limit: { type: 'integer' },
        total_items: { type: 'integer' },
        total_pages: { type: 'integer' },
        has_next: { type: 'boolean' },
        has_previous: { type: 'boolean' },
      },
    },
  },
} as const;
