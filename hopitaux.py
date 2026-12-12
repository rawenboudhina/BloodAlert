import multiprocessing
import sys
import time

from config import ADRESSE, PORT
from network.client import requete


def hopital(nom, priorite, nombre=3, adresse=(ADRESSE, PORT), pause=0.5):
    for _ in range(nombre):
        reponse = requete(adresse, {'action': 'DEMANDE', 'hopital': nom,
                                    'groupe': 'O+', 'quantite': 1, 'priorite': priorite})
        print(f"{nom} : demande n°{reponse.get('id')} (priorité {priorite})", flush=True)
        time.sleep(pause)


def lancer(hopitaux, nombre=3, adresse=(ADRESSE, PORT), pause=0.5):
    contexte = multiprocessing.get_context('spawn')
    processus = [contexte.Process(target=hopital, args=(nom, priorite, nombre, adresse, pause))
                 for nom, priorite in hopitaux]
    for p in processus:
        p.start()
    for p in processus:
        p.join()
    return [p.exitcode for p in processus]


if __name__ == '__main__':
    if len(sys.argv) >= 3:                      
        hopital(sys.argv[1], int(sys.argv[2]))
    else:                                        # trois hôpitaux = trois processus
        lancer([('Hôpital A', 1), ('Hôpital B', 2), ('Hôpital C', 3)])
