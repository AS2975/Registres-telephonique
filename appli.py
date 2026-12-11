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
from kivy.graphics import Color, Ellipse, Line, Mesh, RoundedRectangle
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (BooleanProperty, ListProperty, NumericProperty,
                             StringProperty)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

if platform == "android":
    try:
        from android.runnable import run_on_ui_thread

        @run_on_ui_thread
        def activer_plein_ecran():
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            View = autoclass("android.view.View")
            WindowManager = autoclass("android.view.WindowManager")
            window = PythonActivity.mActivity.getWindow()
            window.clearFlags(WindowManager.LayoutParams.FLAG_TRANSLUCENT_STATUS)
            window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS)
            window.setStatusBarColor(0x00000000)
            window.getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
            )

        activer_plein_ecran()
    except Exception:
        pass

Window.clearcolor = (0.953, 0.969, 0.988, 1)

KV = """
#:import hex kivy.utils.get_color_from_hex

<PiluleAction>:
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    color: self.fg
    bold: True
    font_size: sp(12.5)
    canvas.before:
        Color:
            rgba: 0.06, 0.20, 0.42, .05
        RoundedRectangle:
            pos: self.x, self.y - dp(1.5)
            size: self.width, self.height
            radius: [self.height / 2.0]
        Color:
            rgba: self.bg if self.state == 'normal' else [min(1.0, c * 1.15) for c in self.bg[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [self.height / 2.0]
        Color:
            rgba: self.bordure
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, self.height / 2.0]
            width: dp(1)

<BoutonFavoriBarre>:
    size_hint_x: None
    width: dp(98)
    canvas.before:
        Color:
            rgba: 0.06, 0.20, 0.42, .05
        RoundedRectangle:
            pos: self.x, self.y - dp(1.5)
            size: self.width, self.height
            radius: [self.height / 2.0]
        Color:
            rgba: (hex('#0F4C9C') if root.actif else (1, 1, 1, 1)) if root.state == 'normal' else hex('#DCEBFB')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [self.height / 2.0]
        Color:
            rgba: hex('#0F4C9C') if root.actif else hex('#CFE0F2')
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, self.height / 2.0]
            width: dp(1)
    BoxLayout:
        pos: root.pos
        size: root.size
        padding: dp(9), 0, dp(9), 0
        spacing: dp(4)
        Label:
            text: 'Tous' if root.actif else 'Favoris'
            bold: True
            font_size: sp(12.5)
            color: (1, 1, 1, 1) if root.actif else hex('#0B2545')
            halign: 'right'
            valign: 'middle'
            text_size: self.size
        EtoileDoreeBarre:
            size_hint: None, None
            size: dp(16), dp(16)
            pos_hint: {'center_y': .5}

<ChampTexte>:
    multiline: False
    size_hint_y: None
    height: max(dp(44), self.line_height + dp(20))
    padding: dp(6), dp(11)
    background_normal: ''
    background_active: ''
    background_color: self.fond
    foreground_color: hex('#0B2545')
    hint_text_color: hex('#7B8FA6')
    cursor_color: hex('#2B8AE2')
    font_size: sp(14.5)

<SectionLettre>:
    size_hint_y: None
    height: dp(30)
    padding: dp(4), dp(6), dp(4), dp(2)
    Label:
        text: root.text
        bold: True
        font_size: sp(15)
        color: hex('#0B2545')
        halign: 'left'
        valign: 'middle'
        text_size: self.size

<IndexLettre>:
    size_hint_y: 1
    font_size: sp(9.5)
    bold: True
    color: hex('#2B76C4')
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    padding: 0, 0

<BoutonAppel>:
    size_hint: None, None
    size: dp(82), dp(34)
    pos_hint: {'center_y': .5}
    canvas.before:
        Color:
            rgba: hex('#E3F1FD') if self.state == 'normal' else hex('#C7E1FA')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(17)]
        Color:
            rgba: hex('#C4DFF9')
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(17)]
            width: dp(0.8)
    BoxLayout:
        pos: root.pos
        size: root.size
        padding: dp(10), 0, dp(10), 0
        spacing: dp(5)
        IconeTelephone:
            size_hint: None, None
            size: dp(16), dp(16)
            pos_hint: {'center_y': .5}
        Label:
            text: 'Appel'
            bold: True
            font_size: sp(12.5)
            color: hex('#1E6BB8')
            halign: 'left'
            valign: 'middle'
            text_size: self.size

<ContactCard>:
    size_hint_y: None
    height: dp(76)
    padding: dp(14), dp(10)
    spacing: dp(12)
    canvas.before:
        Color:
            rgba: 0.06, 0.20, 0.42, .06
        RoundedRectangle:
            pos: self.x, self.y - dp(2)
            size: self.width, self.height
            radius: [dp(16)]
        Color:
            rgba: 0.85, 0.91, 0.97, 1
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(16)]
            width: dp(1)
        Color:
            rgba: hex('#EEF6FE') if root.state == 'down' else (1, 1, 1, 1)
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
        spacing: dp(2)
        on_release: app.ouvrir_formulaire(root.cid)
        Label:
            text: root.nom
            bold: True
            font_size: sp(16)
            color: hex('#0B2545')
            halign: 'left'
            valign: 'bottom'
            text_size: self.size
            shorten: True
            shorten_from: 'right'
        Label:
            text: root.numero
            font_size: sp(13.5)
            color: hex('#4E6782')
            halign: 'left'
            valign: 'top'
            text_size: self.size
    Etoile:
        size_hint: None, None
        size: dp(32), dp(32)
        pos_hint: {'center_y': .5}
        actif: root.favori
        on_release: app.basculer_favori(root.cid)
    BoutonAppel:
        on_release: app.appeler(root.numero)

<Racine>:
    FloatLayout:
        VagueEntete:
            size_hint_y: None
            height: dp(108)
            pos_hint: {'top': 1, 'x': 0}

        BoxLayout:
            orientation: 'vertical'
            padding: 0, dp(108), 0, 0
            spacing: dp(10)

            BoxLayout:
                orientation: 'horizontal'
                size_hint_y: None
                height: dp(44)
                padding: dp(18), 0
                spacing: dp(12)
                Label:
                    text: 'Contacts'
                    bold: True
                    font_size: sp(29)
                    color: hex('#0B2545')
                    size_hint_x: None
                    width: self.texture_size[0]
                    valign: 'middle'
                BoxLayout:
                    size_hint: None, None
                    size: badge_lbl.texture_size[0] + dp(22), dp(26)
                    pos_hint: {'center_y': .48}
                    canvas.before:
                        Color:
                            rgba: hex('#E2EFFB')
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(13)]
                    Label:
                        id: badge_lbl
                        text: ('0 contact' if app.total == 0 else str(int(app.total)) + (' contact' if app.total == 1 else ' contacts'))
                        bold: True
                        font_size: sp(12)
                        color: hex('#2C6AA0')
                        halign: 'center'
                        valign: 'middle'
                Widget:

            BoxLayout:
                size_hint_y: None
                height: dp(48)
                padding: dp(18), 0
                BoxLayout:
                    orientation: 'horizontal'
                    padding: dp(14), 0
                    spacing: dp(8)
                    canvas.before:
                        Color:
                            rgba: 0.06, 0.20, 0.42, .05
                        RoundedRectangle:
                            pos: self.x, self.y - dp(1.5)
                            size: self.width, self.height
                            radius: [dp(15)]
                        Color:
                            rgba: hex('#D8E5F3')
                        Line:
                            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(15)]
                            width: dp(1)
                        Color:
                            rgba: 1, 1, 1, 1
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(15)]
                    IconeLoupe:
                        size_hint: None, None
                        size: dp(18), dp(18)
                        pos_hint: {'center_y': .5}
                    ChampTexte:
                        id: recherche
                        hint_text: 'Rechercher un nom ou un numéro...'
                        fond: 1, 1, 1, 0
                        pos_hint: {'center_y': .5}
                        on_text: app.rafraichir(self.text)

            BoxLayout:
                size_hint_y: None
                height: dp(40)
                padding: dp(18), 0
                spacing: dp(8)
                PiluleAction:
                    text: 'Sauvegarder'
                    bg: hex('#0F4C9C')
                    fg: 1, 1, 1, 1
                    bordure: hex('#0F4C9C')
                    on_release: app.choisir_emplacement_sauvegarde()
                PiluleAction:
                    text: 'Restaurer'
                    bg: hex('#2B7DE9')
                    fg: 1, 1, 1, 1
                    bordure: hex('#2B7DE9')
                    on_release: app.choisir_emplacement_restauration()
                BoutonFavoriBarre:
                    actif: app.favoris_seuls
                    on_release: app.basculer_filtre_favoris()

            BoxLayout:
                orientation: 'horizontal'
                ScrollView:
                    id: scroll_contacts
                    do_scroll_x: False
                    bar_width: dp(2)
                    bar_color: hex('#90CAF9')
                    BoxLayout:
                        id: liste
                        orientation: 'vertical'
                        size_hint_y: None
                        height: self.minimum_height
                        spacing: dp(10)
                        padding: dp(18), dp(2), dp(6), dp(100)

                BoxLayout:
                    id: index_alpha
                    orientation: 'vertical'
                    size_hint_x: None
                    width: dp(22)
                    padding: 0, dp(4), dp(4), dp(82)

        Button:
            text: '+'
            font_size: sp(32)
            bold: True
            size_hint: None, None
            size: dp(58), dp(58)
            pos_hint: {'right': .92, 'y': .035}
            background_normal: ''
            background_down: ''
            background_color: 0, 0, 0, 0
            color: 1, 1, 1, 1
            canvas.before:
                Color:
                    rgba: 0.06, 0.28, 0.60, .24
                Ellipse:
                    pos: self.x, self.y - dp(3)
                    size: self.width, self.height
                Color:
                    rgba: hex('#2385E0') if self.state == 'normal' else hex('#0F4C9C')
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
        color: hex('#0B2545')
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
        color: hex('#2C5282')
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
        color: hex('#2C5282')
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
        color: hex('#0F4C9C')
        size_hint_y: None
        height: dp(22)
    BoxLayout:
        size_hint_y: None
        height: dp(46)
        spacing: dp(8)
        PiluleAction:
            text: 'Supprimer'
            bg: hex('#546E7A')
            fg: 1, 1, 1, 1
            bordure: hex('#546E7A')
            opacity: 1 if root.cid else 0
            disabled: not root.cid
            on_release: root.supprimer()
        PiluleAction:
            text: 'Annuler'
            bg: hex('#E2EFFB')
            fg: hex('#0B2545')
            bordure: hex('#CFE0F2')
            on_release: root.fermer()
        PiluleAction:
            text: 'Enregistrer'
            bg: hex('#0F4C9C')
            fg: 1, 1, 1, 1
            bordure: hex('#0F4C9C')
            on_release: root.enregistrer(champ_nom.text, champ_num.text)
"""

