# -*- coding: utf-8 -*-
import unittest
from unittest.mock import patch
from src import actions, cerveau, vm
from src.modele import ModeleIndisponible
from src.noyau import Noyau, est_oui, veut_partir

MACHINES = ["FW-PFSENSE01", "CLI-TEST01", "SRV-AD_01", "CLI-WIN11-01", "SRV-WEB01",
            "SRV-DB01", "SOC-WAZUH01", "Kali_Linux"]

class FausseInterface:
    def __init__(self, accepte):
        self.accepte, self.dits, self.affiches, self.questions = accepte, [], [], []
    def dire(self, t): self.dits.append(t)
    def afficher(self, t): self.affiches.append(t)
    def confirmer(self, q):
        self.questions.append(q)
        return self.accepte

class TestPhrases(unittest.TestCase):
    def test_confirmation(self):
        for r in ("y", "oui", "Oui, vas-y.", "o", "ok", "D’accord"):
            self.assertTrue(est_oui(r), r)
        for r in ("", "n", "non", "non, ne lance pas", "gomme", "ne fais pas ça", "bonjour"):
            self.assertFalse(est_oui(r), r)

    def test_depart(self):
        self.assertTrue(veut_partir("Au revoir Jarvis."))
        self.assertTrue(veut_partir("quitter"))
        self.assertFalse(veut_partir("stop la vm kali"))

    def test_recherche_machine(self):
        for phrase, attendu in {"lance la VM Windows": ["CLI-WIN11-01"], "démarre Kali": ["Kali_Linux"],
                                "démarre kelly linux": ["Kali_Linux"], "éteins SRV-WEB01": ["SRV-WEB01"],
                                "lance le serveur web": ["SRV-WEB01"], "lance pfsens": ["FW-PFSENSE01"],
                                "lance windows 11": ["CLI-WIN11-01"], "lance la vm 01": [],
                                "lance la vm toto": []}.items():
            self.assertEqual(vm.chercher(phrase, MACHINES), attendu, phrase)
        self.assertGreater(len(vm.chercher("lance un srv", MACHINES)), 1)

class TestCommandes(unittest.TestCase):
    def test_blocage(self):
        for c in ("rm -rf /", "ls /mnt/c/Users", "touch /mnt/d/x", "powershell.exe -c ls"):
            self.assertFalse(actions.valider([c])[0], c)
        self.assertTrue(actions.valider(["mkdir -p ~/projets/demo"])[0])

    def test_shell_partage_et_arret(self):
        self.assertEqual(actions.executer(["cd /tmp", "pwd"]), (True, "/tmp"))
        self.assertEqual(actions.executer(["echo a", "false", "echo b"]), (False, "a"))

class TestVM(unittest.TestCase):
    def jouer(self, demande, plan, accepte=True, allumees=()):
        ui, appels = FausseInterface(accepte), []
        def vbox(*args):
            if args[0] == "list":
                return "".join(f'"{n}" {{x}}\n' for n in (allumees if args[1] == "runningvms" else MACHINES))
            appels.append(args)
            return ""
        with patch.object(vm, "_vbox", vbox), patch.object(cerveau, "router_vm", return_value=plan), \
             patch.object(vm, "iso_locale", return_value="x.iso"):
            Noyau(ui).traiter(demande)
        return ui, appels

    def test_demarrage(self):
        ui, appels = self.jouer("lance la VM Windows", {"action": "demarrer", "nom": "Windows"})
        self.assertEqual(appels, [("startvm", "CLI-WIN11-01", "--type", "gui")])
        self.assertEqual(len(ui.questions), 1)

    def test_refus(self):
        for demande, plan in (("lance la VM Windows", {"action": "demarrer"}),
                              ("crée une vm debian", {"action": "creer", "nom": "labo"}),
                              ("restaure la vm kali", {"action": "restaurer", "snapnom": "s1"})):
            ui, appels = self.jouer(demande, plan, accepte=False)
            self.assertEqual((appels, len(ui.questions)), ([], 1), demande)

    def test_sans_mot_vm(self):
        self.assertEqual(self.jouer("éteins Kali", {"action": "arreter"}, allumees=["Kali_Linux"])[1],
                         [("controlvm", "Kali_Linux", "acpipowerbutton")])

    def test_deja_allumee_inconnue_ou_existante(self):
        for demande, plan in (("lance la vm kali", {"action": "demarrer"}),
                              ("lance la vm toto", {"action": "demarrer", "nom": "toto"}),
                              ("crée une vm", {"action": "creer", "nom": "cli-test01"})):
            ui, appels = self.jouer(demande, plan, allumees=["Kali_Linux"])
            self.assertEqual((appels, ui.questions), ([], []), demande)

    def test_creation_stoppee_a_la_premiere_erreur(self):
        with patch.object(vm, "_vbox", side_effect=vm.ErreurVM("existe")) as vbox:
            self.assertRaises(vm.ErreurVM, vm.creer_et_demarrer, "labo")
        self.assertEqual(vbox.call_count, 1)

    def test_modele_indisponible(self):
        ui = FausseInterface(True)
        with patch.object(cerveau, "router_vm", side_effect=ModeleIndisponible("Ollama ne répond pas")):
            self.assertTrue(Noyau(ui).traiter("liste mes vm"))
        self.assertIn("Ollama ne répond pas", ui.dits[0])

if __name__ == "__main__":
    unittest.main()
