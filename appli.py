"""Registre Telephonique - application Kivy pour Android (et PC).
Fonctions : ajouter, modifier, supprimer, rechercher, favoris, appeler,
et sauvegarder/restaurer via un fichier pour transferer les contacts
vers un autre telephone.
Les donnees sont stockees dans une base SQLite locale.
"""
import math
import os
import sqlite3
import string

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
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

# Palette exacte de la maquette : Blanc, Bleu Ciel, Bleu Royal et Navy Profond
Window.clearcolor = (0.96, 0.975, 0.99, 1)  # Fond légèrement bleuté doux

KV = """
#:import hex kivy.utils.get_color_from_hex

<RoundButton>:
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    color: 1, 1, 1, 1
    bold: True
    font_size: sp(12.5)
    canvas.before:
        Color:
            rgba: self.bg if self.state == 'normal' else [c * 0.86 for c in self.bg[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]

<ChampTexte>:
    multiline: False
    size_hint_y: None
    height: max(dp(48), self.line_height + dp(24))
    padding: dp(16), dp(13)
    background_normal: ''
    background_active: ''
    background_color: self.fond
    foreground_color: hex('#0D47A1')
    hint_text_color: hex('#78909C')
    cursor_color: hex('#42A5F5')
    font_size: sp(14.5)

<SectionLettre>:
    size_hint_y: None
    height: dp(32)
    padding: dp(6), dp(4)
    BoxLayout:
        orientation: 'horizontal'
        spacing: dp(8)
        Label:
            text: root.text
            bold: True
            font_size: sp(14)
            color: hex('#1565C0')
            size_hint_x: None
            width: self.texture_size[0]
        Widget:
            canvas.before:
                Color:
                    rgba: hex('#D0E2F5')
                Line:
                    points: [self.x, self.center_y, self.right - dp(4), self.center_y]
                    width: dp(1)

<IndexLettre>:
    size_hint_y: 1
    font_size: sp(9.5)
    bold: True
    color: hex('#42A5F5')
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    padding: 0, 0

<ContactCard>:
    size_hint_y: None
    height: dp(76)
    padding: dp(14), dp(8)
    spacing: dp(12)
    canvas.before:
        # Ombre subtile sous la carte
        Color:
            rgba: 0, 0, 0, .035
        RoundedRectangle:
            pos: self.x, self.y - dp(2)
            size: self.width, self.height
            radius: [dp(16)]
        # Fond de la carte
        Color:
            rgba: hex('#E3F2FD') if root.state == 'down' else (1, 1, 1, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(16)]
    Label:
        text: root.initiale
        size_hint: None, None
        size: dp(46), dp(46)
        pos_hint: {'center_y': .5}
        bold: True
        font_size: sp(19)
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
        BoxLayout:
            orientation: 'horizontal'
            spacing: dp(4)
            Label:
                text: root.nom
                bold: True
                font_size: sp(15.5)
                color: hex('#0D47A1')
                halign: 'left'
                valign: 'bottom'
                text_size: self.size
                shorten: True
                shorten_from: 'right'
        Label:
            text: root.numero
            font_size: sp(13)
            color: hex('#607D8B')
            halign: 'left'
            valign: 'top'
            text_size: self.size
    Etoile:
        size_hint: None, None
        size: dp(34), dp(34)
        pos_hint: {'center_y': .5}
        actif: root.favori
        on_release: app.basculer_favori(root.cid)
    RoundButton:
        text: '📞 Appel'
        size_hint: None, None
        size: dp(76), dp(36)
        pos_hint: {'center_y': .5}
        bg: hex('#42A5F5')
        font_size: sp(11.5)
        on_release: app.appeler(root.numero)

<Racine>:
    BoxLayout:
        orientation: 'vertical'
        spacing: dp(10)

        # En-tête courbe style maquette
        BoxLayout:
            orientation: 'vertical'
            size_hint_y: None
            height: dp(88)
            padding: dp(20), dp(14), dp(20), dp(8)
            canvas.before:
                Color:
                    rgba: hex('#1565C0')
                RoundedRectangle:
                    pos: self.x, self.y
                    size: self.width, self.height + dp(32)
                    radius: [0, 0, dp(28), dp(28)]
                Color:
                    rgba: hex('#42A5F5')
                Line:
                    points: [self.x, self.y, self.right, self.y]
                    width: dp(1)
            BoxLayout:
                orientation: 'horizontal'
                size_hint_y: None
                height: dp(36)
                Label:
                    text: 'Contacts'
                    bold: True
                    font_size: sp(26)
                    color: 1, 1, 1, 1
                    halign: 'left'
                    valign: 'center'
                    text_size: self.size
                Label:
                    text: ('Aucun contact' if app.total == 0 else str(int(app.total)) + (' contact' if app.total == 1 else ' contacts'))
                    font_size: sp(12)
                    color: hex('#BBDEFB')
                    size_hint_x: None
                    width: self.texture_size[0] + dp(16)
                    canvas.before:
                        Color:
                            rgba: 1, 1, 1, .15
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(12)]
            Widget:
                size_hint_y: None
                height: dp(4)

        # Barre de recherche avec loupe
        BoxLayout:
            size_hint_y: None
            height: dp(46)
            padding: dp(16), 0
            spacing: dp(10)
            BoxLayout:
                orientation: 'horizontal'
                padding: dp(12), 0
                canvas.before:
                    Color:
                        rgba: 0, 0, 0, .04
                    RoundedRectangle:
                        pos: self.x, self.y - dp(1)
                        size: self.width, self.height
                        radius: [dp(16)]
                    Color:
                        rgba: 1, 1, 1, 1
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(16)]
                Label:
                    text: '🔍'
                    font_size: sp(14)
                    size_hint_x: None
                    width: dp(24)
                    color: hex('#90A4AE')
                ChampTexte:
                    id: recherche
                    hint_text: 'Rechercher un nom ou un numéro...'
                    fond: 1, 1, 1, 0
                    on_text: app.rafraichir(self.text)

        # Ligne de boutons d'action (Sauvegarder, Restaurer, Favoris)
        BoxLayout:
            size_hint_y: None
            height: dp(38)
            padding: dp(16), 0
            spacing: dp(8)
            RoundButton:
                text: '💾 Sauvegarder'
                bg: hex('#0D47A1')
                on_release: app.sauvegarder_fichier()
            RoundButton:
                text: '📥 Restaurer'
                bg: hex('#42A5F5')
                on_release: app.restaurer_fichier()
            Button:
                text: 'Favoris ★' if not app.favoris_seuls else 'Tous'
                size_hint_x: None
                width: dp(88)
                bold: True
                font_size: sp(12.5)
                color: hex('#0D47A1') if not app.favoris_seuls else 1, 1, 1, 1
                background_normal: ''
                background_down: ''
                background_color: 0, 0, 0, 0
                canvas.before:
                    Color:
                        rgba: hex('#E3F2FD') if not app.favoris_seuls else hex('#0D47A1')
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(14)]
                    Color:
                        rgba: hex('#B3E5FC') if not app.favoris_seuls else hex('#0D47A1')
                    Line:
                        rounded_rectangle: [self.x, self.y, self.width, self.height, dp(14)]
                        width: dp(1)
                on_release: app.basculer_filtre_favoris()

        # Zone centrale : Liste de contacts à gauche + Index A-Z à droite
        BoxLayout:
            orientation: 'horizontal'
            ScrollView:
                id: scroll_contacts
                do_scroll_x: False
                bar_width: dp(3)
                bar_color: hex('#90CAF9')
                BoxLayout:
                    id: liste
                    orientation: 'vertical'
                    size_hint_y: None
                    height: self.minimum_height
                    spacing: dp(10)
                    padding: dp(16), dp(4), dp(4), dp(105)

            # Barre alphabétique verticale sur le flanc droit
            BoxLayout:
                id: index_alpha
                orientation: 'vertical'
                size_hint_x: None
                width: dp(24)
                padding: 0, dp(6), dp(3), dp(72)
                canvas.before:
                    Color:
                        rgba: hex('#EBF3FC')
                    RoundedRectangle:
                        pos: self.x, self.y + dp(68)
                        size: self.width, max(0, self.height - dp(74))
                        radius: [dp(10)]

    # Bouton flottant '+' bleu ciel / azur en bas à droite
    Button:
        text: '+'
        font_size: sp(32)
        bold: True
        size_hint: None, None
        size: dp(56), dp(56)
        pos_hint: {'right': .92, 'y': .035}
        background_normal: ''
        background_down: ''
        background_color: 0, 0, 0, 0
        color: 1, 1, 1, 1
        canvas.before:
            Color:
                rgba: hex('#1565C0') + [0.22]
            Ellipse:
                pos: self.x, self.y - dp(2)
                size: self.width, self.height
            Color:
                rgba: hex('#1E88E5') if self.state == 'normal' else hex('#1565C0')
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
            radius: [dp(22)]
    Label:
        text: root.titre
        bold: True
        font_size: sp(19)
        color: hex('#0D47A1')
        size_hint_y: None
        height: dp(34)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
    Label:
        text: 'Nom complet'
        size_hint_y: None
        height: dp(20)
        font_size: sp(13)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
        color: hex('#1E4E79')
    ChampTexte:
        id: champ_nom
        text: root.nom
        hint_text: 'Ex. Assiklé Hiphrani'
        fond: hex('#F1F6FC')
    Label:
        text: 'Numéro de téléphone'
        size_hint_y: None
        height: dp(20)
        font_size: sp(13)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
        color: hex('#1E4E79')
    ChampNumero:
        id: champ_num
        text: root.numero
        hint_text: 'Ex. 677 16 46 46'
        input_type: 'tel'
        fond: hex('#F1F6FC')
    Label:
        id: erreur
        text: ''
        font_size: sp(13)
        color: hex('#1565C0')
        size_hint_y: None
        height: dp(22)
    BoxLayout:
        size_hint_y: None
        height: dp(46)
        spacing: dp(8)
        RoundButton:
            text: 'Supprimer'
            bg: hex('#546E7A')
            opacity: 1 if root.cid else 0
            disabled: not root.cid
            on_release: root.supprimer()
        RoundButton:
            text: 'Annuler'
            bg: hex('#90CAF9')
            on_release: root.fermer()
        RoundButton:
            text: 'Enregistrer'
            bg: hex('#1565C0')
            on_release: root.enregistrer(champ_nom.text, champ_num.text)
"""

