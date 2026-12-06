
"""Registre Telephonique - application Kivy pour Android (et PC).
Fonctions : ajouter, modifier, supprimer, rechercher, favoris, appeler.
Les donnees sont stockees dans une base SQLite locale.
"""
import math
import os
import sqlite3

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Mesh
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (BooleanProperty, ListProperty, NumericProperty,
                             StringProperty)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

Window.clearcolor = (0.957, 0.965, 0.984, 1)

KV = """
#:import hex kivy.utils.get_color_from_hex

<RoundButton>:
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    color: 1, 1, 1, 1
    bold: True
    font_size: sp(14)
    canvas.before:
        Color:
            rgba: self.bg if self.state == 'normal' else [c * 0.8 for c in self.bg]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]

<ChampTexte>:
    multiline: False
    size_hint_y: None
    height: max(dp(48), self.line_height + dp(28))
    padding: dp(14), dp(14)
    background_normal: ''
    background_active: ''
    background_color: 0, 0, 0, 0
    foreground_color: .1, .1, .15, 1
    hint_text_color: .55, .57, .65, 1
    cursor_color: hex('#3F51B5')
    font_size: sp(16)
    canvas.before:
        Color:
            rgba: self.fond
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]

<ContactCard>:
    size_hint_y: None
    height: dp(80)
    padding: dp(12), dp(8)
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: 0, 0, 0, .06
        RoundedRectangle:
            pos: self.x, self.y - dp(2)
            size: self.width, self.height
            radius: [dp(18)]
        Color:
            rgba: 1, 1, 1, 1
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(18)]
    Label:
        text: root.initiale
        size_hint: None, None
        size: dp(50), dp(50)
        pos_hint: {'center_y': .5}
        bold: True
        font_size: sp(21)
        color: 1, 1, 1, 1
        canvas.before:
            Color:
                rgba: root.couleur
            Ellipse:
                pos: self.pos
                size: self.size
    ZoneTexte:
        orientation: 'vertical'
        on_release: app.ouvrir_formulaire(root.cid)
        Label:
            text: root.nom
            bold: True
            font_size: sp(17)
            color: .1, .1, .2, 1
            halign: 'left'
            valign: 'bottom'
            text_size: self.size
            shorten: True
            shorten_from: 'right'
        Label:
            text: root.numero
            font_size: sp(14)
            color: .4, .42, .52, 1
            halign: 'left'
            valign: 'top'
            text_size: self.size
    Etoile:
        size_hint: None, None
        size: dp(38), dp(38)
        pos_hint: {'center_y': .5}
        actif: root.favori
        on_release: app.basculer_favori(root.cid)
    RoundButton:
        text: 'Appel'
        size_hint: None, None
        size: dp(66), dp(40)
        pos_hint: {'center_y': .5}
        bg: hex('#43A047')
        on_release: app.appeler(root.numero)

<Racine>:
    BoxLayout:
        orientation: 'vertical'
        spacing: dp(12)
        BoxLayout:
            orientation: 'vertical'
            size_hint_y: None
            height: dp(112)
            padding: dp(20), dp(14), dp(20), dp(12)
            canvas.before:
                Color:
                    rgba: hex('#3F51B5')
                RoundedRectangle:
                    pos: self.x, self.y
                    size: self.width, self.height + dp(60)
                    radius: [dp(28)]
            Label:
                text: 'Registre Téléphonique'
                bold: True
                font_size: sp(22)
                color: 1, 1, 1, 1
                halign: 'left'
                valign: 'bottom'
                text_size: self.size
            Label:
                text: ('Aucun contact' if app.total == 0 else str(int(app.total)) + (' contact' if app.total == 1 else ' contacts'))
                font_size: sp(14)
                color: 1, 1, 1, .8
                halign: 'left'
                valign: 'top'
                text_size: self.size
        BoxLayout:
            size_hint_y: None
            height: dp(48)
            padding: dp(16), 0
            spacing: dp(8)
            ChampTexte:
                id: recherche
                hint_text: 'Rechercher un nom ou un numéro'
                fond: 1, 1, 1, 1
                on_text: app.rafraichir(self.text)
            RoundButton:
                text: 'Favoris' if not app.favoris_seuls else 'Tous'
                size_hint_x: None
                width: dp(90)
                bg: hex('#FFB300') if not app.favoris_seuls else hex('#3F51B5')
                on_release: app.basculer_filtre_favoris()
        ScrollView:
            bar_width: dp(3)
            BoxLayout:
                id: liste
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                spacing: dp(10)
                padding: dp(16), dp(2), dp(16), dp(110)
    Button:
        text: '+'
        font_size: sp(36)
        bold: True
        size_hint: None, None
        size: dp(62), dp(62)
        pos_hint: {'right': .95, 'y': .03}
        background_normal: ''
        background_down: ''
        background_color: 0, 0, 0, 0
        color: 1, 1, 1, 1
        canvas.before:
            Color:
                rgba: 0, 0, 0, .15
            Ellipse:
                pos: self.x - dp(1), self.y - dp(4)
                size: self.width + dp(2), self.height + dp(2)
            Color:
                rgba: hex('#FF7043') if self.state == 'normal' else hex('#E64A19')
            Ellipse:
                pos: self.pos
                size: self.size
        on_release: app.ouvrir_formulaire(None)

<Formulaire>:
    orientation: 'vertical'
    padding: dp(20)
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: 1, 1, 1, 1
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(24)]
    Label:
        text: root.titre
        bold: True
        font_size: sp(20)
        color: hex('#283593')
        size_hint_y: None
        height: dp(36)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
    Label:
        text: 'Nom complet'
        size_hint_y: None
        height: dp(22)
        font_size: sp(13)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
        color: .35, .37, .47, 1
    ChampTexte:
        id: champ_nom
        text: root.nom
        hint_text: 'Ex. Marie Dupont'
    Label:
        text: 'Numéro de téléphone'
        size_hint_y: None
        height: dp(22)
        font_size: sp(13)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
        color: .35, .37, .47, 1
    ChampNumero:
        id: champ_num
        text: root.numero
        hint_text: 'Ex. 06 12 34 56 78'
        input_type: 'tel'
    Label:
        id: erreur
        text: ''
        font_size: sp(13)
        color: .85, .15, .15, 1
        size_hint_y: None
        height: dp(24)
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


class ChampTexte(TextInput):
    fond = ListProperty([0.94, 0.95, 0.98, 1])


class ChampNumero(ChampTexte):
    def insert_text(self, substring, from_undo=False):
        propre = "".join(c for c in substring if c in "0123456789+ ")
        return super().insert_text(propre, from_undo=from_undo)


class ZoneTexte(ButtonBehavior, BoxLayout):
    pass


class Etoile(ButtonBehavior, Widget):
    """Etoile de favori dessinee a la main (pas besoin de police speciale)."""
    actif = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner, actif=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def dessiner(self, *args):
        self.canvas.clear()
        cx, cy = self.center
        r = min(self.width, self.height) * 0.46
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            rayon = r if i % 2 == 0 else r * 0.45
            points.append((cx + rayon * math.cos(angle), cy + rayon * math.sin(angle)))
        sommets = [cx, cy, 0, 0]
        for x, y in points + [points[0]]:
            sommets += [x, y, 0, 0]
        with self.canvas:
            if self.actif:
                Color(1.0, 0.70, 0.0, 1)
            else:
                Color(0.80, 0.82, 0.88, 1)
            Mesh(vertices=sommets, indices=list(range(len(sommets) // 4)),
                 mode="triangle_fan")


class ContactCard(BoxLayout):
    cid = NumericProperty(0)
    nom = StringProperty("")
    numero = StringProperty("")
    favori = NumericProperty(0)
    initiale = StringProperty("?")
    couleur = ListProperty([0.25, 0.32, 0.71, 1])


class Racine(FloatLayout):
    pass


class Formulaire(BoxLayout):
    cid = NumericProperty(0)
    nom = StringProperty("")
    numero = StringProperty("")
    titre = StringProperty("Nouveau contact")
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

    # ---------- Base de donnees ----------
    def build(self):
        try:
            Window.softinput_mode = "below_target"
        except Exception:
            pass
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
        if not liste.children:
            if self.total == 0:
                message = "Aucun contact pour le moment.\nAppuyez sur + pour ajouter\nvotre premier contact."
            elif self.favoris_seuls and not filtre:
                message = "Aucun favori.\nTouchez l'étoile d'un contact\npour l'ajouter ici."
            else:
                message = "Aucun résultat."
            vide = Label(text=message, size_hint_y=None, height=dp(220),
                         halign="center", valign="middle",
                         color=(0.45, 0.47, 0.58, 1), font_size="16sp")
            vide.bind(size=lambda inst, taille: setattr(inst, "text_size", taille))
            liste.add_widget(vide)

    def basculer_filtre_favoris(self):
        self.favoris_seuls = not self.favoris_seuls
        self.racine.ids.recherche.text = ""
        self.rafraichir()

    # ---------- Actions ----------
    def ouvrir_formulaire(self, cid):
        form = Formulaire()
        if cid:
            ligne = self.db.execute(
                "SELECT nom, numero FROM contacts WHERE id = ?", (cid,)
            ).fetchone()
            if ligne:
                form.cid, form.nom, form.numero = cid, ligne[0], ligne[1]
                form.titre = "Modifier le contact"
        fenetre = ModalView(size_hint=(0.92, None), height=dp(400),
                            background="", background_color=(0, 0, 0, 0),
                            auto_dismiss=False)
        fenetre.add_widget(form)
        form.popup = fenetre
        fenetre.open()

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
        

    
