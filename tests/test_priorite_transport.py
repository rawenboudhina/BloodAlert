import unittest
from network.serveur import Serveur
from network.client import requete
from tests.test_reseau import demande, stock_de_test


class TestPrioriteTransport(unittest.TestCase):
    def test_urgence_avant_normales(self):
        serveur = Serveur(port=0, duree=0.05, stock=stock_de_test(o_moins=1))
        serveur.transport.attendre_vehicule()
        serveur.transport.attendre_vehicule()
        serveur.demarrer()
        try:
            for p in (3, 3, 1):
                requete(serveur.adresse, demande(priorite=p))
            self.assertEqual(serveur.stock.bilan()['O-'], 1)
        finally:
            serveur.transport.rendre_vehicule()
            serveur.transport.rendre_vehicule()
            serveur.arreter()
        self.assertEqual([d['statut'] for d in serveur.file.lister()],
                         ['REFUSEE', 'REFUSEE', 'LIVREE'])
        self.assertFalse(serveur.consommateur.is_alive())

    def test_arret_file_vide(self):
        serveur = Serveur(port=0)
        serveur.demarrer()
        serveur.arreter()
        self.assertFalse(serveur.consommateur.is_alive())
        sem = serveur.transport.vehicules
        self.assertTrue(sem.acquire(blocking=False))
        self.assertTrue(sem.acquire(blocking=False))
        self.assertFalse(sem.acquire(blocking=False))
        sem.release()
        sem.release()


if __name__ == '__main__':
    unittest.main()
