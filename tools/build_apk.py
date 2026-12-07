"""Build dist/PokemonPlatinum-Hebrew.apk using Android SDK build-tools (no Gradle needed)."""
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SDK = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk')
BUILD_TOOLS = os.path.join(SDK, 'build-tools', '35.0.0')
ANDROID_JAR = os.path.join(SDK, 'platforms', 'android-35', 'android.jar')
AAPT2 = os.path.join(BUILD_TOOLS, 'aapt2.exe')
D8 = os.path.join(BUILD_TOOLS, 'd8.bat')
ZIPALIGN = os.path.join(BUILD_TOOLS, 'zipalign.exe')
APKSIGNER = os.path.join(BUILD_TOOLS, 'apksigner.bat')

AND_DIR = os.path.join(ROOT, 'tools', 'android')
BUILD_DIR = os.path.join(ROOT, 'work', 'apk_build')
ASSETS_DIR = os.path.join(BUILD_DIR, 'assets')
CLASSES_DIR = os.path.join(BUILD_DIR, 'classes')
GEN_DIR = os.path.join(BUILD_DIR, 'gen')
KEYSTORE = os.path.join(ROOT, 'work', 'android.keystore')
BPS_SRC = os.path.join(ROOT, 'dist', 'PokemonPlatinumHebrew', 'pokemon_platinum_hebrew.bps')
OUT_APK = os.path.join(ROOT, 'dist', 'PokemonPlatinum-Hebrew.apk')


def run(cmd):
    print('+', ' '.join(cmd))
    subprocess.check_call(cmd)


def main():
    if os.path.exists(BUILD_DIR):
        shutil.rmtree(BUILD_DIR)
    os.makedirs(ASSETS_DIR, exist_ok=True)
    os.makedirs(CLASSES_DIR, exist_ok=True)
    os.makedirs(GEN_DIR, exist_ok=True)
    shutil.copy2(BPS_SRC, os.path.join(ASSETS_DIR, 'pokemon_platinum_hebrew.bps'))

    res_zip = os.path.join(BUILD_DIR, 'res.zip')
    unaligned_apk = os.path.join(BUILD_DIR, 'unaligned.apk')
    aligned_apk = os.path.join(BUILD_DIR, 'aligned.apk')

    run([AAPT2, 'compile', '--dir', os.path.join(AND_DIR, 'res'), '-o', res_zip])
    run([
        AAPT2, 'link',
        '-I', ANDROID_JAR,
        '--manifest', os.path.join(AND_DIR, 'AndroidManifest.xml'),
        '-A', ASSETS_DIR,
        '--java', GEN_DIR,
        '-o', unaligned_apk,
        res_zip,
    ])

    java_files = [
        os.path.join(GEN_DIR, 'com', 'platinumhe', 'patcher', 'R.java'),
        os.path.join(AND_DIR, 'src', 'com', 'platinumhe', 'patcher', 'Bps.java'),
        os.path.join(AND_DIR, 'src', 'com', 'platinumhe', 'patcher', 'MainActivity.java'),
    ]
    run([
        'javac', '--release', '8', '-encoding', 'UTF-8',
        '-classpath', ANDROID_JAR,
        '-d', CLASSES_DIR,
        *java_files,
    ])

    class_files = []
    for r, _, fs in os.walk(CLASSES_DIR):
        for f in fs:
            if f.endswith('.class'):
                class_files.append(os.path.join(r, f))
    run([D8, '--min-api', '24', '--lib', ANDROID_JAR, '--output', BUILD_DIR, *class_files])

    with zipfile.ZipFile(unaligned_apk, 'a', zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(BUILD_DIR, 'classes.dex'), 'classes.dex')

    run([ZIPALIGN, '-f', '-p', '4', unaligned_apk, aligned_apk])

    if not os.path.exists(KEYSTORE):
        run([
            'keytool', '-genkeypair', '-v',
            '-keystore', KEYSTORE,
            '-alias', 'platinumhe',
            '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000',
            '-storepass', 'platinumhe', '-keypass', 'platinumhe',
            '-dname', 'CN=PokemonPlatinumHebrew,O=Community,C=IL',
        ])

    run([
        APKSIGNER, 'sign',
        '--ks', KEYSTORE,
        '--ks-pass', 'pass:platinumhe',
        '--key-pass', 'pass:platinumhe',
        '--ks-key-alias', 'platinumhe',
        '--out', OUT_APK,
        aligned_apk,
    ])
    run([APKSIGNER, 'verify', OUT_APK])
    print('APK built and verified:', OUT_APK, os.path.getsize(OUT_APK), 'bytes')


if __name__ == '__main__':
    main()
