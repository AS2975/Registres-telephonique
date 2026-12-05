import traceback
from kivy.app import App
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView


def ecran_erreur(texte):
    sv = ScrollView()
    lab = Label(text=texte, size_hint_y=None, color=(1, .3, .3, 1),
                halign="left", valign="top", font_size="12sp")
    lab.bind(width=lambda i, w: setattr(i, "text_size", (w, None)))
    lab.bind(texture_size=lambda i, s: setattr(i, "height", s[1]))
    sv.add_widget(lab)
    return sv


try:
    import appli

    class Lanceur(appli.RegistreApp):
        def build(self):
            try:
                return super().build()
            except Exception:
                return ecran_erreur(traceback.format_exc())

        def rafraichir(self, *a, **k):
            try:
                super().rafraichir(*a, **k)
            except Exception:
                from kivy.core.window import Window
                Window.remove_widget(self.root)
                Window.add_widget(ecran_erreur(traceback.format_exc()))

except Exception:
    _t = traceback.format_exc()

    class Lanceur(App):
        def build(self):
            return ecran_erreur(_t)

Lanceur().run()
