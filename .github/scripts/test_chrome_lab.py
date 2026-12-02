"""The Windows Chrome lab's pure parts: how it reads `chrome status` and the stand-in Cloud it serves `chrome profiles`
and `chrome map` from. The lab itself runs only on the Windows runner (build-windows.yml's smoke)."""

import json
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent / "build-windows"))
import chrome_lab  # noqa: E402


def finished(stdout, code=0):
    return mock.Mock(returncode=code, stdout=stdout)


class ChromeStatusTest(unittest.TestCase):
    def status(self, document, code=0):
        with mock.patch.object(chrome_lab, "run", return_value=finished(json.dumps(document), code)):
            return chrome_lab.chrome_status("blowhorn.exe", {})

    def test_a_running_installed_chrome_with_a_version_and_its_profile_list_reads_true_four_times(self):
        document = {"installed": True, "version": "142.0.7444.59", "running": True, "local_state": {"state": "ok"}}
        self.assertEqual(self.status(document), (True, True, True, True))

    def test_a_stopped_chrome_reads_running_false_and_an_unknown_one_none(self):
        self.assertIs(self.status({"running": False})[2], False)
        self.assertIsNone(self.status({"running": None})[2])

    def test_a_version_that_is_not_four_numbers_and_a_failed_or_garbled_run_read_false(self):
        self.assertFalse(self.status({"version": "142"})[1])
        self.assertEqual(self.status({"installed": True}, code=1), (False, False, None, False))
        with mock.patch.object(chrome_lab, "run", return_value=finished("not json")):
            self.assertEqual(chrome_lab.chrome_status("blowhorn.exe", {}), (False, False, None, False))


class ProfilesCloudTest(unittest.TestCase):
    def test_it_answers_the_profile_list_with_its_query_and_nothing_else(self):
        cloud = chrome_lab.ProfilesCloud()
        try:
            with urllib.request.urlopen(f"{cloud.base}/api/profiles?orgId=x&page=0", timeout=10) as answer:
                listed = json.load(answer)
            self.assertEqual([p["name"] for p in listed["profiles"]], [chrome_lab.LAB_PROFILE])
            with self.assertRaises(urllib.error.HTTPError) as refused:
                urllib.request.urlopen(f"{cloud.base}/api/schedules", timeout=10)
            self.assertEqual(refused.exception.code, 404)
        finally:
            cloud.stop()


if __name__ == "__main__":
    unittest.main()