COULEURS = [
    (0.35, 0.67, 0.93, 1),
    (0.28, 0.61, 0.91, 1),
    (0.32, 0.64, 0.92, 1),
    (0.22, 0.55, 0.87, 1),
    (0.38, 0.70, 0.95, 1),
]

ENTETE_BACKUP = "REGISTRE_TELEPHONIQUE"
NOM_FICHIER_BACKUP = "sauvegarde_contacts.txt"


def nettoyer_numero(numero):
    propre = "".join(c for c in numero if c in "0123456789+ ")
    return " ".join(propre.split())


def texte_pour_sauvegarde(contacts):
    lignes = [ENTETE_BACKUP]
    for nom, numero, favori in contacts:
        lignes.append(f"{nom.replace(';', ',')};{numero};{favori}")
    return "\n".join(lignes)


def contacts_depuis_sauvegarde(texte):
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


def _points_etoile(cx, cy, r_ext):
    r_int = r_ext * 0.42
    pts = []
    for i in range(10):
        angle = math.pi / 2.0 + i * (math.pi / 5.0)
        rayon = r_ext if i % 2 == 0 else r_int
        pts.append((cx + rayon * math.cos(angle), cy + rayon * math.sin(angle)))
    return pts


class VagueEntete(Widget):
    """Vague bleue haute definie avec liseret net et profondeur soignee."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def _courbe_vague(self, t, decalage_y=0.0):
        val = (
            0.44
            + 0.14 * math.sin(t * math.pi * 1.15 - 0.35)
            - 0.12 * (t ** 1.4)
            + decalage_y
        )
        return max(0.14, min(0.88, val))

    def dessiner(self, *args):
        self.canvas.clear()
        if self.width <= 0 or self.height <= 0:
            return
        w, h = self.width, self.height
        x0, y0 = self.x, self.y
        steps = 80

        verts_arriere = []
        idx_arriere = []
        ligne_arriere = []
        for i in range(steps + 1):
            t = i / steps
            x = x0 + t * w
            y_vague = y0 + h * self._courbe_vague(t, decalage_y=0.07)
            y_top = y0 + h
            verts_arriere.extend([x, y_vague, 0, 0, x, y_top, 0, 0])
            idx_arriere.extend([2 * i, 2 * i + 1])
            ligne_arriere.extend([x, y_vague])

        verts_avant = []
        idx_avant = []
        ligne_avant = []
        for i in range(steps + 1):
            t = i / steps
            x = x0 + t * w
            y_vague = y0 + h * self._courbe_vague(t, decalage_y=0.0)
            y_top = y0 + h
            verts_avant.extend([x, y_vague, 0, 0, x, y_top, 0, 0])
            idx_avant.extend([2 * i, 2 * i + 1])
            ligne_avant.extend([x, y_vague])

        with self.canvas:
            Color(0.76, 0.87, 0.98, 1)
            Mesh(vertices=verts_arriere, indices=idx_arriere, mode="triangle_strip")
            Color(0.55, 0.76, 0.96, 1)
            Line(points=ligne_arriere, width=dp(1.4), cap="round", joint="round")

            Color(0.07, 0.35, 0.74, 1)
            Mesh(vertices=verts_avant, indices=idx_avant, mode="triangle_strip")
            Color(0.18, 0.52, 0.90, 1)
            Line(points=ligne_avant, width=dp(1.8), cap="round", joint="round")


class IconeLoupe(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def dessiner(self, *args):
        self.canvas.clear()
        cx, cy = self.center_x - dp(1.5), self.center_y + dp(1.5)
        r = dp(5.2)
        with self.canvas:
            Color(0.36, 0.47, 0.59, 1)
            Line(circle=(cx, cy, r), width=dp(1.5))
            Line(points=[cx + r * 0.72, cy - r * 0.72,
                         cx + r * 1.55, cy - r * 1.55], width=dp(1.7))


class IconeTelephone(Widget):
    """Combine telephonique net et equilibre dessine en vectoriel."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def dessiner(self, *args):
        self.canvas.clear()
        cx, cy = self.center
        angle_rot = math.radians(-40.0)
        cos_r = math.cos(angle_rot)
        sin_r = math.sin(angle_rot)

        def rot(px, py):
            return (
                cx + px * cos_r - py * sin_r,
                cy + px * sin_r + py * cos_r,
            )

        pts_arc = []
        for k in range(25):
            t = k / 24.0
            ang = math.pi * (0.18 + 0.64 * t)
            lx = dp(5.6) * math.cos(ang)
            ly = dp(3.1) * math.sin(ang) + dp(0.6)
            pts_arc.append(rot(lx, ly))

        ext_gauche = rot(-dp(6.2), -dp(0.8))
        ext_droite = rot(dp(6.2), -dp(0.8))

        ligne_complete = [ext_gauche[0], ext_gauche[1]]
        for x_p, y_p in pts_arc:
            ligne_complete.extend([x_p, y_p])
        ligne_complete.extend([ext_droite[0], ext_droite[1]])

        ec_r = dp(2.4)
        with self.canvas:
            Color(0.10, 0.39, 0.73, 1)
            Line(points=ligne_complete, width=dp(2.2), cap="round", joint="round")
            Ellipse(pos=(ext_gauche[0] - ec_r, ext_gauche[1] - ec_r),
                    size=(ec_r * 2.0, ec_r * 2.0))
            Ellipse(pos=(ext_droite[0] - ec_r, ext_droite[1] - ec_r),
                    size=(ec_r * 2.0, ec_r * 2.0))


