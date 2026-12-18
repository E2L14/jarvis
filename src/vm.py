# -*- coding: utf-8 -*-
"""Machines VirtualBox (côté Windows) : recherche, démarrage, arrêt, création, ISO."""
import difflib, glob, os, re, subprocess, unicodedata
import requests

VBOX = "/mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe"
DOSSIER_VM_WIN = "D:\\VM"
ISO_DIR_WSL = "/mnt/d/ISO"              # où on stocke les ISO (vu depuis WSL)
ISO_DIR_WIN = "D:\\ISO"                 # même dossier, vu depuis Windows

# OS installables : nom, page officielle, modèle de nom de fichier, type VirtualBox.
# Les versions changent souvent, donc le nom exact de l'ISO est lu sur la page.
CATALOGUE = {
    "kali":   ("Kali Linux", "https://cdimage.kali.org/current/",
               r"kali-linux-[\d.]+-installer-amd64\.iso", "Debian_64"),
    "ubuntu": ("Ubuntu", "https://releases.ubuntu.com/24.04/",
               r"ubuntu-[\d.]+-desktop-amd64\.iso", "Ubuntu_64"),
    "debian": ("Debian", "https://cdimage.debian.org/debian-cd/current/amd64/iso-cd/",
               r"debian-[\d.]+-amd64-netinst\.iso", "Debian_64"),
}

# transcriptions approximatives rencontrées à l'oral
VARIANTES = {
    "kali": ["kali","kelly","caly","callie","khali","cali"],
    "ubuntu": ["ubuntu","ubontu","ubountu","bountu"],
    "debian": ["debian","debiane"],
}

class ErreurVM(Exception):
    """Échec d'une opération VirtualBox ou d'un téléchargement."""

def _vbox(*args):
    """Lance VBoxManage et renvoie sa sortie ; lève ErreurVM en cas d'échec."""
    try:
        r = subprocess.run([VBOX, *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ErreurVM(f"VBoxManage inutilisable : {e}") from e
    if r.returncode != 0:
        raise ErreurVM((r.stderr or r.stdout).strip() or f"VBoxManage a échoué ({r.returncode})")
    return r.stdout + r.stderr

# --- recherche d'une machine à partir d'une phrase ---

def _mots(texte):
    """« CLI-WIN11_01 » -> ['cli', 'win', '11', '01']"""
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"\bwindows", "win", t)
    mots = re.findall(r"[a-z]+|\d+", t)
    for cle, variantes in VARIANTES.items():
        mots = [cle if m in variantes else m for m in mots]
    return mots

def noms(quoi="vms"):
    trouves = re.findall(r'^"(.+)" \{', _vbox("list", quoi), re.M)
    return [n for n in trouves if n != "<inaccessible>"]

def chercher(texte, machines):
    """Renvoie les machines qui correspondent le mieux au texte (liste vide si aucune)."""
    demande = _mots(texte)
    phrase = " " + " ".join(demande) + " "
    exactes = [n for n in machines if " " + " ".join(_mots(n)) + " " in phrase]
    if exactes:
        longueur = max(len(_mots(n)) for n in exactes)
        return [n for n in exactes if len(_mots(n)) == longueur]
    scores = {}
    for nom in machines:
        score = 0
        for mot in set(_mots(nom)):
            if mot in demande:
                score += 1 if mot.isdigit() else 3
            elif len(mot) >= 5 and difflib.get_close_matches(mot, demande, 1, 0.8):
                score += 2
        scores[nom] = score
    meilleur = max(scores.values(), default=0)
    # un numéro seul (« 01 ») ne suffit pas à désigner une machine
    return [n for n, s in scores.items() if s == meilleur] if meilleur >= 2 else []

def identifier_os(demande):
    mots = _mots(demande)
    return next((cle for cle in CATALOGUE if cle in mots), None)

# --- ISO ---

def iso_locale(cle):
    """Nom de l'ISO déjà téléchargée la plus récente, ou None."""
    motif = re.compile(CATALOGUE[cle][2])
    fichiers = [f for f in glob.glob(os.path.join(ISO_DIR_WSL, "*.iso"))
                if motif.fullmatch(os.path.basename(f))]
    return os.path.basename(max(fichiers, key=os.path.getmtime)) if fichiers else None

def derniere_iso(cle):
    """Adresse de l'ISO la plus récente sur le site officiel."""
    _, page, motif, _ = CATALOGUE[cle]
    try:
        r = requests.get(page, timeout=30)
        r.raise_for_status()
    except requests.RequestException as e:
        raise ErreurVM(f"page de téléchargement inaccessible : {e}") from e
    versions = re.findall(rf'href="({motif})"', r.text)
    if not versions:
        raise ErreurVM(f"aucune ISO trouvée sur {page}")
    return page + max(versions, key=lambda f: [int(n) for n in re.findall(r"\d+", f)])

def telecharger_iso(cle):
    """Télécharge l'ISO si elle est absente et renvoie son chemin Windows."""
    fichier = iso_locale(cle)
    if not fichier:
        url = derniere_iso(cle)
        fichier = url.split("/")[-1]
        os.makedirs(ISO_DIR_WSL, exist_ok=True)
        final = os.path.join(ISO_DIR_WSL, fichier)
        # fichier .part : une ISO incomplète n'est jamais prise pour une bonne
        code = subprocess.run(["curl", "-fL", "-C", "-", "-o", final + ".part", url]).returncode
        if code != 0:
            raise ErreurVM(f"téléchargement interrompu (curl {code}), relancez pour reprendre")
        os.replace(final + ".part", final)
    return f"{ISO_DIR_WIN}\\{fichier}"

# --- opérations ---

def lister():
    allumees = noms("runningvms")
    return "\n".join(f"{n} : {'allumée' if n in allumees else 'éteinte'}" for n in noms()) or "Aucune VM."

def est_allumee(nom):
    return nom in noms("runningvms")

def creer_et_demarrer(nom, cle=None, ram_mo=4096, disque_go=25, iso_win=None):
    ostype = CATALOGUE[cle][3] if cle else "Linux_64"
    # en cas d'échec (nom déjà pris...) on s'arrête avant de toucher à une machine existante
    _vbox("createvm","--name",nom,"--ostype",ostype,"--register","--basefolder",DOSSIER_VM_WIN)
    _vbox("modifyvm",nom,"--memory",str(ram_mo),"--cpus","2","--nic1","nat",
          "--vram","32","--graphicscontroller","vmsvga","--ioapic","on")
    disque = f"{DOSSIER_VM_WIN}\\{nom}\\{nom}.vdi"
    _vbox("createmedium","disk","--filename",disque,"--size",str(disque_go*1024),"--format","VDI")
    _vbox("storagectl",nom,"--name","SATA","--add","sata","--controller","IntelAhci")
    _vbox("storageattach",nom,"--storagectl","SATA","--port","0","--device","0","--type","hdd","--medium",disque)
    if iso_win:
        _vbox("storagectl",nom,"--name","IDE","--add","ide")
        _vbox("storageattach",nom,"--storagectl","IDE","--port","0","--device","0","--type","dvddrive","--medium",iso_win)
    return demarrer(nom)

def demarrer(nom): return _vbox("startvm",nom,"--type","gui")
def arreter(nom):  return _vbox("controlvm",nom,"acpipowerbutton")
def snapshot(nom,s): return _vbox("snapshot",nom,"take",s)
def restaurer(nom,s): return _vbox("snapshot",nom,"restore",s)
