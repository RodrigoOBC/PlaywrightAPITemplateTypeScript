import json
import time
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from threading import Lock

MAX_SPEC = 10 * 1024 * 1024
MAX_RESULT = 64 * 1024
METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def parse(raw):
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError):
        try:
            import yaml
        except ImportError:
            raise Problem("YAML requires PyYAML; install requirements.txt")

        class OpenAPILoader(yaml.SafeLoader):
            pass

        # A date in an OpenAPI example is still a JSON string.
        OpenAPILoader.yaml_implicit_resolvers = {
            key: [
                (tag, regex)
                for tag, regex in values
                if tag != "tag:yaml.org,2002:timestamp"
            ]
            for key, values in yaml.SafeLoader.yaml_implicit_resolvers.items()
        }
        try:
            return yaml.load(raw, Loader=OpenAPILoader)
        except yaml.YAMLError:
            raise Problem("Invalid YAML or JSON")


class Catalog:
    def __init__(self, config):
        self.config = Path(config).resolve()
        self.cache = {}
        self.lock = Lock()
        self.sources = json.loads(self.config.read_text(encoding="utf-8"))["sources"]

    def load(self, source):
        if source not in self.sources:
            raise Problem("Unknown source; use a configured alias", 404)
        cfg = self.sources[source]
        with self.lock:
            cached = self.cache.get(source)
            if "file" in cfg:
                path = (self.config.parent / cfg["file"]).resolve()
                stamp = path.stat().st_mtime_ns
                if cached and cached[0] == stamp:
                    return cached[1]
                with path.open("rb") as f:
                    raw = f.read(MAX_SPEC + 1)
            else:
                stamp = time.monotonic()
                if cached and stamp - cached[0] < 60:
                    return cached[1]
                url = cfg["url"]
                u = urlsplit(url)
                if (
                    u.scheme not in ("http", "https")
                    or not u.hostname
                    or u.username
                    or u.password
                ):
                    raise Problem("Invalid configured HTTP(S) URL")
                headers = {"Accept": "application/json, application/yaml, text/yaml"}
                with build_opener(NoRedirect()).open(
                    Request(url, headers=headers), timeout=15
                ) as f:
                    raw = f.read(MAX_SPEC + 1)
            if len(raw) > MAX_SPEC:
                raise Problem("Specification exceeds 10 MiB", 413)
            doc = parse(raw)
            # YAML may parse unquoted response codes as integers.
            if isinstance(doc, dict):
                doc = json.loads(json.dumps(doc))
            if (
                not isinstance(doc, dict)
                or not isinstance(doc.get("paths"), dict)
                or not (
                    str(doc.get("openapi", "")).startswith("3.")
                    or doc.get("swagger") == "2.0"
                )
            ):
                raise Problem("Expected OpenAPI 3.x or Swagger 2.0 document")
            self.cache[source] = (stamp, doc)
            return doc


def pointer(doc, ref):
    if not ref.startswith("#/"):
        raise Problem(
            "External references are not fetched; bundle specification first", 422
        )
    obj = doc
    try:
        for key in unquote(ref[2:]).split("/"):
            key = key.replace("~1", "/").replace("~0", "~")
            obj = obj[int(key)] if isinstance(obj, list) else obj[key]
        return obj
    except (KeyError, IndexError, TypeError, ValueError):
        raise Problem("Unresolved reference: " + ref, 422)


def deref(doc, obj):
    seen = set()
    while isinstance(obj, dict) and "$ref" in obj:
        ref = obj["$ref"]
        if ref in seen:
            raise Problem("Cyclic reference at structural object", 422)
        seen.add(ref)
        obj = pointer(doc, ref)
    return obj


def refs(value):
    if isinstance(value, dict):
        for k, v in value.items():
            if k == "$ref" and isinstance(v, str):
                yield v
            else:
                yield from refs(v)
    elif isinstance(value, list):
        for v in value:
            yield from refs(v)


