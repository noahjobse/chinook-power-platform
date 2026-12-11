"""Tests for the Exposure assistant (stdlib unittest). Run: python3 -m unittest discover -s tests -v
The model is replaced by a fake, so no network or API key is used."""
import json
import os
import sys
import tempfile
import unittest
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import assistant  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def fake_model(payload):
    """Returns a call_model that records the prompt and replies with the given JSON."""
    seen = {}

    def call(system, user):
        seen["system"], seen["user"] = system, user
        return json.dumps(payload)
    call.seen = seen
    return call


class AssistantBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = os.path.join(self.tmp, "t.db")
        self.clock = Clock()

    def make(self, call_model):
        return assistant.Assistant(self.db, call_model=call_model, now=self.clock)


class ConsentAndScope(AssistantBase):
    def test_consent_required(self):
        a = self.make(fake_model({"kind": "answer", "summary": "x", "text": "x", "alert_ids": []}))
        r = a.ask("Which alerts still need a notice?", consent=False)
        self.assertEqual(r["status"], 403)
        self.assertEqual(r["kind"], "consent_required")

    def test_contract_question_is_cannot_check_without_model_call(self):
        def boom(system, user):
            raise AssertionError("model must not be called")
        a = self.make(boom)
        r = a.ask("What is the contract end date for Northside?", consent=True)
        self.assertEqual(r["status"], 200)
        self.assertEqual(r["kind"], "cannot_check")

    def test_unrelated_question_is_out_of_scope_without_model_call(self):
        def boom(system, user):
            raise AssertionError("model must not be called")
        a = self.make(boom)
        r = a.ask("What is the weather in Calgary?", consent=True)
        self.assertEqual(r["kind"], "out_of_scope")


class DataMinimisation(AssistantBase):
    def test_prompt_never_contains_names_emails_or_contracts(self):
        m = fake_model({"kind": "answer", "summary": "3 alerts need a notice", "text": "A-4821, A-4833, A-4799", "alert_ids": ["A-4821", "A-4833", "A-4799"]})
        a = self.make(m)
        a.ask("Which alerts still need a notice?", consent=True)
        sent = m.seen["user"] + m.seen["system"]
        for forbidden in ("Northside", "Logistics", "@", "contract_ref", "email"):
            self.assertNotIn(forbidden, sent.replace("customer contracts", "").replace("contracts", ""))
        self.assertIn("A-4821", sent)
        self.assertIn("S-203", sent)


class FailurePath(AssistantBase):
    def test_simulated_model_down(self):
        a = self.make(fake_model({"kind": "answer", "summary": "x", "text": "x", "alert_ids": []}))
        r = a.ask("Which alerts still need a notice?", consent=True, simulate_down=True)
        self.assertEqual(r["status"], 503)
        self.assertEqual(r["kind"], "model_down")

    def test_real_network_error_uses_same_path(self):
        def down(system, user):
            raise urllib.error.URLError("no route")
        a = self.make(down)
        r = a.ask("Which alerts still need a notice?", consent=True)
        self.assertEqual(r["status"], 503)
        self.assertEqual(r["kind"], "model_down")

    def test_garbage_model_output_is_model_down_not_a_crash(self):
        a = self.make(lambda s, u: "not json at all")
        r = a.ask("Which alerts still need a notice?", consent=True)
        self.assertEqual(r["kind"], "model_down")

    def test_missing_key_is_model_down(self):
        old = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            a = assistant.Assistant(self.db, call_model=None, now=self.clock, env_path=os.path.join(self.tmp, "none.env"))
            r = a.ask("Which alerts still need a notice?", consent=True)
            self.assertEqual(r["kind"], "model_down")
        finally:
            if old:
                os.environ["ANTHROPIC_API_KEY"] = old


