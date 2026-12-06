"""Registre Telephonique - application Kivy pour Android (et PC).
Fonctions : ajouter, modifier, supprimer, rechercher, favoris, appeler.
Les donnees sont stockees dans une base SQLite locale.
"""
import os
import sqlite3

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.utils import platform

Window.clearcolor = (0.96, 0.97, 0.99, 1)

KV = """
#:import hex kivy.utils.get_color_from_hex

<RoundButton>:
    background_normal: ''
    background_color: 0, 0, 0, 0
    color: 1, 1, 1, 1
    bold: True
    canvas.before:
        Color:
            rgba: self.bg if self.state == 'normal' else [c * 0.8 for c in self.bg]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]

<ContactCard>:
    size_hint_y: None
    height: dp(76)
    padding: dp(12), dp(8)
    spacing: dp(12)
    canvas.before:
        Color:
            rgba: 1, 1, 1, 1
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
    Label:
        text: root.initiale
        size_hint: None, None
        size: dp(52), dp(52)
        pos_hint: {'center_y': .5}
        bold: True
        font_size: sp(22)
        color: 1, 1, 1, 1
        canvas.before:
            Color:
                rgba: root.couleur
            Ellipse:
                pos: self.pos
                size: self.size
    BoxLayout:
        orientation: 'vertical'
        Label:
            text: root.nom
            bold: True
            font_size: sp(17)
            color: .1, .1, .15, 1
            halign: 'left'
            valign: 'middle'
            text_size: self.size
        Label:
            text: root.numero
            font_size: sp(14)
            color: .4, .4, .5, 1
            halign: 'left'
            valign: 'middle'
            text_size: self.size
    Button:
        text: '*' if root.favori else '+'
        size_hint: None, None
        size: dp(40), dp(40)
        pos_hint: {'center_y': .5}
        background_normal: ''
        background_color: 0, 0, 0, 0
        font_size: sp(24)
        bold: True
        color: hex('#FFB300') if root.favori else hex('#B0B0C0')
        on_release: app.basculer_favori(root.cid)
    RoundButton:
        text: 'Appel'
        size_hint: None, None
        size: dp(64), dp(40)
        pos_hint: {'center_y': .5}
        bg: hex('#43A047')
        on_release: app.appeler(root.numero)
    RoundButton:
        text: 'Edit'
        size_hint: None, None
        size: dp(56), dp(40)
        pos_hint: {'center_y': .5}
        bg: hex('#5C6BC0')
        on_release: app.ouvrir_formulaire(root.cid)

<Racine>:
    orientation: 'vertical'
    padding: dp(12)
    spacing: dp(10)
    BoxLayout:
        size_hint_y: None
        height: dp(56)
        canvas.before:
            Color:
                rgba: hex('#3F51B5')
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(16)]
        padding: dp(16), 0
        Label:
            text: 'Registre Téléphonique'
            bold: True
            font_size: sp(20)
            color: 1, 1, 1, 1
            halign: 'left'
            valign: 'middle'
            text_size: self.size
        Label:
            text: str(app.total) + ' contact(s)'
            font_size: sp(13)
            color: 1, 1, 1, .85
            size_hint_x: None
            width: dp(110)
    BoxLayout:
        size_hint_y: None
        height: dp(46)
        spacing: dp(8)
        TextInput:
            id: recherche
            hint_text: 'Rechercher un nom ou un numéro...'
            multiline: False
            padding: dp(14), dp(13)
            background_normal: ''
            background_active: ''
            background_color: 1, 1, 1, 1
            foreground_color: .1, .1, .15, 1
            cursor_color: hex('#3F51B5')
            on_text: app.rafraichir(self.text)
        RoundButton:
            text: 'Favoris' if not app.favoris_seuls else 'Tous'
            size_hint_x: None
            width: dp(84)
            bg: hex('#FFB300')
            on_release: app.basculer_filtre_favoris()
    ScrollView:
        bar_width: dp(4)
        BoxLayout:
            id: liste
            orientation: 'vertical'
            size_hint_y: None
            height: self.minimum_height
            spacing: dp(8)
            padding: 0, 0, 0, dp(80)
    RoundButton:
        text: '+  Nouveau contact'
        size_hint_y: None
        height: dp(54)
        font_size: sp(17)
        bg: hex('#3F51B5')
        on_release: app.ouvrir_formulaire(None)

<Formulaire>:
    orientation: 'vertical'
    padding: dp(14)
    spacing: dp(10)
    Label:
        text: 'Nom complet'
        size_hint_y: None
        height: dp(20)
        halign: 'left'
        text_size: self.size
        color: .3, .3, .4, 1
    TextInput:
        id: champ_nom
        text: root.nom
        multiline: False
        size_hint_y: None
        height: dp(44)
        padding: dp(12), dp(12)
    Label:
        text: 'Numéro de téléphone'
        size_hint_y: None
        height: dp(20)
        halign: 'left'
        text_size: self.size
        color: .3, .3, .4, 1
    TextInput:
        id: champ_num
        text: root.numero
        multiline: False
        input_filter: lambda t, u: t if t in '0123456789+ ' else ''
        input_type: 'tel'
        size_hint_y: None
        height: dp(44)
        padding: dp(12), dp(12)
    Label:
        id: erreur
        text: ''
        color: .85, .15, .15, 1
        size_hint_y: None
        height: dp(22)
    Widget:
    BoxLayout:
        size_hint_y: None
        height: dp(48)
        spacing: dp(8)
        RoundButton:
            text: 'Supprimer'
            bg: hex('#E53935')
            opacity: 1 if root.cid else 0
            disabled: not root.cid
            on_release: root.supprimer()
        RoundButton:
            text: 'Annuler'
            bg: hex('#9E9E9E')
            on_release: root.fermer()
        RoundButton:
            text: 'Enregistrer'
            bg: hex('#43A047')
            on_release: root.enregistrer(champ_nom.text, champ_num.text)
"""

