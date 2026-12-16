"""Expose the read-only Swagger catalog to the UTCP bridge over stdio."""

from pathlib import Path
from typing import Literal
from urllib.error import URLError

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from catalog import (
    MAX_RESULT,
    Catalog,
    Problem,
    compact,
    endpoint,
    modules,
    response,
    schema,
    search,
)

Method = Literal["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE"]


def create_server(config: Path) -> FastMCP:
    catalog = Catalog(config)
    server = FastMCP("swagger-lookup")

    def lookup(source, query, *args):
        try:
            result = query(catalog.load(source), *args)
            if len(compact(result).encode("utf-8")) > MAX_RESULT:
                raise Problem(
                    "Result exceeds 64 KiB; query a smaller operation or schema."
                )
            return result
        except Problem as exc:
            raise ToolError(str(exc)) from None
        except (OSError, URLError, ValueError, TypeError, KeyError, RecursionError):
            raise ToolError(
                "Could not read or parse the configured OpenAPI document."
            ) from None

    @server.tool()
    def swagger_list_modules(source: str = "farm") -> dict:
        """List documented tags (API modules) and their operation counts."""
        return lookup(source, modules)

    @server.tool()
    def swagger_get_module(
        tag: str, source: str = "farm", limit: int = 20, offset: int = 0
    ) -> dict:
        """List operations for one exact tag; use nextOffset to get the next page."""
        return lookup(source, search, "", limit, offset, tag)

    @server.tool()
    def swagger_search(
        query: str = "", source: str = "farm", limit: int = 20, offset: int = 0
    ) -> dict:
        """Search by path, method, operationId, tag or summary. Empty query lists operations."""
        return lookup(source, search, query, limit, offset)

    @server.tool()
    def swagger_get_endpoint(path: str, method: Method, source: str = "farm") -> dict:
        """Read parameters, request body, auth and status codes for the exact OpenAPI path."""
        return lookup(source, endpoint, path, method)

    @server.tool()
    def swagger_get_response(
        path: str, method: Method, status: str, source: str = "farm"
    ) -> dict:
        """Read one documented response, including reachable local schema references."""
        return lookup(source, response, path, method, status)

    @server.tool()
    def swagger_get_schema(name: str, source: str = "farm") -> dict:
        """Read one named schema and its reachable local references."""
        return lookup(source, schema, name)

    return server


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    local = root / "sources.local.json"
    create_server(local if local.is_file() else root / "sources.json").run(
        transport="stdio"
    )
