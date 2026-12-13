[app]

title = LCMG Répertoire téléphonique
package.name = lcmgrepertoire
package.domain = org.lcmg

source.dir = .
source.include_exts = py,png,jpg,kv,atlas

version = 1.0
requirements = python3,kivy==2.3.2,pyjnius,android

orientation = all
fullscreen = 0

icon.filename = %(source.dir)s/1797167065745.jpg

android.permissions = INTERNET,CALL_PHONE,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.build_tools_version = 33.0.2
android.accept_sdk_license = True
android.archs = arm64-v8a,armeabi-v7a

[buildozer]

log_level = 2
warn_on_root = 1

