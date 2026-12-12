import threading
import time
import unittest

from config import GROUPES
from network.client import requete
from network.serveur import Serveur
from services.stock import Stock


def stock_de_test(o_moins=5, autres=10):
    return Stock({g: (o_moins if g == 'O-' else autres) for g in GROUPES})


def demande(groupe='O-', quantite=1, priorite=1, hopital='Hôpital A'):
    return {'action': 'DEMANDE', 'hopital': hopital, 'groupe': groupe,
            'quantite': quantite, 'priorite': priorite}


class TestReseau(unittest.TestCase):
    def setUp(self):
        self.serveur = Serveur(port=0, duree=0.05, stock=stock_de_test())   # port 0 : libre
        self.serveur.demarrer()

    def tearDown(self):
        self.serveur.arreter()

    def etat(self):
        return requete(self.serveur.adresse, {'action': 'ETAT'})

    def attendre_fin(self, nombre):
        """Attend que `nombre` demandes soient traitées (livrées ou refusées)."""
        limite = time.monotonic() + 3
        while time.monotonic() < limite:
            etat = self.etat()
            if len(etat['demandes']) == nombre and all(
                    d['statut'] in ('LIVREE', 'REFUSEE') for d in etat['demandes']):
                return etat
            time.sleep(0.02)
        self.fail('Demandes non traitées à temps')

    def test_demande_livree(self):
        self.assertTrue(requete(self.serveur.adresse, demande(quantite=2))['ok'])
        etat = self.attendre_fin(1)
        self.assertEqual(etat['demandes'][0]['statut'], 'LIVREE')
        self.assertEqual(etat['stock']['O-'], 3)

    def test_demande_refusee_sans_retrait(self):
        requete(self.serveur.adresse, demande(quantite=99))
        etat = self.attendre_fin(1)
        self.assertEqual(etat['demandes'][0]['statut'], 'REFUSEE')
        self.assertEqual(etat['stock']['O-'], 5)

    def test_don(self):
        don = {'action': 'DON', 'hopital': 'Hôpital B', 'groupe': 'O-', 'quantite': 3}
        self.assertEqual(requete(self.serveur.adresse, don)['total'], 8)

    def test_requetes_invalides(self):
        for mauvais in (demande(groupe='Z+'), demande(quantite=-1), demande(priorite=9),
                        {'action': 'INCONNUE'}, {'sans': 'action'}, [1, 2]):
            self.assertFalse(requete(self.serveur.adresse, mauvais)['ok'])

    def test_cinq_hopitaux_en_meme_temps(self):
        """5 clients simultanés (5 threads serveur) : aucune poche perdue ou doublée."""
        threads = [threading.Thread(target=requete, args=(self.serveur.adresse, demande('O+')))
                   for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        etat = self.attendre_fin(5)
        self.assertEqual(sorted(d['id'] for d in etat['demandes']), [1, 2, 3, 4, 5])
        self.assertEqual(etat['stock']['O+'], 5)


if __name__ == '__main__':
    unittest.main()