def bundle(doc, value):
    definitions = {}
    unresolved = set()
    pending = list(refs(value))
    while pending:
        ref = pending.pop()
        if ref in definitions or ref in unresolved:
            continue
        if not ref.startswith("#/"):
            unresolved.add(ref)
            continue
        try:
            target = pointer(doc, ref)
        except Problem:
            unresolved.add(ref)
            continue
        definitions[ref] = target
        pending.extend(refs(target))
    out = {"data": value}
    if definitions:
        out["references"] = definitions
    if unresolved:
        out["unresolvedReferences"] = sorted(unresolved)
    return out


def operation(doc, path, method):
    item = doc["paths"].get(path)
    if item is None:
        raise Problem("Path not found; use exact template path", 404)
    item = deref(doc, item)
    method = method.lower()
    if method not in METHODS or method not in item:
        raise Problem("Method not found", 404)
    return item, item[method]


def iter_operations(doc):
    for path, raw in doc["paths"].items():
        if not path.startswith("/"):
            continue
        for method, op in deref(doc, raw).items():
            if method in METHODS:
                yield path, method, op


def search(doc, query="", limit=20, offset=0, tag=None):
    if not 1 <= limit <= 50 or offset < 0:
        raise Problem("Expected limit 1–50 and nonnegative offset")
    hits = []
    q = query.casefold()
    for path, method, op in iter_operations(doc):
        if tag is not None and tag not in op.get("tags", []):
            continue
        fields = [
            path,
            method,
            op.get("operationId", ""),
            op.get("summary", ""),
            *op.get("tags", []),
        ]
        if q in " ".join(fields).casefold():
            hits.append(
                {
                    "method": method.upper(),
                    "path": path,
                    **(
                        {"operationId": op["operationId"]}
                        if "operationId" in op
                        else {}
                    ),
                    **({"summary": op["summary"][:180]} if "summary" in op else {}),
                }
            )
    return {
        "total": len(hits),
        "items": hits[offset : offset + limit],
        "nextOffset": offset + limit if offset + limit < len(hits) else None,
    }


def endpoint(doc, path, method):
    item, op = operation(doc, path, method)
    params = {}
    for raw in item.get("parameters", []) + op.get("parameters", []):
        p = deref(doc, raw)
        params[(p.get("in"), p.get("name"))] = raw
    sec = op.get("security", doc.get("security", []))
    schemes = doc.get("components", {}).get(
        "securitySchemes", doc.get("securityDefinitions", {})
    )
    names = {k for group in sec for k in group}
    out = {
        "specVersion": doc.get("openapi", doc.get("swagger")),
        "method": method.upper(),
        "path": path,
        "parameters": list(params.values()),
        "statusCodes": list(op.get("responses", {})),
        "security": sec,
        "securitySchemes": {k: schemes[k] for k in sorted(names) if k in schemes},
    }
    for field in ("operationId", "summary", "description", "requestBody", "deprecated"):
        if field in op:
            out[field] = op[field]
    for field in ("servers", "consumes", "produces"):
        if field in op:
            out[field] = op[field]
        elif field in item:
            out[field] = item[field]
        elif field in doc:
            out[field] = doc[field]
    for field in ("host", "basePath"):
        if field in doc:
            out[field] = doc[field]
    if "schemes" in op:
        out["schemes"] = op["schemes"]
    elif "schemes" in doc:
        out["schemes"] = doc["schemes"]
    return bundle(doc, out)


def schema(doc, name):
    schemas = doc.get("components", {}).get("schemas", doc.get("definitions", {}))
    if name not in schemas:
        raise Problem("Schema not found", 404)
    return bundle(
        doc,
        {
            "name": name,
            "specVersion": doc.get("openapi", doc.get("swagger")),
            "schema": schemas[name],
        },
    )


def response(doc, path, method, status):
    _, op = operation(doc, path, method)
    responses = op.get("responses", {})
    if status not in responses:
        raise Problem(
            "Response not documented; available: " + ", ".join(responses), 404
        )
    return bundle(
        doc,
        {
            "status": status,
            "specVersion": doc.get("openapi", doc.get("swagger")),
            "response": responses[status],
        },
    )


def modules(doc):
    counts = {tag["name"]: 0 for tag in doc.get("tags", [])}
    for _, _, op in iter_operations(doc):
        for tag in set(op.get("tags", [])):
            counts[tag] = counts.get(tag, 0) + 1
    return {
        "modules": [{"tag": tag, "operations": counts[tag]} for tag in sorted(counts)]
    }
