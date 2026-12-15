# Playwright API Template (TypeScript)

An API-only Playwright starter using API Client Architecture (ACA). The first example verifies the public `GET /task/` from [FARM Task Lab](https://github.com/RodrigoOBC/farm-task-lab/tree/43457c849b3928d4447cdfc9d6a7b62c7445fab9).

## Run the example

1. Start MongoDB and the FARM FastAPI backend using the FARM repository's instructions. You do not need its React frontend.
2. From this repository, with Node.js 26 and the pinned pnpm version:

```bash
pnpm install --frozen-lockfile
BASE_URL=http://127.0.0.1:8000 pnpm test:contract
```

The test checks HTTP 200, JSON and the documented `items` and `pagination` response. It also checks the default page and limit. An empty task list is valid; to exercise the item schema locally, create one task in your disposable FARM database first. The test never creates, changes or deletes data and does not expect a 401 because this route is public.

Known FARM contract difference: OpenAPI declares `created_at` as RFC 3339 `date-time`, but the API can return an ISO timestamp without an offset after reading from MongoDB. The example accepts either ISO form for that field; it does not assume the offset is present.

The spec orchestrates the scenario, the fixture injects the task client, and the assertions apply the AJV schema. GitHub Actions runs this example against the pinned FARM revision with a disposable MongoDB service and one task created during setup. CI requires the returned page to include that task's ID, so an empty page cannot pass there.
