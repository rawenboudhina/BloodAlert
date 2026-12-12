import threading
import time


class Transport:
    """Les véhicules sont partagés : le Semaphore compte ceux qui sont libres."""

    def __init__(self, nb_vehicules, duree, file):
        self.vehicules = threading.Semaphore(nb_vehicules)  
        self.duree = duree
        self.file = file
        self.threads = []

    def attendre_vehicule(self):
        self.vehicules.acquire()        

    def rendre_vehicule(self):
        self.vehicules.release()

    def lancer(self, demande):
        threads_actifs = []

        for t in self.threads:
            if t.is_alive():
                threads_actifs.append(t)

        self.threads = threads_actifs

        t = threading.Thread(target=self.livrer, args=(demande,))
        self.threads.append(t)
        t.start()

    def livrer(self, demande):
        try:
            self.file.changer_statut(demande, 'EN_LIVRAISON')
            time.sleep(self.duree)       # trajet simulé
            self.file.changer_statut(demande, 'LIVREE')
        finally:
            self.rendre_vehicule()       # rendre le jeton même en cas d'erreur

    def attendre_fin(self):
        for t in self.threads:
            t.join()
