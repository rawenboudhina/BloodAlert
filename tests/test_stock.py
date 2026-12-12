import threading
import time
import unittest

from services.stock import Stock


class StockSansVerrou(Stock):

    def reserver(self, groupe, quantite):
        if self.poches[groupe] >= quantite:
            time.sleep(0.01)            
            self.poches[groupe] -= quantite
            return True
        return False


def lancer_en_meme_temps(fonction, nombre):
    threads = [threading.Thread(target=fonction) for _ in range(nombre)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


class TestStock(unittest.TestCase):
    def reservations_reussies(self, stock):
        resultats = []
        lancer_en_meme_temps(lambda: resultats.append(stock.reserver('O-', 1)), 20)
        return sum(resultats)

    def test_derniere_poche(self):
        sans = self.reservations_reussies(StockSansVerrou({'O-': 1}))
        avec = self.reservations_reussies(Stock({'O-': 1}))
        print(f'\nSans Lock : {sans} réservations pour 1 poche | Avec Lock : {avec}')
        self.assertGreater(sans, 1)      
        self.assertEqual(avec, 1)

    def test_dons_et_reservations(self):
        stock = Stock({'A+': 100})
        threads = [threading.Thread(target=stock.ajouter, args=('A+', 1)) for _ in range(50)]
        threads += [threading.Thread(target=stock.reserver, args=('A+', 1)) for _ in range(50)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(stock.bilan()['A+'], 100)

    def test_refus_sans_retrait(self):
        stock = Stock({'B-': 2})
        self.assertFalse(stock.reserver('B-', 3))
        self.assertEqual(stock.bilan()['B-'], 2)


if __name__ == '__main__':
    unittest.main()
