import threading
import time
import unittest

from services.file_urgences import Demande, FileUrgences
from services.transport import Transport


class TestTransport(unittest.TestCase):
    def test_six_livraisons_deux_vehicules(self):
        """6 livraisons à faire, 2 véhicules : jamais plus de 2 en route en même temps."""
        file = FileUrgences()
        transport = Transport(2, 0.15, file)
        demandes = [Demande(i, 'Hôpital A', 'O+', 1, 1) for i in range(6)]

        def tout_envoyer():
            for demande in demandes:
                transport.attendre_vehicule()   

        envoi = threading.Thread(target=tout_envoyer)
        envoi.start()
        maximum = 0
        limite = time.monotonic() + 5
        while time.monotonic() < limite and any(d.statut != 'LIVREE' for d in demandes):
            en_route = sum(d.statut == 'EN_LIVRAISON' for d in demandes)
            maximum = max(maximum, en_route)
            time.sleep(0.01)
        envoi.join()
        print(f'\nMaximum de livraisons simultanées : {maximum}')
        self.assertEqual(maximum, 2)
        self.assertTrue(all(d.statut == 'LIVREE' for d in demandes))


if __name__ == '__main__':
    unittest.main()
