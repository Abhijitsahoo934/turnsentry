import unittest
from examples.booking_audit import fixture


class BookingAuditTests(unittest.TestCase):
    pay = (1, "pay", "A", "success")
    reserve = (2, "reserve", "A", "success")

    def test_retry(self):
        self.assertEqual(fixture([self.pay, (2, "reserve", "A", "failed"),
                                  (3, "reserve", "A", "success")]), [])

    def test_duplicate(self):
        self.assertEqual(fixture([self.pay, self.reserve, (3, "reserve", "A", "success")]),
                         [{"code": "duplicate_success", "row": 3, "action": "reserve"}])

    def test_reference_isolation(self):
        self.assertEqual(fixture([self.pay, (2, "reserve", "B", "success")])[0]["code"],
                         "missing_prerequisite")

    def test_sequence_order(self):
        self.assertEqual(fixture([self.reserve, self.pay]), [])

    def test_failed_payment(self):
        self.assertEqual(fixture([(1, "pay", "A", "failed"), self.reserve])[0]["code"],
                         "missing_prerequisite")

    def test_reject_incomplete_records(self):
        for rows in ([], [(1, "cancel", "A", "success")], [(1, "pay", "", "success")],
                     [(1, "pay", "A", "pending")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                fixture(rows)
