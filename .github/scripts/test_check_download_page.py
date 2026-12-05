#!/usr/bin/env python3
"""check_download_page.py accepts both Windows card states and rejects a broken form."""

import unittest

import check_download_page as check

FORM = """<form id="windows-notify-form" class="newsletter" method="post" action="https://api.blowhorn.ai/api/waitlist" data-done="{done}">
<label class="visually-hidden" for="windows-notify-email">Email address</label>
<input type="email" id="windows-notify-email" name="email" placeholder="Email address" required>
<input type="hidden" name="topic" value="windows">
<p><label for="windows-notify-website">Website</label><input id="windows-notify-website" name="website" type="text" tabindex="-1"></p>
<p id="windows-notify-status" role="status" tabindex="-1"></p></form>"""


def page(state="soon", **drop):
    toggle, done = check.WORDING[state]
    cls = "download-card-soon" if state == "soon" else "download-card-windows"
    form = FORM.format(done=done)
    for old in drop.values():
        form = form.replace(old, "")
    return f'<div class="download-card {cls}"><button type="button" id="windows-notify-toggle" hidden>{toggle}</button>{form}</div>'


class CheckDownloadPageTest(unittest.TestCase):
    def test_each_state_passes_with_its_own_wording(self):
        self.assertEqual(check.problems(page("soon"), False), [])
        self.assertEqual(check.problems(page("preview"), True), [])

    def test_the_wrong_card_for_the_pinned_release_fails(self):
        self.assertTrue(check.problems(page("soon"), True))
        self.assertTrue(check.problems(page("preview"), False))

    def test_a_form_missing_a_contract_part_fails(self):
        for part in (
            '<input type="hidden" name="topic" value="windows">',
            '<input id="windows-notify-website" name="website" type="text" tabindex="-1">',
            '<p id="windows-notify-status" role="status" tabindex="-1"></p>',
        ):
            self.assertTrue(check.problems(page("soon", part=part), False), part)

    def test_a_toggle_that_is_not_hidden_by_default_fails(self):
        self.assertTrue(check.problems(page("soon").replace(" hidden>", ">"), False))

    def test_a_commented_out_form_is_not_a_form(self):
        self.assertTrue(check.problems("<!-- " + page("soon") + " -->", False))

    def test_wrong_wording_fails(self):
        self.assertTrue(check.problems(page("soon").replace("Notify me when available", "Notify me"), False))


if __name__ == "__main__":
    unittest.main()
