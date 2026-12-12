import threading
import tkinter as tk
from tkinter import ttk

from config import GROUPES
from network.client import requete

HOPITAUX = ('Hôpital A', 'Hôpital B', 'Hôpital C')
PRIORITES = {'Urgente': 1, 'Moyenne': 2, 'Normale': 3}
COLONNES = ('N°', 'Hôpital', 'Groupe', 'Qté', 'Priorité', 'Statut')


class Fenetre:
    """L'interface ne modifie jamais le stock : elle envoie des requêtes TCP."""

    def __init__(self, racine, adresse):
        self.racine = racine
        self.adresse = adresse
        racine.title('BloodAlert - régulation des demandes de sang')
        racine.geometry('1050x720')
        racine.minsize(850, 600)
        racine.configure(bg='#F5F2F2')
        self.hopital = tk.StringVar(value=HOPITAUX[0])
        self.groupe = tk.StringVar(value='O-')
        self.quantite = tk.StringVar(value='2')
        self.priorite = tk.StringVar(value='Urgente')

        # Styles visuels : uniquement des composants Tkinter standard.
        style = ttk.Style(racine)
        style.theme_use('clam')
        style.configure('.', font=('Arial', 11))
        style.configure('TCombobox', padding=5)
        style.configure('TEntry', padding=5)
        style.configure('Action.TButton', background='#A51C30', foreground='white',
                        font=('Arial', 11, 'bold'), padding=10, borderwidth=0)
        style.map('Action.TButton', background=[('active', '#81152A')])
        style.configure('Secondaire.TButton', background='#F7E6E9', foreground='#971B2F',
                        font=('Arial', 11, 'bold'), padding=10, borderwidth=0)
        style.map('Secondaire.TButton', background=[('active', '#EDD2D8')])
        style.configure('Treeview', background='white', fieldbackground='white',
                        foreground='#342B2D', rowheight=33, borderwidth=0)
        style.configure('Treeview.Heading', background='#A51C30', foreground='white',
                        font=('Arial', 11, 'bold'), padding=8)
        style.map('Treeview.Heading', background=[('active', '#81152A')])
        style.map('Treeview', background=[('selected', '#D9E3F4')],
                  foreground=[('selected', '#223A59')])

        # En-tête.
        entete = tk.Frame(racine, bg='#971B2F', padx=24, pady=14)
        entete.pack(fill='x')
        tk.Label(entete, text='+  BloodAlert', bg='#971B2F', fg='white',
                 font=('Arial', 27, 'bold')).pack(anchor='w')
        tk.Label(entete, text='Centre de coordination des demandes de sang  |  Simulation pédagogique',
                 bg='#971B2F', fg='#F8DDE3', font=('Arial', 11)).pack(anchor='w', pady=(3, 0))

        contenu = tk.Frame(racine, bg='#F5F2F2', padx=20, pady=12)
        contenu.pack(fill='both', expand=True)

        # Une carte par groupe sanguin, actualisée par la requête ETAT.
        tk.Label(contenu, text='STOCK SANGUIN', bg='#F5F2F2', fg='#971B2F',
                 font=('Arial', 12, 'bold')).pack(anchor='w', pady=(0, 8))
        cartes = tk.Frame(contenu, bg='#F5F2F2')
        cartes.pack(fill='x', pady=(0, 14))
        self.stock = {}
        for i, groupe in enumerate(GROUPES):
            cartes.columnconfigure(i, weight=1, uniform='stock')
            carte = tk.Frame(cartes, bg='white', highlightbackground='#E6CCD0',
                             highlightthickness=1, pady=8)
            carte.grid(row=0, column=i, sticky='nsew', padx=(0 if i == 0 else 5, 0))
            tk.Label(carte, text=groupe, bg='white', fg='#A51C30',
                     font=('Arial', 13, 'bold')).pack()
            self.stock[groupe] = tk.Label(carte, text='—', bg='white', fg='#342B2D',
                                         font=('Arial', 24, 'bold'))
            self.stock[groupe].pack()
            tk.Label(carte, text='poches', bg='white', fg='#75666A',
                     font=('Arial', 10)).pack()

        # Formulaire : mêmes actions et mêmes paramètres que la version initiale.
        formulaire = tk.Frame(contenu, bg='white', padx=14, pady=12)
        formulaire.pack(fill='x', pady=(0, 14))
        tk.Label(formulaire, text='Nouvelle opération', bg='white', fg='#971B2F',
                 font=('Arial', 15, 'bold')).grid(row=0, column=0, columnspan=4,
                                                sticky='w', pady=(0, 9))
        champs = [('Hôpital', self.hopital, HOPITAUX), ('Groupe sanguin', self.groupe, GROUPES),
                  ('Quantité', self.quantite, None), ('Priorité', self.priorite, tuple(PRIORITES))]
        for i, (nom, variable, valeurs) in enumerate(champs):
            formulaire.columnconfigure(i, weight=1, uniform='champs')
            tk.Label(formulaire, text=nom, bg='white', fg='#342B2D').grid(
                row=1, column=i, padx=4, sticky='w', pady=(0, 4))
            if valeurs:
                champ = ttk.Combobox(formulaire, textvariable=variable, values=valeurs,
                                     state='readonly', width=10)
            else:
                champ = ttk.Entry(formulaire, textvariable=variable, width=8)
            champ.grid(row=2, column=i, padx=4, sticky='ew')
        ttk.Button(formulaire, text='Demander du sang', style='Action.TButton',
                   command=lambda: self.envoyer('DEMANDE')).grid(
                       row=3, column=0, columnspan=2, padx=4, pady=(10, 0), sticky='ew')
        ttk.Button(formulaire, text='Faire un don', style='Secondaire.TButton',
                   command=lambda: self.envoyer('DON')).grid(
                       row=3, column=2, padx=4, pady=(10, 0), sticky='ew')
        ttk.Button(formulaire, text='Simuler 5 demandes', style='Secondaire.TButton',
                   command=self.simuler).grid(row=3, column=3, padx=4, pady=(10, 0), sticky='ew')

        # Tableau : couleurs par statut pour suivre la concurrence en direct.
        tk.Label(contenu, text='SUIVI DES DEMANDES', bg='#F5F2F2', fg='#971B2F',
                 font=('Arial', 12, 'bold')).pack(anchor='w', pady=(0, 8))
        self.message = tk.Label(contenu, text='Prêt', bg='#F5F2F2', fg='#62565A',
                                font=('Arial', 10), anchor='w')
        self.message.pack(side='bottom', fill='x', pady=(8, 0))
        suivi = tk.Frame(contenu, bg='white')
        suivi.pack(fill='both', expand=True)
        self.tableau = ttk.Treeview(suivi, columns=COLONNES, show='headings', height=5)
        for colonne, largeur in zip(COLONNES, (55, 150, 95, 65, 85, 175)):
            self.tableau.heading(colonne, text=colonne)
            self.tableau.column(colonne, width=largeur, minwidth=45, anchor='center')
        couleurs = {'EN_ATTENTE': ('#FFF3D7', '#795000'),
                    'EN_LIVRAISON': ('#E5EFFA', '#214E80'),
                    'LIVREE': ('#E6F3E9', '#28603B'),
                    'REFUSEE': ('#FBE5E8', '#9A2035')}
        for statut, (fond, texte) in couleurs.items():
            self.tableau.tag_configure(statut, background=fond, foreground=texte)
        barre = ttk.Scrollbar(suivi, orient='vertical', command=self.tableau.yview)
        self.tableau.configure(yscrollcommand=barre.set)
        barre.pack(side='right', fill='y')
        self.tableau.pack(side='left', fill='both', expand=True)
        self.actualiser()

    def envoyer(self, action):
        try:
            message = {'action': action, 'hopital': self.hopital.get(),
                       'groupe': self.groupe.get(), 'quantite': int(self.quantite.get()),
                       'priorite': PRIORITES[self.priorite.get()]}
            reponse = requete(self.adresse, message)
            self.message.config(text='Envoyé' if reponse['ok'] else reponse['erreur'])
        except ValueError:
            self.message.config(text='Quantité invalide')
        except OSError:
            self.message.config(text='Serveur injoignable')

    def simuler(self):
        # 5 demandes sont envoyées en même temps : un thread (donc une connexion) chacun.
        for i in range(5):
            message = {'action': 'DEMANDE', 'hopital': HOPITAUX[i % 3], 'groupe': 'O+',
                       'quantite': 1, 'priorite': i % 3 + 1}
            threading.Thread(target=requete, args=(self.adresse, message), daemon=True).start()

    def actualiser(self):
        try:
            etat = requete(self.adresse, {'action': 'ETAT'})
            for groupe, quantite in etat['stock'].items():
                self.stock[groupe].config(text=str(quantite))
            position = self.tableau.yview()[0]
            self.tableau.delete(*self.tableau.get_children())
            for d in etat['demandes']:
                self.tableau.insert('', 'end', values=(d['id'], d['hopital'], d['groupe'],
                                                       d['quantite'], d['priorite'], d['statut']),
                                    tags=(d['statut'],))
            self.tableau.yview_moveto(position)
        except OSError:
            self.message.config(text='Serveur injoignable')
        self.racine.after(1000, self.actualiser)