# Dégradés de bleus pour les avatars
COULEURS = [
    (0.18, 0.55, 0.88, 1),  # Bleu azur
    (0.08, 0.45, 0.76, 1),  # Bleu royal
    (0.25, 0.65, 0.96, 1),  # Bleu ciel lumineux
    (0.12, 0.53, 0.90, 1),  # Bleu lumineux
    (0.05, 0.35, 0.65, 1),  # Bleu profond
    (0.30, 0.70, 0.95, 1),  # Bleu ciel doux
    (0.14, 0.48, 0.82, 1),  # Bleu saphir
]

ENTETE_BACKUP = "REGISTRE_TELEPHONIQUE"
NOM_FICHIER_BACKUP = "sauvegarde_contacts.txt"


def nettoyer_numero(numero):
    """Garde seulement chiffres, + et espaces ; supprime les espaces en trop."""
    propre = "".join(c for c in numero if c in "0123456789+ ")
    return " ".join(propre.split())


def texte_pour_sauvegarde(contacts):
    """Transforme [(nom, numero, favori), ...] en texte : une ligne par contact."""
    lignes = [ENTETE_BACKUP]
    for nom, numero, favori in contacts:
        lignes.append(f"{nom.replace(';', ',')};{numero};{favori}")
    return "\n".join(lignes)