class EtoileDoreeBarre(Widget):
    """Etoile doree bien definie et nette dans le bouton Favoris."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def dessiner(self, *args):
        self.canvas.clear()
        cx, cy = self.center
        r = min(self.width, self.height) * 0.48
        pts = _points_etoile(cx, cy, r)
        sommets = [cx, cy, 0, 0]
        contour = []
        for x, y in pts + [pts[0]]:
            sommets.extend([x, y, 0, 0])
            contour.extend([x, y])
        with self.canvas:
            Color(1.0, 0.76, 0.08, 1)
            Mesh(vertices=sommets, indices=list(range(len(sommets) // 4)),
                 mode="triangle_fan")
            Color(0.82, 0.50, 0.02, 1)
            Line(points=contour, width=dp(1.2), close=True, joint="round")


class BoutonFavoriBarre(ButtonBehavior, FloatLayout):
    actif = BooleanProperty(False)


class PiluleAction(Button):
    bg = ListProperty([0.06, 0.30, 0.61, 1])
    fg = ListProperty([1, 1, 1, 1])
    bordure = ListProperty([0.06, 0.30, 0.61, 1])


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
    """Etoile de favori sur chaque carte contact."""
    actif = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner, actif=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def dessiner(self, *args):
        self.canvas.clear()
        cx, cy = self.center
        r = min(self.width, self.height) * 0.44
        pts = _points_etoile(cx, cy, r)
        sommets = [cx, cy, 0, 0]
        contour = []
        for x, y in pts + [pts[0]]:
            sommets.extend([x, y, 0, 0])
            contour.extend([x, y])
        with self.canvas:
            if self.actif:
                Color(1.0, 0.76, 0.08, 1)
                Mesh(vertices=sommets, indices=list(range(len(sommets) // 4)),
                     mode="triangle_fan")
                Color(0.82, 0.50, 0.02, 1)
                Line(points=contour, width=dp(1.2), close=True, joint="round")
            else:
                Color(0.24, 0.44, 0.68, 1)
                Line(points=contour, width=dp(1.4), close=True, joint="round")


class ContactCard(ButtonBehavior, BoxLayout):
    cid = NumericProperty(0)
    nom = StringProperty("")
    numero = StringProperty("")
    favori = NumericProperty(0)
    initiale = StringProperty("?")
    couleur = ListProperty([0.35, 0.67, 0.93, 1])


class BoutonAppel(ButtonBehavior, FloatLayout):
    pass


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
        barre = self.racine.ids.index_alpha
        barre.clear_widgets()
        for lettre in list(string.ascii_uppercase) + ["#"]:
            btn = IndexLettre(text=lettre)
            btn.bind(on_release=lambda inst, l=lettre: self.aller_a_lettre(l))
            barre.add_widget(btn)

    def aller_a_lettre(self, lettre):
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

    def afficher(self, fenetre):
        self.fenetres.append(fenetre)
        fenetre.bind(on_dismiss=self.fenetre_fermee)
        fenetre.open()

    def fenetre_fermee(self, fenetre):
        if fenetre in self.fenetres:
            self.fenetres.remove(fenetre)

    def message(self, titre, texte):
        contenu = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12))
        with contenu.canvas.before:
            Color(1, 1, 1, 1)
            rect = RoundedRectangle(pos=contenu.pos, size=contenu.size, radius=[dp(18)])
        contenu.bind(
            pos=lambda inst, val: setattr(rect, "pos", val),
            size=lambda inst, val: setattr(rect, "size", val),
        )
        etiquette = Label(
            text=texte,
            halign="center",
            valign="middle",
            color=(0.04, 0.15, 0.27, 1),
            font_size=sp(14),
        )
        etiquette.bind(size=lambda inst, taille: setattr(inst, "text_size", taille))
        bouton = PiluleAction(
            text="OK",
            size_hint_y=None,
            height=dp(42),
            bg=[0.06, 0.30, 0.61, 1],
            fg=[1, 1, 1, 1],
            bordure=[0.06, 0.30, 0.61, 1],
        )
        contenu.add_widget(etiquette)
        contenu.add_widget(bouton)
        fenetre = ModalView(
            size_hint=(0.88, None),
            height=dp(265),
            background="",
            background_color=(0, 0, 0, 0),
        )
        fenetre.add_widget(contenu)
        bouton.bind(on_release=fenetre.dismiss)
        self.afficher(fenetre)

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

    def _dossiers_sauvegarde(self):
        dossiers = []
        if platform == "android":
            for d in [
                "/storage/emulated/0/Download",
                "/storage/emulated/0/Documents",
                "/storage/emulated/0",
            ]:
                if os.path.isdir(d) and d not in dossiers:
                    dossiers.append(d)
        else:
            downloads = os.path.join(os.path.expanduser("~"), "Downloads")
            if os.path.isdir(downloads):
                dossiers.append(downloads)
            home = os.path.expanduser("~")
            if os.path.isdir(home) and home not in dossiers:
                dossiers.append(home)
        if self.user_data_dir and self.user_data_dir not in dossiers:
            dossiers.append(self.user_data_dir)
        return dossiers

    def _demander_permissions_android(self):
        if platform != "android":
            return
        try:
            from android.permissions import Permission, request_permissions
            request_permissions([
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE,
            ])
        except Exception:
            pass

    def choisir_emplacement_sauvegarde(self):
        self._demander_permissions_android()
        contacts = self.db.execute(
            "SELECT nom, numero, favori FROM contacts ORDER BY nom COLLATE NOCASE"
        ).fetchall()
        if not contacts:
            self.message("Sauvegarder", "Aucun contact à sauvegarder.")
            return

        dossiers = self._dossiers_sauvegarde()
        chemin_depart = dossiers[0] if dossiers else os.getcwd()

        contenu = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        with contenu.canvas.before:
            Color(1, 1, 1, 1)
            rect = RoundedRectangle(pos=contenu.pos, size=contenu.size, radius=[dp(18)])
        contenu.bind(
            pos=lambda inst, val: setattr(rect, "pos", val),
            size=lambda inst, val: setattr(rect, "size", val),
        )

        titre = Label(
            text="Choisir le dossier de sauvegarde",
            bold=True,
            font_size=sp(16),
            color=(0.04, 0.15, 0.27, 1),
            size_hint_y=None,
            height=dp(28),
        )
        champ_nom = ChampTexte(
            text=NOM_FICHIER_BACKUP,
            hint_text="Nom du fichier (ex. sauvegarde_contacts.txt)",
            fond=[0.945, 0.965, 0.988, 1],
        )
        selecteur = FileChooserListView(
            path=chemin_depart,
            dirselect=True,
            size_hint_y=1,
        )

        barre_dossiers = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        for d in dossiers[:3]:
            nom_court = os.path.basename(d) or "Stockage"
            btn_d = PiluleAction(
                text=nom_court,
                bg=[0.88, 0.93, 0.98, 1],
                fg=[0.04, 0.15, 0.27, 1],
                bordure=[0.81, 0.88, 0.95, 1],
            )
            btn_d.bind(on_release=lambda inst, cible=d: setattr(selecteur, "path", cible))
            barre_dossiers.add_widget(btn_d)

        fenetre = ModalView(
            size_hint=(0.94, 0.84),
            background="",
            background_color=(0, 0, 0, 0),
        )

        barre_bas = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_annuler = PiluleAction(
            text="Annuler",
            bg=[0.88, 0.93, 0.98, 1],
            fg=[0.04, 0.15, 0.27, 1],
            bordure=[0.81, 0.88, 0.95, 1],
        )
        btn_valider = PiluleAction(
            text="Enregistrer ici",
            bg=[0.06, 0.30, 0.61, 1],
            fg=[1, 1, 1, 1],
            bordure=[0.06, 0.30, 0.61, 1],
        )

        def valider_sauvegarde(*args):
            dossier = selecteur.path
            if selecteur.selection and os.path.isdir(selecteur.selection[0]):
                dossier = selecteur.selection[0]
            nom_f = (champ_nom.text or "").strip() or NOM_FICHIER_BACKUP
            if not nom_f.lower().endswith(".txt"):
                nom_f += ".txt"
            chemin_final = os.path.join(dossier, nom_f)
            fenetre.dismiss()
            self._ecrire_sauvegarde_vers(chemin_final, contacts)

        btn_annuler.bind(on_release=fenetre.dismiss)
        btn_valider.bind(on_release=valider_sauvegarde)
        barre_bas.add_widget(btn_annuler)
        barre_bas.add_widget(btn_valider)

        contenu.add_widget(titre)
        contenu.add_widget(barre_dossiers)
        contenu.add_widget(champ_nom)
        contenu.add_widget(selecteur)
        contenu.add_widget(barre_bas)
        fenetre.add_widget(contenu)
        self.afficher(fenetre)

    def _ecrire_sauvegarde_vers(self, chemin_fichier, contacts):
        texte = texte_pour_sauvegarde(contacts)
        try:
            dossier = os.path.dirname(chemin_fichier)
            if dossier:
                os.makedirs(dossier, exist_ok=True)
            with open(chemin_fichier, "w", encoding="utf-8") as fichier:
                fichier.write(texte)
            self.message(
                "Sauvegarde réussie",
                f"{len(contacts)} contact(s) enregistré(s) dans :\n"
                f"{chemin_fichier}\n\n"
                "Ce fichier reste sur votre stockage même après\n"
                "désinstallation. Vous pourrez le sélectionner\n"
                "avec « Restaurer »."
            )
        except Exception:
            self.message(
                "Sauvegarde impossible",
                "Impossible d'écrire à cet emplacement.\n"
                "Essayez le dossier Téléchargements (Download)."
            )

    def choisir_emplacement_restauration(self):
        self._demander_permissions_android()
        dossiers = self._dossiers_sauvegarde()
        chemin_depart = dossiers[0] if dossiers else os.getcwd()

        for d in dossiers:
            candidat = os.path.join(d, NOM_FICHIER_BACKUP)
            if os.path.isfile(candidat):
                chemin_depart = d
                break

        contenu = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        with contenu.canvas.before:
            Color(1, 1, 1, 1)
            rect = RoundedRectangle(pos=contenu.pos, size=contenu.size, radius=[dp(18)])
        contenu.bind(
            pos=lambda inst, val: setattr(rect, "pos", val),
            size=lambda inst, val: setattr(rect, "size", val),
        )

        titre = Label(
            text="Choisir le fichier de sauvegarde",
            bold=True,
            font_size=sp(16),
            color=(0.04, 0.15, 0.27, 1),
            size_hint_y=None,
            height=dp(28),
        )
        selecteur = FileChooserListView(
            path=chemin_depart,
            filters=["*.txt", "*"],
            size_hint_y=1,
        )

        barre_dossiers = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        for d in dossiers[:3]:
            nom_court = os.path.basename(d) or "Stockage"
            btn_d = PiluleAction(
                text=nom_court,
                bg=[0.88, 0.93, 0.98, 1],
                fg=[0.04, 0.15, 0.27, 1],
                bordure=[0.81, 0.88, 0.95, 1],
            )
            btn_d.bind(on_release=lambda inst, cible=d: setattr(selecteur, "path", cible))
            barre_dossiers.add_widget(btn_d)

        fenetre = ModalView(
            size_hint=(0.94, 0.84),
            background="",
            background_color=(0, 0, 0, 0),
        )

        barre_bas = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_annuler = PiluleAction(
            text="Annuler",
            bg=[0.88, 0.93, 0.98, 1],
            fg=[0.04, 0.15, 0.27, 1],
            bordure=[0.81, 0.88, 0.95, 1],
        )
        btn_restaurer = PiluleAction(
            text="Restaurer ce fichier",
            bg=[0.06, 0.30, 0.61, 1],
            fg=[1, 1, 1, 1],
            bordure=[0.06, 0.30, 0.61, 1],
        )

        def valider_restauration(*args):
            fichier_choisi = None
            if selecteur.selection and os.path.isfile(selecteur.selection[0]):
                fichier_choisi = selecteur.selection[0]
            else:
                defaut = os.path.join(selecteur.path, NOM_FICHIER_BACKUP)
                if os.path.isfile(defaut):
                    fichier_choisi = defaut
            if not fichier_choisi:
                self.message(
                    "Fichier introuvable",
                    "Sélectionnez un fichier .txt dans la liste\n"
                    "ou vérifiez le dossier choisi."
                )
                return
            fenetre.dismiss()
            try:
                with open(fichier_choisi, "r", encoding="utf-8") as f:
                    texte = f.read()
                self._importer_texte(texte)
            except Exception:
                self.message(
                    "Lecture impossible",
                    "Impossible de lire le fichier sélectionné."
                )

        btn_annuler.bind(on_release=fenetre.dismiss)
        btn_restaurer.bind(on_release=valider_restauration)
        barre_bas.add_widget(btn_annuler)
        barre_bas.add_widget(btn_restaurer)

        contenu.add_widget(titre)
        contenu.add_widget(barre_dossiers)
        contenu.add_widget(selecteur)
        contenu.add_widget(barre_bas)
        fenetre.add_widget(contenu)
        self.afficher(fenetre)

    def _importer_texte(self, texte):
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