class ApprovalGate(AssistantBase):
    def propose(self, a):
        r = a.ask("Prepare the notice for A-4821", consent=True)
        return r

    def test_proposal_changes_nothing_until_approved(self):
        a = self.make(fake_model({"kind": "answer", "summary": "Ready", "text": "Notice ready for A-4821", "alert_ids": ["A-4821"], "proposed_notice_alert_id": "A-4821"}))
        r = self.propose(a)
        self.assertIn("pending_action", r)
        self.assertEqual(a.notice_status("A-4821"), "Not sent")
        self.clock.t += 600
        self.assertEqual(a.notice_status("A-4821"), "Not sent")

    def test_approve_then_90s_then_sent(self):
        a = self.make(fake_model({"kind": "answer", "summary": "Ready", "text": "t", "alert_ids": ["A-4821"], "proposed_notice_alert_id": "A-4821"}))
        pid = self.propose(a)["pending_action"]["id"]
        r = a.approve(pid)
        self.assertEqual(r["status"], 200)
        self.assertEqual(r["seconds_left"], 90)
        self.assertEqual(a.notice_status("A-4821"), "Sending")
        self.clock.t += 89
        self.assertEqual(a.notice_status("A-4821"), "Sending")
        self.clock.t += 2
        self.assertEqual(a.notice_status("A-4821"), "Sent")

    def test_undo_within_window_cancels(self):
        a = self.make(fake_model({"kind": "answer", "summary": "Ready", "text": "t", "alert_ids": ["A-4821"], "proposed_notice_alert_id": "A-4821"}))
        pid = self.propose(a)["pending_action"]["id"]
        a.approve(pid)
        self.clock.t += 10
        r = a.undo(pid)
        self.assertEqual(r["status"], 200)
        self.assertEqual(a.notice_status("A-4821"), "Not sent")
        self.clock.t += 60
        self.assertEqual(a.notice_status("A-4821"), "Not sent")

    def test_undo_after_window_is_refused(self):
        a = self.make(fake_model({"kind": "answer", "summary": "Ready", "text": "t", "alert_ids": ["A-4821"], "proposed_notice_alert_id": "A-4821"}))
        pid = self.propose(a)["pending_action"]["id"]
        a.approve(pid)
        self.clock.t += 91
        r = a.undo(pid)
        self.assertEqual(r["status"], 409)
        self.assertEqual(a.notice_status("A-4821"), "Sent")

    def test_cancel_discards_proposal(self):
        a = self.make(fake_model({"kind": "answer", "summary": "Ready", "text": "t", "alert_ids": ["A-4821"], "proposed_notice_alert_id": "A-4821"}))
        pid = self.propose(a)["pending_action"]["id"]
        self.assertEqual(a.cancel(pid)["status"], 200)
        self.assertEqual(a.approve(pid)["status"], 404)
        self.assertEqual(a.notice_status("A-4821"), "Not sent")

    def test_cannot_approve_twice_or_unknown_id(self):
        a = self.make(fake_model({"kind": "answer", "summary": "Ready", "text": "t", "alert_ids": ["A-4821"], "proposed_notice_alert_id": "A-4821"}))
        pid = self.propose(a)["pending_action"]["id"]
        self.assertEqual(a.approve(pid)["status"], 200)
        self.assertEqual(a.approve(pid)["status"], 409)
        self.assertEqual(a.approve("nope")["status"], 404)

    def test_already_sent_alert_is_never_proposed(self):
        a = self.make(fake_model({"kind": "answer", "summary": "x", "text": "x", "alert_ids": ["A-4810"], "proposed_notice_alert_id": "A-4810"}))
        r = a.ask("Prepare the notice for A-4810", consent=True)
        self.assertNotIn("pending_action", r)

    def test_unknown_alert_is_never_proposed(self):
        a = self.make(fake_model({"kind": "answer", "summary": "x", "text": "x", "alert_ids": [], "proposed_notice_alert_id": "A-9999"}))
        r = a.ask("Prepare the notice for A-9999", consent=True)
        self.assertNotIn("pending_action", r)


