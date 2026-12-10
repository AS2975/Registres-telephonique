    """Registre Telephonique - application Kivy pour Android (et PC).
Fonctions : ajouter, modifier, supprimer, rechercher, favoris, appeler,
exporter et importer les contacts (pour les transferer sur un autre appareil).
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
from kivy.uix.popup import Popup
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
    background_color: self.fond
    foreground_color: .1, .1, .15, 1
    hint_text_color: .55, .57, .65, 1
    cursor_color: hex('#3F51B5')
    font_size: sp(16)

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
        BoxLayout:
            size_hint_y: None
            height: dp(40)
            padding: dp(16), 0
            spacing: dp(8)
            RoundButton:
                text: 'Exporter'
                bg: hex('#3F51B5')
                on_release: app.exporter()
            RoundButton:
                text: 'Importer'
                bg: hex('#00897B')
                on_release: app.ouvrir_import()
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
        hint_text: 'Ex. Assiklé Hiphrani'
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
        hint_text: 'Ex. 677 16 46 46'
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

# Premiere ligne du texte exporte (sert a reconnaitre le format).
ENTETE_EXPORT = "REGISTRE_TELEPHONIQUE"


def nettoyer_numero(numero):
    """Garde seulement chiffres, + et espaces ; supprime les espaces en trop."""
    propre = "".join(c for c in numero if c in "0123456789+ ")
    return " ".join(propre.split())


def texte_pour_export(contacts):
    """Transforme [(nom, numero, favori), ...] en texte : une ligne par contact."""
    lignes = [ENTETE_EXPORT]
    for nom, numero, favori in contacts:
        lignes.append(f"{nom.replace(';', ',')};{numero};{favori}")
    return "\n".join(lignes)


def contacts_depuis_texte(texte):
    """Lit un texte exporte et renvoie la liste [(nom, numero, favori), ...].
    Les lignes invalides (sans nom, numero trop court...) sont ignorees."""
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
        self.fenetres = []  # fenetres ouvertes (pour le bouton Retour)
        self.racine = Racine()
        Clock.schedule_once(lambda dt: self.rafraichir(), 0)
        return self.racine

    def on_start(self):
        # Bouton Retour d'Android : ferme la fenetre ouverte au lieu de quitter.
        Window.bind(on_keyboard=self.touche_clavier)

    def touche_clavier(self, fenetre, touche, *args):
        if touche == 27 and self.fenetres:
            self.fenetres[-1].dismiss()
            return True
        return False

    def on_pause(self):
        # Indispensable : sans cela l'appli peut se fermer quand on part dans
        # WhatsApp (Exporter) et il faut la relancer au retour.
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
        """Ouvre une fenetre en gardant sa trace (pour le bouton Retour)."""
        self.fenetres.append(fenetre)
        fenetre.bind(on_dismiss=self.fenetre_fermee)
        fenetre.open()

    def fenetre_fermee(self, fenetre):
        if fenetre in self.fenetres:
            self.fenetres.remove(fenetre)

    def message(self, titre, texte):
        """Petite fenetre d'information avec un bouton OK."""
        contenu = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(12))
        etiquette = Label(text=texte, halign="center", valign="middle")
        etiquette.bind(size=lambda inst, taille: setattr(inst, "text_size", taille))
        bouton = RoundButton(text="OK", size_hint_y=None, height=dp(46),
                             bg=[0.25, 0.32, 0.71, 1])
        contenu.add_widget(etiquette)
        contenu.add_widget(bouton)
        fenetre = Popup(title=titre, content=contenu,
                        size_hint=(0.86, None), height=dp(240))
        bouton.bind(on_release=fenetre.dismiss)
        self.afficher(fenetre)

    # ---------- Affichage ----------
    def rafraichir(self, filtre=""):
        racine = getattr(self, "racine", None)
        if racine is None:  # l'ecran n'est pas encore pret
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
        for cid, nom, numero, favori in lignes:
            if (filtre and filtre not in nom.lower()
                    and filtre_num not in numero.replace(" ", "")):
                continue
            liste.add_widget(ContactCard(
                cid=cid, nom=nom, numero=numero, favori=favori,
                initiale=nom[:1].upper() or "?",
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

    # ---------- Export / Import ----------
    def exporter(self):
        """Partage tous les contacts sous forme de texte (WhatsApp, SMS, mail...)."""
        contacts = self.db.execute(
            "SELECT nom, numero, favori FROM contacts ORDER BY nom COLLATE NOCASE"
        ).fetchall()
        if not contacts:
            self.message("Exporter", "Aucun contact à exporter.")
            return
        texte = texte_pour_export(contacts)
        if platform == "android":
            try:
                from jnius import autoclass, cast
                Intent = autoclass("android.content.Intent")
                String = autoclass("java.lang.String")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                intent = Intent()
                intent.setAction(Intent.ACTION_SEND)
                intent.setType("text/plain")
                intent.putExtra(Intent.EXTRA_SUBJECT, String("Mes contacts"))
                intent.putExtra(Intent.EXTRA_TEXT, String(texte))
                choix = Intent.createChooser(
                    intent,
                    cast("java.lang.CharSequence", String("Exporter les contacts")))
                PythonActivity.mActivity.startActivity(choix)
                return
            except Exception:
                pass  # on essaie la copie dans le presse-papiers ci-dessous
        try:
            from kivy.core.clipboard import Clipboard
            Clipboard.copy(texte)
            self.message("Exporter",
                         "Les contacts ont été copiés.\nCollez-les où vous voulez.")
        except Exception:
            self.message("Exporter", "Export impossible sur cet appareil.")

    def ouvrir_import(self):
        """Fenetre ou l'on colle le texte exporte, puis on valide."""
        zone = TextInput(hint_text="Appui long ici, puis « Coller »")
        boite = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(10))
        boutons = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        fenetre = Popup(title="Importer des contacts", content=boite,
                        size_hint=(0.94, 0.75), auto_dismiss=False)

        def coller(*args):
            try:
                from kivy.core.clipboard import Clipboard
                zone.text = Clipboard.paste() or ""
            except Exception:
                pass

        def valider(*args):
            texte = zone.text
            fenetre.dismiss()
            self.importer(texte)

        annuler = RoundButton(text="Annuler", bg=[0.62, 0.62, 0.62, 1])
        annuler.bind(on_release=fenetre.dismiss)
        bouton_coller = RoundButton(text="Coller", bg=[0.25, 0.32, 0.71, 1])
        bouton_coller.bind(on_release=coller)
        ok = RoundButton(text="Importer", bg=[0.26, 0.65, 0.40, 1])
        ok.bind(on_release=valider)
        boutons.add_widget(annuler)
        boutons.add_widget(bouton_coller)
        boutons.add_widget(ok)
        boite.add_widget(zone)
        boite.add_widget(boutons)
        self.afficher(fenetre)

    def importer(self, texte):
        """Ajoute les contacts du texte colle ; ignore ceux dont le numero existe."""
        valides = contacts_depuis_texte(texte)
        if not valides:
            self.message("Importer",
                         "Aucun contact valide trouvé.\nCollez le texte envoyé\n"
                         "par le bouton Exporter.")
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
        resume = f"{ajoutes} contact{'s' if ajoutes > 1 else ''} ajouté{'s' if ajoutes > 1 else ''}."
        if ignores:
            resume += f"\n{ignores} déjà présent{'s' if ignores > 1 else ''} (ignoré{'s' if ignores > 1 else ''})."
        self.message("Importer", resume)


if __name__ == "__main__":
    RegistreApp().run()
