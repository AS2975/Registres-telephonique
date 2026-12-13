"""Registre Telephonique - application Kivy pour Android (et PC).
Fonctions : ajouter, modifier, supprimer, rechercher, favoris, appeler,
et sauvegarder/restaurer via le gestionnaire de fichiers Android (ou local).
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
from kivy.metrics import dp, sp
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
    width: dp(96) if app.est_paysage else dp(92)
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
        padding: dp(8), 0, dp(8), 0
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
            size: dp(15), dp(15)
            pos_hint: {'center_y': .5}

<ChampTexte>:
    multiline: False
    size_hint_y: None
    height: max(dp(42), self.line_height + dp(18))
    padding: dp(6), dp(10)
    background_normal: ''
    background_active: ''
    background_color: self.fond
    foreground_color: hex('#0B2545')
    hint_text_color: hex('#7B8FA6')
    cursor_color: hex('#2B8AE2')
    font_size: sp(14.5)

<SectionLettre>:
    size_hint_y: None
    height: dp(28) if app.est_paysage else dp(30)
    padding: dp(4), dp(4), dp(4), dp(2)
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
    font_size: sp(8.5) if app.est_paysage else sp(9.5)
    bold: True
    color: hex('#0D47A1') if root.selectionnee else hex('#64B5F6')
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    padding: 0, 0

<BoutonAppel>:
    size_hint: None, None
    size: dp(78), dp(34)
    pos_hint: {'center_y': .5}
    canvas.before:
        Color:
            rgba: self.couleur_fond[0], self.couleur_fond[1], self.couleur_fond[2], .14
        RoundedRectangle:
            pos: self.x, self.y - dp(1)
            size: self.width, self.height
            radius: [dp(17)]
        Color:
            rgba: self.couleur_fond if self.state == 'normal' else [min(1.0, c * 1.10) for c in self.couleur_fond[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(17)]
    Label:
        pos: root.pos
        size: root.size
        text: 'Appel'
        bold: True
        font_size: sp(12.5)
        color: 1, 1, 1, 1
        halign: 'center'
        valign: 'middle'
        text_size: self.size

<ContactCard>:
    size_hint_y: None
    height: dp(70) if app.est_paysage else dp(72)
    padding: dp(14), dp(8)
    spacing: dp(12)
    canvas.before:
        Color:
            rgba: 0.06, 0.20, 0.42, .04
        RoundedRectangle:
            pos: self.x, self.y - dp(1.5)
            size: self.width, self.height
            radius: [dp(16)]
        Color:
            rgba: 0.89, 0.93, 0.98, 1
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
        size: dp(44), dp(44)
        pos_hint: {'center_y': .5}
        bold: True
        font_size: sp(18.5)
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
            font_size: sp(15.5)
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
        couleur_fond: root.couleur
        on_release: app.appeler(root.numero)

<Racine>:
    FloatLayout:
        VagueEntete:
            size_hint_y: None
            height: dp(54) if app.est_paysage else dp(104)
            pos_hint: {'top': 1, 'x': 0}

        BoxLayout:
            id: conteneur_principal
            orientation: 'vertical'
            size_hint: None, 1
            width: min(root.width, dp(760)) if app.est_paysage else root.width
            pos_hint: {'center_x': .5, 'y': 0}
            padding: 0, (dp(50) if app.est_paysage else dp(102)), 0, 0
            spacing: dp(6) if app.est_paysage else dp(10)

            BoxLayout:
                orientation: 'horizontal'
                size_hint_y: None
                height: dp(38) if app.est_paysage else dp(44)
                padding: dp(18), 0
                spacing: dp(12)
                Label:
                    text: 'Contacts'
                    bold: True
                    font_size: sp(24) if app.est_paysage else sp(29)
                    color: hex('#0B2545')
                    size_hint_x: None
                    width: self.texture_size[0]
                    valign: 'middle'
                BoxLayout:
                    size_hint: None, None
                    size: badge_lbl.texture_size[0] + dp(22), dp(25)
                    pos_hint: {'center_y': .5}
                    canvas.before:
                        Color:
                            rgba: hex('#E2EFFB')
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(12.5)]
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
                height: dp(42) if app.est_paysage else dp(48)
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
                height: dp(38) if app.est_paysage else dp(40)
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
                    bar_width: dp(3)
                    bar_color: hex('#90CAF9')
                    BoxLayout:
                        id: liste
                        orientation: 'vertical'
                        size_hint_y: None
                        height: self.minimum_height
                        spacing: dp(8) if app.est_paysage else dp(10)
                        padding: dp(18), dp(2), dp(8), (dp(76) if app.est_paysage else dp(100))

                BoxLayout:
                    id: index_alpha
                    orientation: 'vertical'
                    size_hint_x: None
                    width: dp(26) if app.est_paysage else dp(24)
                    padding: dp(2), dp(2), dp(6), (dp(16) if app.est_paysage else dp(82))

        Label:
            id: bulle_lettre
            text: app.lettre_bulle
            opacity: 1 if app.lettre_bulle else 0
            size_hint: None, None
            size: dp(54) if app.est_paysage else dp(58), dp(54) if app.est_paysage else dp(58)
            pos_hint: {'right': .90 if app.est_paysage else .88, 'center_y': .52}
            bold: True
            font_size: sp(24) if app.est_paysage else sp(26)
            color: 1, 1, 1, 1
            halign: 'center'
            valign: 'middle'
            text_size: self.size
            canvas.before:
                Color:
                    rgba: 0.06, 0.28, 0.60, .20
                Ellipse:
                    pos: self.x, self.y - dp(2)
                    size: self.width, self.height
                Color:
                    rgba: hex('#1E88E5')
                Ellipse:
                    pos: self.pos
                    size: self.size

        Button:
            text: '+'
            font_size: sp(30) if app.est_paysage else sp(32)
            bold: True
            size_hint: None, None
            size: dp(54) if app.est_paysage else dp(58), dp(54) if app.est_paysage else dp(58)
            pos_hint: {'right': .94 if app.est_paysage else .92, 'y': .035}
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
    padding: dp(18)
    spacing: dp(7)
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
        font_size: sp(18.5)
        color: hex('#0B2545')
        size_hint_y: None
        height: dp(32)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
    Label:
        text: 'Nom complet'
        size_hint_y: None
        height: dp(19)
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
        height: dp(19)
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
        height: dp(20)
    BoxLayout:
        size_hint_y: None
        height: dp(44)
        spacing: dp(8)
        PiluleAction:
            text: 'Supprimer'
            bg: hex('#D9383A')
            fg: 1, 1, 1, 1
            bordure: hex('#D9383A')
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
    (0.678, 0.565, 0.961, 1),  # Violet clair (#AD90F5)
    (0.247, 0.569, 0.965, 1),  # Bleu vif (#3F91F6)
    (0.518, 0.592, 0.678, 1),  # Gris (#8497AD)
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
    """Calcule 10 sommets nets et parfaitement symetriques d'une etoile a 5 branches."""
    r_int = r_ext * 0.385
    pts = []
    for i in range(10):
        angle = math.pi / 2.0 + i * (math.pi / 5.0)
        rayon = r_ext if i % 2 == 0 else r_int
        pts.append((
            cx + rayon * math.cos(angle),
            cy + rayon * math.sin(angle),
        ))
    return pts


