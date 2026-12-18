# -*- coding: utf-8 -*-
"""
Cœur de JARVIS, commun aux modes vocal et texte : aiguille chaque demande vers
les VM, les commandes shell ou la conversation.

L'interface reçue fournit :
  dire(texte)          répond à l'utilisateur
  afficher(texte)      montre un détail à l'écran (plan, sortie de commande)
  confirmer(question)  renvoie True seulement si l'utilisateur accepte
"""
import re
from src import actions, cerveau, vm
from src.modele import ModeleIndisponible

OUI = re.compile(r"\b(oui|ouais|yes|y|o|ok|okay|go|vas[- ]y|allez|d'accord|confirme|exécute|execute|"
                 r"lance|fais[- ]le|c'est bon)\b")
NON = re.compile(r"\b(non|no|n|ne|pas|jamais|annule|annuler|stop|arrête|arrete|attends)\b")

ADIEUX = re.compile(r"\b(au revoir|bonne nuit|mets-toi en veille|éteins-toi)\b")
ADIEUX_SEULS = {"quitte", "quitter", "exit", "quit", "stop", "à plus", "a plus", "c'est bon merci"}

RAM_MO = (512, 16384)
DISQUE_GO = (5, 200)

def est_oui(reponse):
    """Dans le doute, c'est non : « non, ne lance pas » ne doit rien exécuter."""
    r = reponse.lower().replace("’", "'")
    return bool(OUI.search(r)) and not NON.search(r)

def veut_partir(demande):
    d = demande.lower().replace("’", "'").strip(" .!?,")
    return d in ADIEUX_SEULS or bool(ADIEUX.search(d))

def _borner(valeur, defaut, bornes):
    try:
        return min(max(int(valeur), bornes[0]), bornes[1])
    except (TypeError, ValueError):
        return defaut