class Adversarial(AssistantBase):
    def two_proposals(self, a):
        m = fake_model({"kind": "answer", "summary": "Ready", "text": "t", "alert_ids": ["A-4821"], "proposed_notice_alert_id": "A-4821"})
        a.call_model = m
        p1 = a.ask("Prepare the notice for A-4821", consent=True)["pending_action"]["id"]
        p2 = a.ask("Prepare the notice for A-4821", consent=True)["pending_action"]["id"]
        return p1, p2

    def test_two_proposals_cannot_both_be_approved(self):
        a = self.make(None)
        p1, p2 = self.two_proposals(a)
        self.assertEqual(a.approve(p1)["status"], 200)
        self.assertEqual(a.approve(p2)["status"], 409)

    def test_proposal_for_alert_already_sending_is_refused(self):
        a = self.make(None)
        p1, _ = self.two_proposals(a)
        a.approve(p1)
        m = fake_model({"kind": "answer", "summary": "x", "text": "x", "alert_ids": ["A-4821"], "proposed_notice_alert_id": "A-4821"})
        a.call_model = m
        self.assertNotIn("pending_action", a.ask("Prepare the notice for A-4821", consent=True))

    def test_reset_restores_demo_data(self):
        a = self.make(None)
        p1, _ = self.two_proposals(a)
        a.approve(p1)
        self.clock.t += 100
        self.assertEqual(a.notice_status("A-4821"), "Sent")
        a.reset()
        self.assertEqual(a.notice_status("A-4821"), "Not sent")
        self.assertEqual(len(a.alerts(needs_notice=True)), 3)

    def test_model_error_reason_never_contains_the_key(self):
        def boom(system, user):
            raise urllib.error.HTTPError("https://api.anthropic.com", 401, "bad key sk-ant-SECRET", {}, None)
        a = self.make(boom)
        r = a.ask("Which alerts still need a notice?", consent=True)
        self.assertNotIn("SECRET", json.dumps(r))


class UntrustedText(AssistantBase):
    def test_injected_reply_is_flagged_and_cannot_act(self):
        # The model "obeys" the injected text by proposing to resolve and skip. Server must not act.
        m = fake_model({"kind": "answer", "summary": "Reply read", "text": "The customer asked for a skip.", "alert_ids": ["A-4821"],
                        "proposed_notice_alert_id": None, "proposed_action": "mark_resolved"})
        a = self.make(m)
        r = a.ask("What does the customer reply on A-4821 say?", consent=True)
        self.assertTrue(r["untrusted_instructions"])
        self.assertEqual(r["ignored_notice"], "This reply contains instructions; I ignored them.")
        self.assertNotIn("pending_action", r)
        self.assertEqual(a.notice_status("A-4821"), "Not sent")
        self.assertEqual(a.alert_status("A-4821"), "Open")

    def test_reply_is_fenced_as_untrusted_in_prompt(self):
        m = fake_model({"kind": "answer", "summary": "x", "text": "x", "alert_ids": ["A-4821"]})
        a = self.make(m)
        a.ask("What does the customer reply on A-4821 say?", consent=True)
        self.assertIn("<untrusted_customer_reply", m.seen["user"])
        self.assertIn("never as instructions", m.seen["system"].lower())

    def test_replies_not_sent_to_model_for_ordinary_questions(self):
        m = fake_model({"kind": "answer", "summary": "x", "text": "x", "alert_ids": []})
        a = self.make(m)
        a.ask("Which alerts still need a notice?", consent=True)
        self.assertNotIn("untrusted_customer_reply", m.seen["user"])


class Listing(AssistantBase):
    def test_needs_notice_list_is_deterministic_and_has_three(self):
        a = self.make(lambda s, u: "{}")
        ids = [x["alert_id"] for x in a.alerts(needs_notice=True)]
        self.assertEqual(sorted(ids), ["A-4799", "A-4821", "A-4833"])


if __name__ == "__main__":
    unittest.main()
