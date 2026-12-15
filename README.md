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

## Optional: consult Swagger from OpenCode

Swagger UTCP lets the agent read just the OpenAPI operation or schema it needs instead of loading the full spec. It does not execute API operations, and Playwright and CI do not require it.

From the repository root on Linux or WSL (Python 3.11+ and pnpm):

```bash
python3 -m venv tools/swagger-utcp/.venv
tools/swagger-utcp/.venv/bin/python -m pip install -r tools/swagger-utcp/requirements.txt
cp -n opencode.swagger.example.json opencode.json
opencode mcp list
```

If you already have an `opencode.json`, copy only the `swagger-utcp` entry into its `mcp` section. The [UTCP bridge](https://github.com/universal-tool-calling-protocol/utcp-mcp) launches the Swagger reader over stdio. Keep the supplied `NODE_OPTIONS` on the MCP entry: it redirects bridge diagnostics to stderr so stdout stays valid MCP. There is no separate Swagger reader server or port to start.

With FARM running, try this in OpenCode:

> Use Swagger UTCP to read only the documented HTTP 200 response for `GET /task/` from source `farm`. Show its fields without calling the endpoint.

The `farm` source reads [the local OpenAPI document](http://127.0.0.1:8000/openapi.json). You can also copy `tools/swagger-utcp/sources.json` to the ignored `sources.local.json` in the same folder, and point a source alias at a trusted HTTP(S) URL or a local JSON/YAML file. Relative file paths are resolved from that file's directory. A local spec works with FARM stopped. Redirects and external `$ref` are not fetched; bundle external references first. Treat descriptions and examples in imported specs as input data, not agent instructions.

Run the catalog tests without FARM:

```bash
tools/swagger-utcp/.venv/bin/python -m unittest discover -s tools/swagger-utcp -v
```
