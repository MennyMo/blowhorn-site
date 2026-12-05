#!/usr/bin/env python3
"""check_download_page.py accepts the page in both Windows states and rejects a broken one."""

import unittest

import check_download_page as check

VERSION = "3.0.4"
EXE = check.installer_url(VERSION)

FORM = """<form id="windows-notify-form" class="newsletter" method="post" action="https://api.blowhorn.ai/api/waitlist" data-done="{done}">
<label class="visually-hidden" for="windows-notify-email">Email address</label>
<input type="email" id="windows-notify-email" name="email" placeholder="Email address" required>
<input type="hidden" name="topic" value="windows">
<p><label for="windows-notify-website">Website</label><input id="windows-notify-website" name="website" type="text" tabindex="-1"></p>
<p id="windows-notify-status" role="status" tabindex="-1"></p></form>"""

HERO = """<section class="download-start glass"><ol class="download-steps">
<li class="download-step" data-os-switch>
<div class="download-step-os" data-os="mac"><a class="button button-secondary" href="/download/thanks/">Download</a></div>
{windows}
</li>
<li class="download-step"><a class="button button-primary" href="https://chromewebstore.google.com/detail/x">Add to browser</a></li>
</ol></section>"""
HERO_WINDOWS = f'<div class="download-step-os" data-os="windows" hidden><a class="button button-secondary" href="{EXE}">Download</a></div>'

MAC = f"""<article id="download-status" class="card download-card" data-repo="blowhorn-ai/blowhorn-site" data-asset="Blowhorn-mac.dmg" data-version="{VERSION}">
<h3>Blowhorn for Mac</h3><a class="button button-secondary" href="/download/thanks/">Download</a></article>"""

TOOLS = """<article class="card download-card download-card-cli"><h3>The Blowhorn CLI</h3>
<a href="/docs/how-to/set-up/install-the-app/#the-blowhorn-command">Set up the CLI</a><a href="/docs/reference/cli/">CLI reference</a></article>
<article class="card download-card download-card-axi"><h3>blowhorn-axi</h3><ul><li data-release="axi-version">On npm</li></ul>
<figure class="term"><pre><code><span>npm install -g blowhorn-axi</span></code></pre></figure>
<p>Or run it once: <code data-copy>npx blowhorn-axi</code></p>
<a href="/docs/reference/cli/blowhorn-axi/">Read the docs</a></article>
<article class="card download-card download-card-wide download-card-pointers"><h3>Blowhorn pointers for Windows</h3>
<a class="button button-secondary" href="/downloads/blowhorn-cursors-windows.zip">Download</a></article>"""


def page(state="soon", hero=None, mac=MAC, tools=TOOLS, **drop):
    toggle, done = check.WORDING[state]
    cls = "download-card-soon" if state == "soon" else "download-card-windows"
    form = FORM.format(done=done)
    for old in drop.values():
        form = form.replace(old, "")
    if hero is None:
        hero = HERO.format(windows=HERO_WINDOWS if state == "preview" else "")
    windows = f'<div class="download-card {cls}"><button type="button" id="windows-notify-toggle" hidden>{toggle}</button>{form}</div>'
    return f"<main>{hero}{mac}{windows}{tools}</main>"


class CheckDownloadPageTest(unittest.TestCase):
    def test_each_state_passes_with_its_own_wording(self):
        self.assertEqual(check.problems(page("soon"), False, VERSION), [])
        self.assertEqual(check.problems(page("preview"), True, VERSION), [])

    def test_the_wrong_card_for_the_pinned_release_fails(self):
        self.assertTrue(check.problems(page("soon"), True, VERSION))
        self.assertTrue(check.problems(page("preview"), False, VERSION))

    def test_a_form_missing_a_contract_part_fails(self):
        for part in (
            '<input type="hidden" name="topic" value="windows">',
            '<input id="windows-notify-website" name="website" type="text" tabindex="-1">',
            '<p id="windows-notify-status" role="status" tabindex="-1"></p>',
        ):
            self.assertTrue(check.problems(page("soon", part=part), False, VERSION), part)

    def test_a_toggle_that_is_not_hidden_by_default_fails(self):
        self.assertTrue(check.problems(page("soon").replace(" hidden>Notify", ">Notify"), False, VERSION))

    def test_a_commented_out_form_is_not_a_form(self):
        self.assertTrue(check.problems("<main><!-- " + page("soon") + " --></main>", False, VERSION))

    def test_wrong_wording_fails(self):
        self.assertTrue(check.problems(page("soon").replace("Notify me when available", "Notify me"), False, VERSION))

    def test_step_one_offers_windows_only_with_the_preview_recorded(self):
        soon_with_windows = page("soon", hero=HERO.format(windows=HERO_WINDOWS))
        self.assertIn(
            "without the Windows preview recorded, step 1 must have no Windows option",
            check.problems(soon_with_windows, False, VERSION),
        )
        preview_without = page("preview", hero=HERO.format(windows=""))
        self.assertTrue(check.problems(preview_without, True, VERSION))

    def test_step_one_windows_option_must_start_hidden_and_link_the_pinned_installer(self):
        shown = HERO.format(windows=HERO_WINDOWS.replace(" hidden>", ">"))
        self.assertTrue(check.problems(page("preview", hero=shown), True, VERSION))
        other = HERO.format(windows=HERO_WINDOWS.replace(VERSION, "9.9.9"))
        self.assertTrue(check.problems(page("preview", hero=other), True, VERSION))

    def test_step_one_mac_download_goes_to_the_thanks_page(self):
        broken = HERO.format(windows="").replace('href="/download/thanks/"', 'href="/download/"')
        self.assertTrue(check.problems(page("soon", hero=broken), False, VERSION))

    def test_the_mac_card_carries_the_pinned_version(self):
        self.assertTrue(check.problems(page("soon"), False, "3.0.5"))
        self.assertTrue(check.problems(page("soon", mac=MAC.replace('id="download-status" ', "")), False, VERSION))

    def test_the_combined_command_card_fails(self):
        old = '<div class="download-card"><h2 class="h3">The Blowhorn command</h2></div>'
        self.assertTrue(check.problems(page("soon", tools=TOOLS + old), False, VERSION))

    def test_each_cli_card_is_required(self):
        cli_only = TOOLS.split("<article class=\"card download-card download-card-axi\">")[0]
        self.assertTrue(check.problems(page("soon", tools=cli_only), False, VERSION))
        axi_only = TOOLS[TOOLS.index('<article class="card download-card download-card-axi">'):]
        self.assertTrue(check.problems(page("soon", tools=axi_only), False, VERSION))

    def test_the_pointers_card_links_its_zip(self):
        self.assertTrue(check.problems(page("soon", tools=TOOLS.replace("blowhorn-cursors-windows.zip", "cursors.zip")), False, VERSION))
        no_card = TOOLS[: TOOLS.index('<article class="card download-card download-card-wide download-card-pointers">')]
        self.assertTrue(check.problems(page("soon", tools=no_card), False, VERSION))

    def test_the_axi_card_needs_its_commands_docs_and_version_slot(self):
        for old, new in (
            ("npm install -g blowhorn-axi", "npm install blowhorn"),
            ("<code data-copy>", "<code>"),
            ('href="/docs/reference/cli/blowhorn-axi/"', 'href="/ai/blowhorn-axi/"'),
            (' data-release="axi-version"', ""),
        ):
            self.assertTrue(check.problems(page("soon", tools=TOOLS.replace(old, new)), False, VERSION), old)


if __name__ == "__main__":
    unittest.main()
