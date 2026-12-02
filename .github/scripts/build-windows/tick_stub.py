#!/usr/bin/env python3
"""A loopback stand-in Cloud for the Windows smoke: one due `report` schedule, claimed and released.

Serves only 127.0.0.1, only the routes below (the answers a signed-in desktop gets for one due report row), and 404
for every other path, as a Cloud that does not serve a route does. Nothing here is a secret or a real account: every id
is a fixed made-up one. The product's own contract suite replays the same answers against its engine.
"""

import json
import re
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROUTES = json.loads(r'''
[
 {
  "method": "POST",
  "path": "/api/integrations/connections/c0ffee00-0000-4000-8000-000000000001/heartbeat",
  "status": 200,
  "json": {
   "id": "c0ffee00-0000-4000-8000-000000000001",
   "name": "Blowhorn",
   "kind": "desktop",
   "status": "connected"
  }
 },
 {
  "method": "GET",
  "path": "/api/schedules",
  "status": 200,
  "json": {
   "totalCount": 1,
   "page": 0,
   "pageSize": 100,
   "schedules": [
    {
     "id": "5c4ed000-0000-4000-8000-000000000004",
     "name": "activity 4",
     "action": "report",
     "enabled": true,
     "status": "scheduled",
     "retryCount": 0,
     "maxRetries": 0,
     "params": {
      "rowNumber": 4,
      "profile": "",
      "platform": "all"
     },
     "runAt": "2026-11-01T09:00:00Z",
     "nextRunAt": "2026-11-01T09:00:00Z"
    }
   ]
  }
 },
 {
  "method": "GET",
  "path": "/api/schedules/5c4ed000-0000-4000-8000-000000000004",
  "status": 200,
  "json": {
   "id": "5c4ed000-0000-4000-8000-000000000004",
   "name": "activity 4",
   "action": "report",
   "enabled": true,
   "status": "running",
   "retryCount": 0,
   "maxRetries": 0,
   "params": {
    "rowNumber": 4,
    "profile": "",
    "platform": "all"
   },
   "runAt": "2026-11-01T09:00:00Z",
   "nextRunAt": "2026-11-01T09:00:00Z",
   "claim": {
    "id": "c1a10000-0000-4000-8000-000000000004",
    "resourceType": "schedule",
    "resourceId": "5c4ed000-0000-4000-8000-000000000004",
    "claimantConnectionId": "c0ffee00-0000-4000-8000-000000000001",
    "claimedAt": "2026-11-29T08:00:00Z",
    "expiresAt": "2099-01-01T00:00:00Z",
    "status": "active"
   }
  }
 },
 {
  "method": "POST",
  "path": "/api/claims",
  "status": 200,
  "json": {
   "id": "c1a10000-0000-4000-8000-000000000004",
   "resourceType": "schedule",
   "resourceId": "5c4ed000-0000-4000-8000-000000000004",
   "claimantConnectionId": "c0ffee00-0000-4000-8000-000000000001",
   "claimedAt": "2026-11-29T08:00:00Z",
   "expiresAt": "2099-01-01T00:00:00Z",
   "status": "active"
  }
 },
 {
  "method": "POST",
  "path": "/api/claims/c1a10000-0000-4000-8000-000000000004/release",
  "status": 200,
  "json": {
   "id": "c1a10000-0000-4000-8000-000000000004",
   "resourceType": "schedule",
   "resourceId": "5c4ed000-0000-4000-8000-000000000004",
   "claimantConnectionId": "c0ffee00-0000-4000-8000-000000000001",
   "claimedAt": "2026-11-29T08:00:00Z",
   "expiresAt": "2099-01-01T00:00:00Z",
   "status": "released"
  }
 },
 {
  "method": "GET",
  "path": "/api/events/list",
  "status": 200,
  "json": {
   "page": 0,
   "pageSize": 50,
   "totalCount": 2,
   "data": [
    {
     "id": "33333333-3333-4333-8333-000000000001",
     "category": "blowhorn",
     "action": "run",
     "description": "Blowhorn run",
     "metadata": {
      "organization_id": "11111111-1111-4111-8111-111111111111",
      "version": 1,
      "ts": "{now_minus_14d_6h}",
      "kind": "run",
      "run_id": "run-1",
      "command": "post",
      "source": "cli",
      "dry_run": false,
      "status": "ok",
      "exit_code": 0,
      "duration_s": 1.5,
      "counts": {},
      "host": "studio",
      "profile": "kate",
      "platform": "x"
     },
     "severity": "informational",
     "organizationId": "11111111-1111-4111-8111-111111111111",
     "createdAt": "{now_minus_14d_6h}"
    },
    {
     "id": "33333333-3333-4333-8333-000000000002",
     "category": "blowhorn",
     "action": "run",
     "description": "Blowhorn run",
     "metadata": {
      "organization_id": "11111111-1111-4111-8111-111111111111",
      "version": 1,
      "ts": "{now_minus_14d_6h}",
      "kind": "run",
      "run_id": "run-2",
      "command": "post",
      "source": "cli",
      "dry_run": false,
      "status": "ok",
      "exit_code": 0,
      "duration_s": 1.5,
      "counts": {},
      "host": "studio",
      "profile": "brand",
      "platform": "linkedin"
     },
     "severity": "informational",
     "organizationId": "11111111-1111-4111-8111-111111111111",
     "createdAt": "{now_minus_14d_6h}"
    }
   ]
  }
 },
 {
  "method": "GET",
  "path": "/api/profiles",
  "status": 200,
  "json": {
   "totalCount": 1,
   "page": 0,
   "pageSize": 100,
   "profiles": [
    {
     "id": "aaaaaaaa-0000-4000-8000-000000000001",
     "name": "kate",
     "organizationId": "11111111-1111-4111-8111-111111111111",
     "owner": "44444444-4444-4444-8444-444444444444",
     "createdAt": "2026-11-01T10:00:00Z",
     "updatedAt": "2026-11-02T10:00:00Z",
     "description": ""
    }
   ]
  }
 },
 {
  "method": "GET",
  "path": "/api/identity/orgs/11111111-1111-4111-8111-111111111111/preferences",
  "status": 200,
  "json": {
   "id": "11111111-1111-4111-8111-111111111111",
   "preferences": {
    "schedulePause": {
     "paused": false
    },
    "riskDefaults": {
     "platforms": {
      "linkedin": "brisk"
     },
     "updatedBy": "kate@example.com",
     "updatedAt": "2026-11-20T10:00:00Z"
    }
   }
  }
 },
 {
  "method": "GET",
  "path": "/api/identity/users/profile",
  "status": 200,
  "json": {
   "id": "22222222-2222-4222-8222-222222222222",
   "email": "kate@example.com",
   "preferences": {
    "remoteProviderPreferences": {
     "blowhorn": {
      "riskProfile": "brisk"
     }
    }
   }
  }
 },
 {
  "method": "POST",
  "path": "/api/events",
  "status": 201,
  "json": {
   "id": "22222222-2222-4222-8222-222222222222",
   "category": "blowhorn",
   "action": "run",
   "description": "schedule tick",
   "source": "blowhorn-cli",
   "metadata": {},
   "createdAt": "2026-11-26T00:00:00Z",
   "severity": "informational",
   "organizationId": "11111111-1111-4111-8111-111111111111"
  }
 }
]
''')