def contacts_depuis_sauvegarde(texte):
    """Lit un texte de sauvegarde et renvoie la liste [(nom, numero, favori), ...]."""
    resultat = []
    for ligne in (texte or "").replace("\ufeff", "").splitlines():
        morceaux = ligne.split(";")
        if len(morceaux) < 2:
            continue
        nom = " ".join(morceaux[0].split())
        numero = nettoyer_numero(morceaux[1])
        favori = 1 if len(morceaux) > 2 and morceaux[2].strip() == "1" else 0
        if nom and sum(c.isdigit() for c in numero) >= 3:
            resultat.append((nom, numero, favori))
    return resultat


class RoundButton(Button):
    bg = ListProperty([0.12, 0.53, 0.90, 1])


class ChampTexte(TextInput):
    fond = ListProperty([1, 1, 1, 1])


class ChampNumero(ChampTexte):
    def insert_text(self, substring, from_undo=False):
        propre = "".join(c for c in substring if c in "0123456789+ ")
        return super().insert_text(propre, from_undo=from_undo)


class ZoneTexte(ButtonBehavior, BoxLayout):
    pass


class SectionLettre(BoxLayout):
    text = StringProperty("")


class IndexLettre(Button):
    pass


class Etoile(ButtonBehavior, Widget):
    """Etoile de favori dessinee à la main."""
    actif = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner, actif=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def dessiner(self, *args):
        self.canvas.clear()
        cx, cy = self.center
        r = min(self.width, self.height) * 0.44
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
                Color(0.98, 0.70, 0.12, 1)  # Étoile dorée quand favori
            else:
                Color(0.72, 0.82, 0.92, 1)  # Bleu clair désaturé sinon
            Mesh(vertices=sommets, indices=list(range(len(sommets) // 4)),
                 mode="triangle_fan")


class ContactCard(ButtonBehavior, BoxLayout):
    cid = NumericProperty(0)
    nom = StringProperty("")
    numero = StringProperty("")
    favori = NumericProperty(0)
    initiale = StringProperty("?")
    couleur = ListProperty([0.25, 0.65, 0.96, 1])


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
        self.fenetres = []
        self.sections = {}
        self.racine = Racine()
        self._construire_index_alphabetique()
        Clock.schedule_once(lambda dt: self.rafraichir(), 0)
        return self.racine

    def _construire_index_alphabetique(self):
        """Remplit la barre verticale A-Z + # à droite."""
        barre = self.racine.ids.index_alpha
        barre.clear_widgets()
        for lettre in list(string.ascii_uppercase) + ["#"]:
            btn = IndexLettre(text=lettre)
            btn.bind(on_release=lambda inst, l=lettre: self.aller_a_lettre(l))
            barre.add_widget(btn)

    def aller_a_lettre(self, lettre):
        """Fait défiler la liste jusqu'à la lettre choisie dans la barre droite."""
        cible = self.sections.get(lettre)
        if cible is not None:
            self.racine.ids.scroll_contacts.scroll_to(
                cible, padding=dp(8), animate=True
            )

    def on_start(self):
        Window.bind(on_keyboard=self.touche_clavier)

    def touche_clavier(self, fenetre, touche, *args):
        if touche == 27 and self.fenetres:
            self.fenetres[-1].dismiss()
            return True
        return False

    def on_pause(self):
        return True

    def on_resume(self):
        pass

    def on_stop(self):
        try:
            self.db.close()
        except Exception:
            pass

    # ---------- Fenetres ----------
    def afficher(self, fenetre):
        self.fenetres.append(fenetre)
        fenetre.bind(on_dismiss=self.fenetre_fermee)
        fenetre.open()

    def fenetre_fermee(self, fenetre):
        if fenetre in self.fenetres:
            self.fenetres.remove(fenetre)

    def message(self, titre, texte):
        contenu = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(12))
        etiquette = Label(text=texte, halign="center", valign="middle",
                          color=(0.06, 0.16, 0.30, 1))
        etiquette.bind(size=lambda inst, taille: setattr(inst, "text_size", taille))
        bouton = RoundButton(text="OK", size_hint_y=None, height=dp(44),
                             bg=[0.08, 0.35, 0.72, 1])
        contenu.add_widget(etiquette)
        contenu.add_widget(bouton)
        fenetre = Popup(title=titre, content=contenu,
                        size_hint=(0.88, None), height=dp(260))
        bouton.bind(on_release=fenetre.dismiss)
        self.afficher(fenetre)

    # ---------- Affichage ----------
    def rafraichir(self, filtre=""):
        racine = getattr(self, "racine", None)
        if racine is None:
            return
        filtre = (filtre or racine.ids.recherche.text).strip().lower()
        filtre_num = filtre.replace(" ", "")
        requete = "SELECT id, nom, numero, favori FROM contacts"
        if self.favoris_seuls:
            requete += " WHERE favori = 1"
        requete += " ORDER BY nom COLLATE NOCASE"
        lignes = self.db.execute(requete).fetchall()
        self.total = self.db.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]

        liste = self.racine.ids.liste
        liste.clear_widgets()
        self.sections.clear()

        lettre_courante = None
        for cid, nom, numero, favori in lignes:
            if (filtre and filtre not in nom.lower()
                    and filtre_num not in numero.replace(" ", "")):
                continue

            initiale = nom[:1].upper() if nom else "#"
            lettre_section = initiale if initiale in string.ascii_uppercase else "#"

            if lettre_section != lettre_courante:
                lettre_courante = lettre_section
                entete = SectionLettre(text=lettre_courante)
                liste.add_widget(entete)
                self.sections[lettre_courante] = entete

            liste.add_widget(ContactCard(
                cid=cid, nom=nom, numero=numero, favori=favori,
                initiale=initiale,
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
                         color=(0.24, 0.42, 0.64, 1), font_size="15sp")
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
        fenetre = ModalView(size_hint=(0.92, None), height=dp(395),
                            background="", background_color=(0, 0, 0, 0),
                            auto_dismiss=False)
        fenetre.add_widget(form)
        form.popup = fenetre
        self.afficher(fenetre)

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
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            intent = Intent(Intent.ACTION_DIAL)
            intent.setData(Uri.parse("tel:" + numero.replace(" ", "")))
            PythonActivity.mActivity.startActivity(intent)
        except Exception:
            self.message("Appel impossible",
                         "Le composeur du téléphone\nn'a pas pu être ouvert.")

    # ---------- Sauvegarde / Restauration fichier ----------
    def _dossiers_sauvegarde(self):
        """Renvoie les dossiers possibles pour le fichier de sauvegarde."""
        dossiers = []
        if platform == "android":
            dossiers.extend([
                "/storage/emulated/0/Download",
                "/storage/emulated/0/Documents",
            ])
        else:
            dossiers.append(os.path.join(os.path.expanduser("~"), "Downloads"))
        dossiers.append(self.user_data_dir)
        return dossiers

    def sauvegarder_fichier(self):
        """Enregistre tous les contacts dans un fichier sauvegarde_contacts.txt."""
        contacts = self.db.execute(
            "SELECT nom, numero, favori FROM contacts ORDER BY nom COLLATE NOCASE"
        ).fetchall()
        if not contacts:
            self.message("Sauvegarder", "Aucun contact à sauvegarder.")
            return

        texte = texte_pour_sauvegarde(contacts)
        for dossier in self._dossiers_sauvegarde():
            try:
                os.makedirs(dossier, exist_ok=True)
                chemin = os.path.join(dossier, NOM_FICHIER_BACKUP)
                with open(chemin, "w", encoding="utf-8") as fichier:
                    fichier.write(texte)
                self.message(
                    "Sauvegarde réussie",
                    f"{len(contacts)} contact(s) enregistré(s) dans :\n"
                    f"{chemin}\n\n"
                    "Copiez ce fichier vers votre autre téléphone\n"
                    "puis appuyez sur « Restaurer »."
                )
                return
            except Exception:
                continue

        self.message(
            "Sauvegarde impossible",
            "Impossible d'écrire le fichier sur ce téléphone."
        )

    def restaurer_fichier(self):
        """Charge les contacts depuis sauvegarde_contacts.txt sur le nouveau téléphone."""
        for dossier in self._dossiers_sauvegarde():
            chemin = os.path.join(dossier, NOM_FICHIER_BACKUP)
            if os.path.isfile(chemin):
                try:
                    with open(chemin, "r", encoding="utf-8") as fichier:
                        texte = fichier.read()
                    self._importer_texte(texte)
                    return
                except Exception:
                    pass

        self.message(
            "Fichier introuvable",
            f"Placez le fichier « {NOM_FICHIER_BACKUP} »\n"
            "dans le dossier Téléchargements (Download)\n"
            "de ce téléphone, puis réessayez."
        )

    def _importer_texte(self, texte):
        """Ajoute les contacts du texte ; ignore ceux dont le numero existe deja."""
        valides = contacts_depuis_sauvegarde(texte)
        if not valides:
            self.message(
                "Restaurer",
                "Aucun contact valide trouvé dans le fichier."
            )
            return
        existants = {numero.replace(" ", "")
                     for (numero,) in self.db.execute("SELECT numero FROM contacts")}
        ajoutes = 0
        for nom, numero, favori in valides:
            cle = numero.replace(" ", "")
            if cle in existants:
                continue
            self.db.execute(
                "INSERT INTO contacts (nom, numero, favori) VALUES (?, ?, ?)",
                (nom, numero, favori))
            existants.add(cle)
            ajoutes += 1
        self.db.commit()
        self.rafraichir()
        ignores = len(valides) - ajoutes
        resume = f"{ajoutes} contact{'s' if ajoutes > 1 else ''} restauré{'s' if ajoutes > 1 else ''}."
        if ignores:
            resume += f"\n{ignores} déjà présent{'s' if ignores > 1 else ''} (ignoré{'s' if ignores > 1 else ''})."
        self.message("Restaurer", resume)


if __name__ == "__main__":
    RegistreApp().run()
