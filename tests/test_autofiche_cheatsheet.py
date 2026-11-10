import unittest
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

import server
from auth_engine import AuthEngine

class TestAutoFiche(unittest.TestCase):
    def setUp(self):
        self.test_db = os.path.join(BASE_DIR, "test_accounts.db")
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
        self.auth = AuthEngine(self.test_db)

    def tearDown(self):
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_sample(self):
        self.assertTrue(len(server.SAMPLE_COURS) > 50)

    def test_account_creation_and_payload(self):
        # 1. Register student account
        ok, res = self.auth.register("etudiant@univ.fr", "Revision2026!", "Etudiant")
        self.assertTrue(ok)
        self.assertIn("token", res)
        self.assertEqual(res["user"]["email"], "etudiant@univ.fr")
        self.assertEqual(res["user"]["tier"], "free")
        self.assertEqual(res["user"]["credits"], 20)

        # 2. Verify token payload
        token = res["token"]
        ok_v, payload = self.auth.verify_token(token)
        self.assertTrue(ok_v)
        self.assertEqual(payload["email"], "etudiant@univ.fr")
        self.assertEqual(payload["sub"], res["user"]["sub"])

        # 3. Test login
        ok_l, res_l = self.auth.login("etudiant@univ.fr", "Revision2026!")
        self.assertTrue(ok_l)
        self.assertIn("token", res_l)

        # 4. Deduct credit for fiche generation
        ok_d, remaining = self.auth.deduct_credits(payload["sub"], amount=1)
        self.assertTrue(ok_d)
        self.assertEqual(remaining, 19)

if __name__ == "__main__":
    unittest.main()
