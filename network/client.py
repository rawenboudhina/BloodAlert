import socket

from network.protocole import envoyer, recevoir


def requete(adresse, message, timeout=3):
    with socket.create_connection(adresse, timeout=timeout) as connexion:
        envoyer(connexion, message)
        return recevoir(connexion)
