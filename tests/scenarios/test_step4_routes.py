"""Run python3 -B tests/scenarios/test_step4_routes.py without Playwright or a listener."""
from contextlib import ExitStack, redirect_stderr
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import open_step4_browser as step
from test_journey_fix import soup


class Routes(unittest.TestCase):
    def setUp(self):
        case = step.e2e.Journey()
        self.addCleanup(case.doCleanups)
        fixture = case.fixture("step4")
        self.client = step.pilot.Browser(fixture.handler)
        browser = Mock()
        context = browser.new_context.return_value
        context.add_cookies.side_effect = lambda items: self.client.jar.update(
            {item["name"]: item["value"] for item in items})
        context.clear_cookies.side_effect = lambda name: self.client.jar.pop(name, None)
        self.respond = Mock(side_effect=lambda path, req: step.editor(fixture, path, req))
        step.participant(self.enterContext(ExitStack()), browser, 375, "light", self.respond)
        self.serve = context.route.call_args.args[1]
        self.failed = context.on.call_args.args[1]

    def send(self, path, fields=None):
        route = Mock()
        req = route.request
        req.method = "GET" if fields is None else "POST"
        req.url = step.ORIGIN + path
        req.redirected_from = None
        req.is_navigation_request.return_value = True
        req.headers = {"content-type": step.FORM_TYPE}
        req.all_headers.return_value = {"origin": step.ORIGIN, "cookie": "; ".join(
            f"{k}={v}" for k, v in self.client.jar.items())}
        req.post_data = urlencode(fields or {})
        self.serve(route)
        return route.fulfill.call_args.kwargs

    def follow(self, response):
        self.assertEqual(response["status"], 200)
        self.assertNotIn("Location", response["headers"])
        self.assertEqual(response["headers"]["Cache-Control"], "no-store")
        refresh = soup(response["body"]).select_one('meta[http-equiv="refresh"]')
        return refresh["content"].removeprefix("0;url=")

    def test_confirm_then_signed_out_paragraph(self):
        _, _, html = self.client.post("signup", name="Brook", handle="", password=step.walk.PASSWORD, confirm=False)
        fields = {i["name"]: i["value"] for i in soup(html).select('form[action="/account/confirm/"] input')}
        target = self.follow(self.send("/account/confirm/", fields))
        self.assertEqual(target, "/account/")
        self.assertIn("Brook", self.send(target)["body"])
        self.client.jar.clear()
        login = self.follow(self.send(step.walk.REPORT_FORM))
        self.assertEqual(login, "/account/login/?" + urlencode({"next": step.walk.REPORT_FORM}))
        form = soup(self.send(login)["body"]).select_one('form[action^="/account/login/"]')
        fields = {i["name"]: i["value"] for i in form.select('input[type="hidden"]')}
        self.assertEqual(fields["next"], step.walk.REPORT_FORM)
        fields.update(handle="brook", password=step.walk.PASSWORD)
        self.assertEqual(self.follow(self.send(form["action"], fields)), step.walk.REPORT_FORM)

    def test_refuse_external_redirect_and_post_replay(self):
        self.respond.side_effect = None
        for status, target in [(303, "//other.invalid/account/"), (307, "/account/")]:
            self.respond.return_value = (status, {"Location": target}, "")
            with self.assertRaises(AssertionError):
                self.send("/account/confirm/", {})

    def test_trace_missing_and_failed_redirect_without_post_body(self):
        self.respond.side_effect = None
        self.respond.return_value = (404, {}, "")
        log = StringIO()
        with redirect_stderr(log):
            self.assertEqual(self.send("/missing")["status"], 404)
            self.failed(Mock(method="GET", url=step.ORIGIN + "/account/", failure="net::ERR_FAILED",
                             redirected_from=Mock(method="POST", url=step.ORIGIN + "/account/confirm/",
                                                  post_data="private-body")))
        self.assertIn("unrouted: GET https://test.invalid/missing", log.getvalue())
        self.assertIn("GET https://test.invalid/account/ from POST https://test.invalid/account/confirm/", log.getvalue())
        self.assertNotIn("private-body", log.getvalue())


if __name__ == "__main__":
    unittest.main()
