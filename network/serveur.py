import socket
import threading

from config import ADRESSE, PORT, NB_VEHICULES, DUREE_TRAJET, STOCK_INITIAL, GROUPES
from network.protocole import envoyer, recevoir
from services.stock import Stock
from services.file_urgences import FileUrgences
from services.transport import Transport


class Serveur:
    def __init__(self, port=PORT, duree=DUREE_TRAJET, stock=None):
        if stock is None:
            self.stock = Stock(STOCK_INITIAL)
        else:
            self.stock = stock
        self.file = FileUrgences()
        self.transport = Transport(NB_VEHICULES, duree, self.file)
        self.actif = True
        self.clients = []
        self.ecoute = None               
        self.consommateur = None       
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((ADRESSE, port))
        self.socket.listen(10)
        self.socket.settimeout(0.2)      
        self.adresse = self.socket.getsockname()

    def demarrer(self):
        self.ecoute = threading.Thread(target=self.ecouter)
        self.ecoute.start()
        self.consommateur = threading.Thread(target=self.regulateur)
        self.consommateur.start()

    def arreter(self):
        self.actif = False
        if self.ecoute is not None:
            self.ecoute.join()
        self.socket.close()
        for t in self.clients:
            t.join()
        self.file.fermer()
        if self.consommateur is not None:
            self.consommateur.join()
        self.transport.attendre_fin()


    def ecouter(self):
        while self.actif:
            try:
                client, _ = self.socket.accept()
            except socket.timeout:
                continue

            clients_actifs = []
            for t in self.clients:
                if t.is_alive():
                    clients_actifs.append(t)
            self.clients = clients_actifs

            t = threading.Thread(
                target=self.traiter_client,
                args=(client,)
            )
            self.clients.append(t)
            t.start()

    def traiter_client(self, client):
        with client:
            client.settimeout(3)
            try:
                try:
                    reponse = self.executer(recevoir(client))
                except (KeyError, TypeError, ValueError):
                    reponse = {'ok': False, 'erreur': 'Requête invalide'}
                envoyer(client, reponse)
            except OSError:
                pass                  

    def executer(self, message):
        action = message['action']
        if action == 'ETAT':
            return {'ok': True, 'stock': self.stock.bilan(), 'demandes': self.file.lister()}
        groupe, quantite = message['groupe'], message['quantite']
        if groupe not in GROUPES or type(quantite) is not int or quantite <= 0:
            raise ValueError('Données invalides')
        if action == 'DON':
            return {'ok': True, 'total': self.stock.ajouter(groupe, quantite)}
        if action == 'DEMANDE':
            priorite = message['priorite']
            if type(priorite) is not int or priorite not in (1, 2, 3):
                raise ValueError('Priorité invalide')
            return {'ok': True, 'id': self.file.ajouter(message['hopital'], groupe, quantite, priorite)}
        raise ValueError('Action inconnue')


    def regulateur(self):
        while self.file.attendre_demande():
            self.transport.attendre_vehicule()       
            demande = self.file.retirer()            
            if self.stock.reserver(demande.groupe, demande.quantite):   
                self.transport.lancer(demande)      
            else:
                self.file.changer_statut(demande, 'REFUSEE')
                self.transport.rendre_vehicule()   
