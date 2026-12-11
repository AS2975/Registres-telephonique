[app]
title = Registre Telephonique
package.name = registre
package.domain = org.monregistre
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,pyjnius,sqlite3
orientation = portrait
fullscreen = 0

icon.filename = %(source.dir)s/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/icon_fg.png
icon.adaptive_background.filename = %(source.dir)s/icon_bg.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #283593

android.api = 34
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, x86_64
android.accept_sdk_license = True
android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1

