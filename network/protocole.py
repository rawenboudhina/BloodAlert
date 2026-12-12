import json


def envoyer(connexion, message):
    connexion.sendall((json.dumps(message) + '\n').encode('utf-8'))


def recevoir(connexion):
    donnees = b''
    while b'\n' not in donnees:          
        morceau = connexion.recv(4096)
        if not morceau:
            raise ConnectionError('Message incomplet')
        donnees += morceau
    return json.loads(donnees.split(b'\n')[0].decode('utf-8'))
