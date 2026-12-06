import asyncio
import json
import os
import unittest
from typing import Any
from unittest import mock

import httpx
import sentry_sdk
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from helium_connector import settings
from tests.test_lambda_handler import given_a_function_url_event
from tests.testcase import FakeHelium

SEARCH = "photosynthesis lab"
REAL_INIT = sentry_sdk.init
REAL_ASYNC_CLIENT = httpx.AsyncClient


class CapturingTransport(Transport):
    def __init__(self) -> None:
        super().__init__()
        self.envelopes: list[Envelope] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.envelopes.append(envelope)

    def sent(self, item_type: str) -> list[dict[str, Any]]:
        return [item.payload.json for envelope in self.envelopes for item in envelope.items
                if item.type == item_type and item.payload.json is not None]


class TestSentry(unittest.TestCase):
    def setUp(self) -> None:
        self.transport = CapturingTransport()
        self.helium = FakeHelium()
        from helium_connector import lambda_handler

        asyncio.set_event_loop(lambda_handler._loop)

    def tearDown(self) -> None:
        sentry_sdk.init()

    def given_sentry_configured(self) -> None:
        with mock.patch.dict(os.environ, {"HELIUM_SENTRY_DSN": "https://public@o1.ingest.sentry.io/1",
                                          "HELIUM_ENVIRONMENT": "prod"}), \
                mock.patch.object(settings.sentry_sdk, "init", self._init_capturing_every_trace):
            settings.configure_sentry()

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        from helium_connector import lambda_handler

        with mock.patch("helium_connector.server.httpx.AsyncClient", self._client_reaching_fake_helium), \
                mock.patch("helium_connector.auth.httpx.AsyncClient", self._client_reaching_fake_helium):
            response: dict[str, Any] = lambda_handler.handler(given_a_function_url_event(
                "POST", "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                 "params": {"name": name, "arguments": arguments}}), None)
        sentry_sdk.flush()
        return response

    def test_without_a_dsn_sentry_is_not_started(self) -> None:
        # GIVEN
        environment_without_dsn: dict[str, str] = {}

        # WHEN
        with mock.patch.dict(os.environ, environment_without_dsn, clear=True), \
                mock.patch.object(settings.sentry_sdk, "init") as init:
            settings.configure_sentry()

        # THEN
        init.assert_not_called()

    def test_tool_crash_is_reported_without_student_content(self) -> None:
        # GIVEN
        self.given_sentry_configured()
        self.helium.answer("GET", "/planner/events/", 200, [{"id": 1}])

        # WHEN
        response = self.call_tool("list_events", {"query": SEARCH})

        # THEN
        self.assertTrue(json.loads(response["body"])["result"]["isError"])
        self.assertEqual(SEARCH, self.helium.requested("GET", "/planner/events/")[0].url.params["search"])
        events = self.transport.sent("event")
        self.assertEqual(1, len(events))
        self.assertEqual({"id": 7}, events[0]["user"])
        self.assertEqual("prod", events[0]["environment"])
        self.assertEqual(settings.__version__, events[0]["release"])
        for sent in events + self.transport.sent("transaction"):
            self.assertNotIn(SEARCH, json.dumps(sent), "search text reached Sentry")

    def test_status_checks_are_not_reported(self) -> None:
        # GIVEN
        self.given_sentry_configured()
        from helium_connector import lambda_handler

        # WHEN
        lambda_handler.handler(given_a_function_url_event("GET", "/status", token=None), None)
        sentry_sdk.flush()

        # THEN
        self.assertEqual([], self.transport.sent("transaction"))

    def _init_capturing_every_trace(self, **options: Any) -> None:
        REAL_INIT(**{**options, "transport": self.transport, "traces_sample_rate": 1.0})

    def _client_reaching_fake_helium(self, transport: httpx.AsyncBaseTransport | None = None,
                                     **kwargs: Any) -> httpx.AsyncClient:
        return REAL_ASYNC_CLIENT(transport=self.helium.transport(), **kwargs)