def _dessiner_etoile_soignee(canvas, cx, cy, r_ext, active=True):
    """Dessine une etoile nette, propre et bien proportionnee (doree si active, claire si inactive)."""
    pts = _points_etoile(cx, cy, r_ext)
    sommets_fan = [cx, cy, 0, 0]
    contour = []
    for x, y in pts + [pts[0]]:
        sommets_fan.extend([x, y, 0, 0])
        contour.extend([x, y])

    with canvas:
        if active:
            Color(1.0, 0.76, 0.06, 1)
            Mesh(
                vertices=sommets_fan,
                indices=list(range(len(sommets_fan) // 4)),
                mode="triangle_fan",
            )
            Color(0.86, 0.54, 0.02, 1)
            Line(
                points=contour,
                width=dp(1.25),
                close=True,
                cap="round",
                joint="round",
            )
        else:
            Color(0.96, 0.98, 1.0, 0.95)
            Mesh(
                vertices=sommets_fan,
                indices=list(range(len(sommets_fan) // 4)),
                mode="triangle_fan",
            )
            Color(0.45, 0.63, 0.82, 1)
            Line(
                points=contour,
                width=dp(1.25),
                close=True,
                cap="round",
                joint="round",
            )


class VagueEntete(Widget):
    """Courbe organique multicouche fluide, nette et harmonieuse en haut de l'ecran."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def _y_couche(self, t, couche_idx):
        base = 0.50 - 0.17 * math.cos(t * math.pi * 1.05 - 0.25) + 0.15 * (t ** 1.65)
        decalages = [0.00, 0.08, 0.15, 0.21]
        val = base + decalages[couche_idx]
        return max(0.14, min(0.88, val))

    def _construire_couche(self, w, h, x0, y0, steps, couche_idx):
        verts = []
        indices = []
        ligne = []
        for i in range(steps + 1):
            t = i / steps
            x = x0 + t * w
            y_vague = y0 + h * self._y_couche(t, couche_idx)
            y_top = y0 + h
            verts.extend([x, y_vague, 0, 0, x, y_top, 0, 0])
            indices.extend([2 * i, 2 * i + 1])
            ligne.extend([x, y_vague])
        return verts, indices, ligne

    def dessiner(self, *args):
        self.canvas.clear()
        if self.width <= 0 or self.height <= 0:
            return
        w, h = self.width, self.height
        x0, y0 = self.x, self.y
        steps = 220

        couches = [
            self._construire_couche(w, h, x0, y0, steps, idx)
            for idx in range(4)
        ]

        with self.canvas:
            Color(0.82, 0.90, 0.99, 1)
            Mesh(vertices=couches[3][0], indices=couches[3][1], mode="triangle_strip")
            Color(0.66, 0.83, 0.99, 1)
            Line(points=couches[3][2], width=dp(1.1), cap="round", joint="round")

            Color(0.54, 0.77, 0.98, 1)
            Mesh(vertices=couches[2][0], indices=couches[2][1], mode="triangle_strip")
            Color(0.76, 0.89, 1.00, 0.95)
            Line(points=couches[2][2], width=dp(1.2), cap="round", joint="round")

            Color(0.22, 0.56, 0.92, 1)
            Mesh(vertices=couches[1][0], indices=couches[1][1], mode="triangle_strip")
            Color(0.62, 0.82, 0.99, 0.95)
            Line(points=couches[1][2], width=dp(1.35), cap="round", joint="round")

            Color(0.06, 0.33, 0.72, 1)
            Mesh(vertices=couches[0][0], indices=couches[0][1], mode="triangle_strip")
            Color(0.45, 0.74, 0.99, 1)
            Line(points=couches[0][2], width=dp(1.6), cap="round", joint="round")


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


class EtoileDoreeBarre(Widget):
    """Etoile doree nette et symetrique dans le bouton Favoris."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def dessiner(self, *args):
        self.canvas.clear()
        if self.width <= 0 or self.height <= 0:
            return
        cx, cy = self.center
        r = min(self.width, self.height) * 0.48
        _dessiner_etoile_soignee(self.canvas, cx, cy, r, active=True)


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
    selectionnee = BooleanProperty(False)


class Etoile(ButtonBehavior, Widget):
    """Etoile de favori nette et symetrique sur chaque carte contact."""
    actif = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.dessiner, size=self.dessiner, actif=self.dessiner)
        Clock.schedule_once(self.dessiner, 0)

    def dessiner(self, *args):
        self.canvas.clear()
        if self.width <= 0 or self.height <= 0:
            return
        cx, cy = self.center
        r = min(self.width, self.height) * 0.36
        _dessiner_etoile_soignee(self.canvas, cx, cy, r, active=bool(self.actif))


class BoutonAppel(ButtonBehavior, FloatLayout):
    couleur_fond = ListProperty([0.247, 0.569, 0.965, 1])


class ContactCard(ButtonBehavior, BoxLayout):
    cid = NumericProperty(0)
    nom = StringProperty("")
    numero = StringProperty("")
    favori = NumericProperty(0)
    initiale = StringProperty("?")
    couleur = ListProperty([0.247, 0.569, 0.965, 1])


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
    title = "LCMG Répertoire téléphonique"
    icon = "1797167065745.jpg"
    total = NumericProperty(0)
    favoris_seuls = BooleanProperty(False)
    lettre_bulle = StringProperty("")
    est_paysage = BooleanProperty(False)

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
        self.index_boutons = {}
        self.lettre_active = None
        self._timer_bulle = None
        self._activity_result_bound = False
        self._contacts_en_attente_sauvegarde = None
        self.racine = Racine()
        self._construire_index_alphabetique()
        Window.bind(size=self._mettre_a_jour_orientation)
        self._mettre_a_jour_orientation()
        Clock.schedule_once(lambda dt: self.rafraichir(), 0)
        return self.racine

    def _mettre_a_jour_orientation(self, *args):
        w, h = Window.size
        self.est_paysage = (w > h and h < dp(540)) or (w >= dp(900) and w > h)

    def _construire_index_alphabetique(self):
        barre = self.racine.ids.index_alpha
        barre.clear_widgets()
        self.index_boutons.clear()
        for lettre in list(string.ascii_uppercase) + ["#"]:
            btn = IndexLettre(text=lettre)
            btn.bind(on_release=lambda inst, l=lettre: self.aller_a_lettre(l))
            barre.add_widget(btn)
            self.index_boutons[lettre] = btn

    def _masquer_bulle_lettre(self, dt):
        self.lettre_bulle = ""
        self.lettre_active = None
        for btn in self.index_boutons.values():
            btn.selectionnee = False

    def aller_a_lettre(self, lettre):
        self.lettre_active = lettre
        self.lettre_bulle = lettre
        for l, btn in self.index_boutons.items():
            btn.selectionnee = (l == lettre)
        if self._timer_bulle is not None:
            self._timer_bulle.cancel()
        self._timer_bulle = Clock.schedule_once(self._masquer_bulle_lettre, 0.75)
        cible = self.sections.get(lettre)
        if cible is not None:
            self.racine.ids.scroll_contacts.scroll_to(
                cible, padding=dp(8), animate=True
            )

    def on_start(self):
        Window.bind(on_keyboard=self.touche_clavier)
        self._lier_resultat_activite_android()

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
        contenu = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        with contenu.canvas.before:
            Color(1, 1, 1, 1)
            rect = RoundedRectangle(pos=contenu.pos, size=contenu.size, radius=[dp(18)])
        contenu.bind(
            pos=lambda inst, val: setattr(rect, "pos", val),
            size=lambda inst, val: setattr(rect, "size", val),
        )
        titre_lbl = Label(
            text=titre,
            bold=True,
            size_hint_y=None,
            height=dp(26),
            halign="center",
            valign="middle",
            color=(0.06, 0.30, 0.61, 1),
            font_size=sp(16),
        )
        titre_lbl.bind(size=lambda inst, taille: setattr(inst, "text_size", taille))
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
        contenu.add_widget(titre_lbl)
        contenu.add_widget(etiquette)
        contenu.add_widget(bouton)
        largeur_msg = min(0.88, dp(420) / max(1, Window.width))
        hauteur_msg = min(Window.height - dp(24), dp(240) if self.est_paysage else dp(265))
        fenetre = ModalView(
            size_hint=(largeur_msg, None),
            height=hauteur_msg,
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
        largeur_modale = min(0.92, dp(480) / max(1, Window.width))
        hauteur_modale = min(Window.height - dp(24), dp(375) if self.est_paysage else dp(395))
        fenetre = ModalView(size_hint=(largeur_modale, None), height=hauteur_modale,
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

    def _lier_resultat_activite_android(self):
        if platform != "android" or self._activity_result_bound:
            return
        try:
            from android import activity
            activity.bind(on_activity_result=self._on_activity_result)
            self._activity_result_bound = True
        except Exception:
            pass

    def _on_activity_result(self, request_code, result_code, intent):
        if platform != "android":
            return
        try:
            from jnius import autoclass
            Activity = autoclass("android.app.Activity")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            if result_code != Activity.RESULT_OK or intent is None:
                return
            uri = intent.getData()
            if uri is None:
                return
            resolver = PythonActivity.mActivity.getContentResolver()

            if request_code == 101:
                contacts = self._contacts_en_attente_sauvegarde
                if contacts is None:
                    contacts = self.db.execute(
                        "SELECT nom, numero, favori FROM contacts ORDER BY nom COLLATE NOCASE"
                    ).fetchall()
                donnees = texte_pour_sauvegarde(contacts).encode("utf-8")
                out_stream = resolver.openOutputStream(uri, "wt")
                if out_stream is None:
                    out_stream = resolver.openOutputStream(uri)
                if out_stream is not None:
                    out_stream.write(donnees)
                    out_stream.flush()
                    out_stream.close()
                    self._contacts_en_attente_sauvegarde = None
                    Clock.schedule_once(
                        lambda dt, n=len(contacts): self.message(
                            "Sauvegarde réussie",
                            f"{n} contact(s) enregistré(s)\ndans l'emplacement choisi."
                        ),
                        0.1,
                    )

            elif request_code == 102:
                in_stream = resolver.openInputStream(uri)
                if in_stream is not None:
                    BufferedReader = autoclass("java.io.BufferedReader")
                    InputStreamReader = autoclass("java.io.InputStreamReader")
                    StringBuilder = autoclass("java.lang.StringBuilder")
                    reader = BufferedReader(InputStreamReader(in_stream, "UTF-8"))
                    sb = StringBuilder()
                    ligne = reader.readLine()
                    while ligne is not None:
                        sb.append(ligne).append("\n")
                        ligne = reader.readLine()
                    reader.close()
                    in_stream.close()
                    contenu_lu = sb.toString()
                    Clock.schedule_once(
                        lambda dt, txt=contenu_lu: self._importer_texte(txt),
                        0.1,
                    )
        except Exception:
            Clock.schedule_once(
                lambda dt: self.message(
                    "Erreur fichier",
                    "Impossible d'accéder au fichier sélectionné."
                ),
                0.1,
            )

    def choisir_emplacement_sauvegarde(self):
        contacts = self.db.execute(
            "SELECT nom, numero, favori FROM contacts ORDER BY nom COLLATE NOCASE"
        ).fetchall()
        if not contacts:
            self.message("Sauvegarder", "Aucun contact à sauvegarder.")
            return

        self._contacts_en_attente_sauvegarde = contacts

        if platform == "android":
            try:
                self._lier_resultat_activite_android()
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                intent = Intent(Intent.ACTION_CREATE_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                intent.setType("text/plain")
                intent.putExtra(Intent.EXTRA_TITLE, NOM_FICHIER_BACKUP)
                PythonActivity.mActivity.startActivityForResult(intent, 101)
                return
            except Exception:
                pass

        chemin_secours = os.path.join(self.user_data_dir, NOM_FICHIER_BACKUP)
        try:
            with open(chemin_secours, "w", encoding="utf-8") as fichier:
                fichier.write(texte_pour_sauvegarde(contacts))
            self.message(
                "Sauvegarde réussie",
                f"{len(contacts)} contact(s) enregistré(s) dans :\n{chemin_secours}"
            )
        except Exception:
            self.message(
                "Sauvegarde impossible",
                "Impossible d'enregistrer le fichier de sauvegarde."
            )

    def choisir_emplacement_restauration(self):
        if platform == "android":
            try:
                self._lier_resultat_activite_android()
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                intent.setType("*/*")
                PythonActivity.mActivity.startActivityForResult(intent, 102)
                return
            except Exception:
                pass

        chemin_secours = os.path.join(self.user_data_dir, NOM_FICHIER_BACKUP)
        if not os.path.isfile(chemin_secours):
            self.message(
                "Fichier introuvable",
                "Aucun fichier de sauvegarde trouvé."
            )
            return
        try:
            with open(chemin_secours, "r", encoding="utf-8") as fichier:
                self._importer_texte(fichier.read())
        except Exception:
            self.message(
                "Lecture impossible",
                "Impossible de lire le fichier de sauvegarde."
            )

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







