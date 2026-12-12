import threading


class Stock:
    """Poches de sang par groupe, partagées par tous les threads du serveur."""

    def __init__(self, quantites):
        self.poches = dict(quantites)
        self.verrou = threading.Lock()

    def reserver(self, groupe, quantite):
        
        with self.verrou:
            if self.poches[groupe] < quantite:
                return False
            self.poches[groupe] -= quantite
            return True

    def ajouter(self, groupe, quantite):
        with self.verrou:                
            self.poches[groupe] += quantite
            return self.poches[groupe]

    def bilan(self):
        with self.verrou:
            return dict(self.poches)