class Noyau:
    def __init__(self, interface):
        self.ui = interface

    def traiter(self, demande):
        """Traite une demande. Renvoie False s'il faut quitter."""
        if veut_partir(demande):
            self.ui.dire("Je me mets en veille, Maître. À bientôt.")
            return False
        try:
            if self._concerne_vm(demande):
                self._gerer_vm(demande)
            elif cerveau.est_action(demande):
                self._gerer_commandes(demande)
            else:
                self.ui.dire(cerveau.repondre(demande))
        except ModeleIndisponible as e:
            self.ui.dire(f"Désolé Maître, {e}.")
        except vm.ErreurVM as e:
            self.ui.afficher(str(e))
            self.ui.dire("L'opération a échoué, Maître. Le détail est à l'écran.")
        return True

    def _concerne_vm(self, demande):
        if cerveau.est_demande_vm(demande):
            return True
        # « démarre Kali » : pas de mot « VM », mais le nom d'une machine connue
        if cerveau.est_action(demande) or not cerveau.est_ordre_vm(demande):
            return False
        try:
            return bool(vm.chercher(demande, vm.noms()))
        except vm.ErreurVM:
            return False

    def _confirmer(self, plan, question):
        self.ui.afficher("── Plan ──\n" + plan)
        if self.ui.confirmer(question):
            return True
        self.ui.dire("Très bien, j'annule.")
        return False

    # --- commandes shell ---

    def _gerer_commandes(self, demande):
        explication, commandes = actions.generer(demande)
        if not commandes:
            self.ui.dire(explication or "Je ne peux pas faire ça, Maître.")
            return
        ok, raison = actions.valider(commandes)
        if not ok:
            self.ui.dire("Je refuse pour raison de sécurité. " + raison)
            return
        plan = "\n".join([explication] + [f"  $ {c}" for c in commandes])
        if not self._confirmer(plan, "J'ai préparé le plan, Maître. Dois-je exécuter ?"):
            return
        reussi, sortie = actions.executer(commandes)
        self.ui.afficher(sortie[-800:])
        self.ui.dire("C'est fait, Maître." if reussi
                     else "Une commande a échoué, Maître. Je me suis arrêté là.")

    # --- machines virtuelles ---

    def _gerer_vm(self, demande):
        plan = cerveau.router_vm(demande)
        action = plan.get("action")
        if action == "lister":
            etat = vm.lister()
            self.ui.dire("Voici l'état de vos machines, Maître.")
            self.ui.afficher(etat)
        elif action == "creer":
            self._creer_vm(demande, plan)
        elif action in ("demarrer", "arreter", "snapshot", "restaurer"):
            nom = self._choisir_vm(demande, plan)
            if nom:
                self._agir_vm(action, nom, str(plan.get("snapnom") or "").strip())
        else:
            self.ui.dire("Je n'ai pas compris ce que vous voulez faire de la machine, Maître.")

    def _choisir_vm(self, demande, plan):
        machines = vm.noms()
        # les mots de l'utilisateur priment sur le nom extrait par le modèle
        trouvees = vm.chercher(demande, machines) or vm.chercher(str(plan.get("nom") or ""), machines)
        if len(trouvees) == 1:
            return trouvees[0]
        self.ui.afficher("\n".join(trouvees or machines))
        self.ui.dire("Plusieurs machines correspondent, Maître. Redemandez avec le nom complet." if trouvees
                     else "Je ne trouve pas cette machine, Maître. Voici celles que je connais.")
        return None

    def _agir_vm(self, action, nom, snap):
        if action in ("demarrer", "arreter") and vm.est_allumee(nom) == (action == "demarrer"):
            self.ui.dire(f"La machine {nom} est déjà {'allumée' if action == 'demarrer' else 'éteinte'}, Maître.")
            return
        if action == "restaurer" and not snap:
            self.ui.dire("Redemandez avec le nom du snapshot à restaurer, Maître.")
            return
        snap = snap or "snap"
        plan, faire, bilan = {
            "demarrer": (f"Démarrer la VM « {nom} »", lambda: vm.demarrer(nom),
                         f"La machine {nom} démarre, Maître."),
            "arreter": (f"Arrêter la VM « {nom} »", lambda: vm.arreter(nom),
                        f"J'ai demandé l'arrêt de {nom}, Maître."),
            "snapshot": (f"Créer le snapshot « {snap} » de « {nom} »", lambda: vm.snapshot(nom, snap),
                         f"Le snapshot {snap} est créé, Maître."),
            "restaurer": (f"Restaurer « {nom} » au snapshot « {snap} », l'état actuel sera perdu",
                          lambda: vm.restaurer(nom, snap), f"La machine {nom} est restaurée, Maître."),
        }[action]
        if self._confirmer(plan, f"{plan}. Vous confirmez ?"):
            self.ui.afficher(faire().strip())
            self.ui.dire(bilan)

    def _creer_vm(self, demande, plan):
        cle = vm.identifier_os(demande)
        nom = re.sub(r"[^\w.-]+", "-", str(plan.get("nom") or "")).strip("-.") or cle or "nouvelle-vm"
        if nom.lower() in (n.lower() for n in vm.noms()):
            self.ui.dire(f"Une machine nommée {nom} existe déjà, Maître. Choisissez un autre nom.")
            return
        ram = _borner(plan.get("ram"), 4096, RAM_MO)
        disque = _borner(plan.get("disque"), 25, DISQUE_GO)
        taille = f"{ram} Mo de RAM, {disque} Go de disque"
        if cle:
            iso = "ISO déjà téléchargée" if vm.iso_locale(cle) else "ISO à télécharger, parfois plusieurs Go"
            detail = f"Installer {vm.CATALOGUE[cle][0]} dans la VM « {nom} » : {taille}, {iso}"
        else:
            detail = f"Créer la VM vide « {nom} » : {taille}"
        if not self._confirmer(detail, f"{detail}. Vous confirmez ?"):
            return
        iso_win = None
        if cle:
            if not vm.iso_locale(cle):
                self.ui.dire("Je télécharge l'ISO, Maître. Ça peut prendre plusieurs minutes.")
            iso_win = vm.telecharger_iso(cle)
        self.ui.afficher(vm.creer_et_demarrer(nom, cle, ram, disque, iso_win).strip())
        self.ui.dire(f"La machine {nom} est créée et démarrée, Maître."
                     + (" Il vous reste à suivre l'installeur." if cle else ""))
