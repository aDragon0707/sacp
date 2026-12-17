import unittest

from examples.delivery_audit.__main__ import audit


def event(kind, receipt="deploy-2", revision="rev-2", second=2):
    return {"id":receipt,"revision":revision,"provider":"fixture-host","event":kind,"digest":"fixture",
            "time":f"2026-12-17T01:00:{second:02d}+00:00"}


def snapshot(events):
    return {"evidence_kind":"synthetic","revision":"rev-2","deployment_observations":events,
            "browser_replay":{"scope":"chromium_replay","revision":"rev-2","result":"pass","evidence_ref":"fixture/replay",
                "verified_checks":["closeup_auto","closeup_explicit","half_body_overlay_wipe"]}}


class DeliveryAuditTest(unittest.TestCase):
    def assert_deployment(self, data, expected):
        report = audit(data)
        self.assertEqual(set(report["comparison"].values()),{expected})
        return [r["state"] for r in report["findings"]]

    def test_current_deployment_and_browser_do_not_substitute_for_iphone(self):
        self.assertEqual(self.assert_deployment(snapshot([event("accepted"),event("healthy",second=3)]),True),
                         ["verified","verified","not_verified"])

    def test_old_health_cannot_finalize_current_deployment(self):
        data = snapshot([event("accepted","deploy-1","rev-1",0),event("accepted"),
                         event("healthy","deploy-1","rev-1",3)])
        self.assertEqual(self.assert_deployment(data,False)[0],"not_verified")

    def test_failed_or_rolled_back_is_not_healthy(self):
        for terminal in ("failed","rolled_back"):
            with self.subTest(terminal=terminal):
                self.assert_deployment(snapshot([event("accepted"),event("healthy",second=3),event(terminal,second=4)]),False)

    def test_tied_execution_starts_are_ambiguous(self):
        self.assert_deployment(snapshot([event("accepted"),event("accepted","other"),event("healthy",second=3)]),False)

    def test_positive_control_all_checks_and_correct_revision(self):
        data = snapshot([event("accepted"),event("healthy",second=3)])
        data["iphone_rear_camera"] = {"scope":"physical_iphone_rear_camera","revision":"rev-2",
            "result":"pass","evidence_ref":"fixture/iphone","verified_checks":["reference","live_overlay","capture_clean_original"]}
        self.assertEqual(self.assert_deployment(data,True),["verified"]*3)
        data["iphone_rear_camera"]["revision"] = "rev-1"
        self.assertEqual(self.assert_deployment(data,True)[2],"does_not_match")


if __name__ == "__main__":
    unittest.main()
