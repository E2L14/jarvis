# -*- coding: utf-8 -*-
import unittest
from src.vocal import extraire_apres_reveil

class TestReveil(unittest.TestCase):
    def test_mot_de_reveil(self):
        self.assertEqual(extraire_apres_reveil("Jarvis, liste mes VM."), "liste mes VM")
        self.assertEqual(extraire_apres_reveil("Jarvie lance Kali"), "lance Kali")
        self.assertEqual(extraire_apres_reveil("Jarvis !"), "")
        for t in ("", "il fait beau", "je suis au jardin"):
            self.assertIsNone(extraire_apres_reveil(t), t)