CONNECTION = {
    "installationId": "inst-1",
    "connectionId": "c0ffee00-0000-4000-8000-000000000001",
    "organizationId": "11111111-1111-4111-8111-111111111111",
}
ORGANIZATION = "11111111-1111-4111-8111-111111111111"

# The contract suite's `{now_minus_<n>d[_<h>h]}` placeholders, filled when an answer is sent as the suite fills them
# (that instant, UTC, to the second). An unfilled one is not a timestamp: an engine that reads run events typed
# refuses it, and the tick ends as if the store were down.
NOW_MINUS = re.compile(r"\{now_minus_(\d+)d(?:_(\d+)h)?\}")


def filled(text, now=None):
    """`text` with every `{now_minus_...}` placeholder replaced by its instant before `now` (the current time)."""
    now = now or datetime.now(timezone.utc)

    def instant(match):
        before = timedelta(days=int(match.group(1)), hours=int(match.group(2) or 0))
        return (now - before).strftime("%Y-%m-%dT%H:%M:%SZ")

    return NOW_MINUS.sub(instant, text)


RELEASE = "/api/claims/c1a10000-0000-4000-8000-000000000004/release"


class Stand:
    """The server, on a thread of its own, and what it was asked."""

    def __init__(self):
        self.seen = []
        stand = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self):
                path = self.path.split("?", 1)[0]
                length = int(self.headers.get("Content-Length") or 0)
                if length:
                    self.rfile.read(length)
                stand.seen.append((self.command, path))
                route = next((r for r in ROUTES if r["method"] == self.command and r["path"] == path), None)
                if route is None:
                    self.send_response(404)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                data = filled(json.dumps(route["json"])).encode()
                self.send_response(route["status"])
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = answer

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base(self):
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self.server.shutdown()
        self.server.server_close()

    def released(self):
        """Whether the claim on the one row was released: the row ran and was handed back."""
        return ("POST", RELEASE) in self.seen
