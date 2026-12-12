import threading
import time
import unittest

from services.file_urgences import FileUrgences


class TestFile(unittest.TestCase):
    def test_priorite_puis_arrivee(self):
        """Priorité 1 d'abord ; à priorité égale, premier arrivé d'abord."""
        file = FileUrgences()
        for hopital, priorite in [('a', 3), ('b', 1), ('c', 2), ('d', 1)]:
            file.ajouter(hopital, 'O+', 1, priorite)
        ordre = [file.retirer().hopital for _ in range(4)]
        self.assertEqual(ordre, ['b', 'd', 'c', 'a'])

    def test_consommateur_attend_puis_se_reveille(self):
        """Le consommateur dort sur une file vide et se réveille à l'arrivée d'une demande."""
        file = FileUrgences()
        recues = []
        consommateur = threading.Thread(target=lambda: recues.append(file.retirer()))
        consommateur.start()
        time.sleep(0.2)
        self.assertEqual(recues, [])    
        file.ajouter('a', 'O+', 1, 1)    
        consommateur.join(timeout=2)
        self.assertEqual(len(recues), 1)

    def test_ids_uniques_avec_producteurs_concurrents(self):
        file = FileUrgences()
        threads = [threading.Thread(target=file.ajouter, args=('a', 'O+', 1, 2)) for _ in range(30)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        ids = [d['id'] for d in file.lister()]
        self.assertEqual(sorted(ids), list(range(1, 31)))


if __name__ == '__main__':
    unittest.main()