COULEURS = [
    (0.25, 0.32, 0.71, 1), (0.26, 0.65, 0.96, 1), (0.40, 0.73, 0.42, 1),
    (0.94, 0.33, 0.31, 1), (0.67, 0.28, 0.74, 1), (1.00, 0.60, 0.00, 1),
    (0.15, 0.65, 0.60, 1),
]


class RoundButton(Button):
    bg = ListProperty([0.25, 0.32, 0.71, 1])


class ContactCard(BoxLayout):
    cid = NumericProperty(0)
    nom = StringProperty("")
    numero = StringProperty("")
    favori = NumericProperty(0)
    initiale = StringProperty("?")
    couleur = ListProperty([0.25, 0.32, 0.71, 1])


class Racine(BoxLayout):
    pass


class Formulaire(BoxLayout):
    cid = NumericProperty(0)
    nom = StringProperty("")
    numero = StringProperty("")
    popup = None

    def fermer(self):
        if self.popup:
            self.popup.dismiss()

    def enregistrer(self, nom, numero):
        nom, numero = nom.strip(), numero.strip()
        if not nom:
            self.ids.erreur.text = "Le nom est obligatoire."
            return
        chiffres = [c for c in numero if c.isdigit()]
        if len(chiffres) < 3:
            self.ids.erreur.text = "Numéro invalide."
            return
        App.get_running_app().sauvegarder(self.cid or None, nom, numero)
        self.fermer()

    def supprimer(self):
        if self.cid:
            App.get_running_app().supprimer(self.cid)
        self.fermer()


class RegistreApp(App):
    title = "Registre Téléphonique"
    total = NumericProperty(0)
    favoris_seuls = BooleanProperty(False)

    # ---------- Base de données ----------
    def build(self):
        Builder.load_string(KV)
        chemin = os.path.join(self.user_data_dir, "registre.db")
        self.db = sqlite3.connect(chemin)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS contacts ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "nom TEXT NOT NULL, numero TEXT NOT NULL,"
            "favori INTEGER NOT NULL DEFAULT 0)"
        )
        self.db.commit()
        self.racine = Racine()
        Clock.schedule_once(lambda dt: self.rafraichir(), 0)
        return self.racine

    def on_stop(self):
        self.db.close()

    # ---------- Affichage ----------
    def rafraichir(self, filtre=""):
        filtre = (filtre or self.racine.ids.recherche.text).strip().lower()
        requete = "SELECT id, nom, numero, favori FROM contacts"
        if self.favoris_seuls:
            requete += " WHERE favori = 1"
        requete += " ORDER BY nom COLLATE NOCASE"
        lignes = self.db.execute(requete).fetchall()
        self.total = self.db.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]
        liste = self.racine.ids.liste
        liste.clear_widgets()
        for cid, nom, numero, favori in lignes:
            if filtre and filtre not in nom.lower() and filtre not in numero.replace(" ", ""):
                continue
            liste.add_widget(ContactCard(
                cid=cid, nom=nom, numero=numero, favori=favori,
                initiale=nom[0].upper(),
                couleur=list(COULEURS[cid % len(COULEURS)]),
            ))

    def basculer_filtre_favoris(self):
        self.favoris_seuls = not self.favoris_seuls
        self.racine.ids.recherche.text = ""
        self.rafraichir()

    # ---------- Actions ----------
    def ouvrir_formulaire(self, cid):
        form = Formulaire()
        titre = "Nouveau contact"
        if cid:
            ligne = self.db.execute(
                "SELECT nom, numero FROM contacts WHERE id = ?", (cid,)
            ).fetchone()
            if ligne:
                form.cid, form.nom, form.numero = cid, ligne[0], ligne[1]
                titre = "Modifier le contact"
        popup = Popup(title=titre, content=form, size_hint=(0.94, None),
                      height=dp(360), auto_dismiss=False)
        form.popup = popup
        popup.open()

    def sauvegarder(self, cid, nom, numero):
        if cid:
            self.db.execute("UPDATE contacts SET nom = ?, numero = ? WHERE id = ?",
                            (nom, numero, cid))
        else:
            self.db.execute("INSERT INTO contacts (nom, numero) VALUES (?, ?)",
                            (nom, numero))
        self.db.commit()
        self.rafraichir()

    def supprimer(self, cid):
        self.db.execute("DELETE FROM contacts WHERE id = ?", (cid,))
        self.db.commit()
        self.rafraichir()

    def basculer_favori(self, cid):
        self.db.execute("UPDATE contacts SET favori = 1 - favori WHERE id = ?", (cid,))
        self.db.commit()
        self.rafraichir()

    def appeler(self, numero):
        """Ouvre le composeur du telephone avec le numero (aucune permission requise)."""
        if platform != "android":
            print(f"[Simulation] Appel de {numero}")
            return
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        intent = Intent(Intent.ACTION_DIAL)
        intent.setData(Uri.parse("tel:" + numero.replace(" ", "")))
        PythonActivity.mActivity.startActivity(intent)


if __name__ == "__main__":
    RegistreApp().run()

    
    
            
    
