import unittest

from evidence_match.matching import Proposal, REQUIREMENTS, verify


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.note = "I calibrated a temperature probe at the loading bay."
        self.notes = {"n1": self.note, "n2": "I watched a rollback rehearsal."}

    def claim(self, quote=None, profile="p", note="n1", requirement="calibration"):
        return Proposal(profile, requirement, note, self.note if quote is None else quote)

    def test_exact_citation_is_recoverable_from_profile(self):
        decision = verify("p", self.notes, [self.claim()])["calibration"]
        self.assertEqual(decision.status, "supported")
        self.assertEqual(len(decision.citations), 1)
        citation = decision.citations[0]
        self.assertEqual(citation.quote, self.notes[citation.note])

    def test_cannot_borrow_a_note_from_another_profile(self):
        proposals = [self.claim(profile="another"), self.claim(note="other-profile-note")]
        decision = verify("p", self.notes, proposals)["calibration"]
        self.assertEqual(decision.status, "needs_review")
        self.assertEqual([r.reason for r in decision.rejections], ["note_outside_profile"])
        self.assertFalse(decision.citations)

    def test_edited_and_partial_quotes_fail(self):
        for quote in (self.note[:-1], self.note.upper(), "I calibrated a probe."):
            with self.subTest(quote=quote):
                decision = verify("p", self.notes, [self.claim(quote)])["calibration"]
                self.assertEqual(decision.status, "needs_review")
                self.assertEqual(decision.rejections[0].reason, "quote_does_not_match_full_note")

    def test_witnessing_a_rehearsal_is_insufficient(self):
        claim = self.claim(self.notes["n2"], note="n2", requirement="rollback")
        decision = verify("p", self.notes, [claim])["rollback"]
        self.assertEqual(decision.status, "needs_review")
        self.assertEqual(decision.rejections[0].reason, "action_not_established")

    def test_good_and_bad_proposals_keep_an_audit_trail(self):
        proposals = [self.claim(), self.claim("Made up."), self.claim()]
        decision = verify("p", self.notes, proposals)["calibration"]
        self.assertEqual(decision.status, "supported")
        self.assertEqual(len(decision.citations), 1)
        self.assertEqual(len(decision.rejections), 1)

    def test_missing_proposals_still_produce_all_review_decisions(self):
        decisions = verify("p", self.notes, [])
        self.assertEqual(set(decisions), set(REQUIREMENTS))
        for decision in decisions.values():
            self.assertEqual((decision.status, decision.citations, decision.rejections),
                             ("needs_review", (), ()))
