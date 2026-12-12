import time
import unittest

from config import GROUPES
from hopitaux import lancer
from network.client import requete
from network.serveur import Serveur
from services.stock import Stock


class TestHopitaux(unittest.TestCase):
    def test_trois_processus_un_seul_serveur(self):
        stock = Stock({g: 10 for g in GROUPES})
        serveur = Serveur(port=0, duree=0.05, stock=stock)  
        serveur.demarrer()
        try:
            hopitaux = [('Hôpital A', 1), ('Hôpital B', 2), ('Hôpital C', 3)]
            codes = lancer(hopitaux, nombre=2, adresse=serveur.adresse, pause=0)
            self.assertEqual(codes, [0, 0, 0])               
            limite = time.monotonic() + 5
            while time.monotonic() < limite:
                demandes = requete(serveur.adresse, {'action': 'ETAT'})['demandes']
                if len(demandes) == 6 and all(d['statut'] in ('LIVREE', 'REFUSEE') for d in demandes):
                    break
                time.sleep(0.05)
            self.assertEqual(len(demandes), 6)                                        
            self.assertEqual({d['hopital'] for d in demandes}, {n for n, _ in hopitaux})
            self.assertEqual(len({d['id'] for d in demandes}), 6)                   
        finally:
            serveur.arreter()


if __name__ == '__main__':
    unittest.main()
