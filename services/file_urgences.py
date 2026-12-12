import threading


class Demande:
    def __init__(self, identifiant, hopital, groupe, quantite, priorite):
        self.id = identifiant
        self.hopital = hopital
        self.groupe = groupe
        self.quantite = quantite
        self.priorite = priorite         
        self.statut = 'EN_ATTENTE'

    def en_dict(self):
        return {
            'id': self.id,
            'hopital': self.hopital,
            'groupe': self.groupe,
            'quantite': self.quantite,
            'priorite': self.priorite,
            'statut': self.statut
        }


class FileUrgences:
    """Producteurs : les threads qui reçoivent les demandes des hôpitaux.
    Consommateur : le thread régulateur du serveur."""

    def __init__(self):
        self.fermee = False
        self.attente = []                
        self.historique = []             
        self.condition = threading.Condition()   

    def ajouter(self, hopital, groupe, quantite, priorite):
        with self.condition:
            demande = Demande(len(self.historique) + 1, hopital, groupe, quantite, priorite)
            self.historique.append(demande)
            self.attente.append(demande)
            self.attente.sort(key=lambda d: d.priorite)   
            self.condition.notify()      
            return demande.id

    def attendre_demande(self):
        # Attendre sans prendre de véhicule. Un seul consommateur retire les demandes.
        with self.condition:
            while not self.attente and not self.fermee:
                self.condition.wait()
            return bool(self.attente)

    def fermer(self):
        with self.condition:
            self.fermee = True
            self.condition.notify_all()

    def retirer(self):
        with self.condition:
            while not self.attente and not self.fermee:      # file vide : on dort sans consommer de CPU
                self.condition.wait()
            return self.attente.pop(0) if self.attente else None

    def changer_statut(self, demande, statut):
        with self.condition:
            demande.statut = statut

    def lister(self):
        with self.condition:
            resultat = []
            for d in self.historique:
                resultat.append(d.en_dict())
            return resultat
