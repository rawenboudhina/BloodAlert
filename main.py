# Lancement : python main.py   
import tkinter as tk

from network.serveur import Serveur
from interface.fenetre import Fenetre

if __name__ == '__main__':
    serveur = Serveur()
    serveur.demarrer()               
    try:
        racine = tk.Tk()
        Fenetre(racine, serveur.adresse)
        racine.mainloop()            
    finally:
        serveur.arreter()
