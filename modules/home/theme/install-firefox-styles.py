"""Install scoped, live-theme CSS without owning Firefox's mutable profile."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil


HEADER = "/* PC Firefox Paletas - estilos proprios;"
PREF_START = "// BEGIN PC FIREFOX PALETAS"
PREF_END = "// END PC FIREFOX PALETAS"
PREFS = (
    f"{PREF_START}\n"
    'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);\n'
    f"{PREF_END}\n"
)
PHOTO_FILES = (
    "Nordjpg", "Dark.jpeg", "Florestjpg", "lilasjpg",
    "Oceam.jpg", "PorDoSol.jpg", "outrosjpg",
)


def import_css(content, target):
    start = f"/* BEGIN PC FIREFOX {target} */"
    end = f"/* END PC FIREFOX {target} */"
    block = f'{start}\n@import url("{target}");\n{end}\n'
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end) + r"\n?", re.S)
    if start in content and not pattern.search(content):
        raise ValueError("Bloco de importacao CSS incompleto.")
    content = pattern.sub("", content)
    # @import precisa vir antes das regras e de @namespace, depois de @charset.
    charset = re.match(r'\ufeff?\s*@charset\s+"[^"]+"\s*;\s*\n?', content)
    index = charset.end() if charset else 0
    return content[:index] + block + content[index:]


def preferences(content):
    pattern = re.compile(
        re.escape(PREF_START) + r".*?" + re.escape(PREF_END) + r"\n?", re.S
    )
    if PREF_START in content and not pattern.search(content):
        raise ValueError("Bloco de preferencias incompleto.")
    content = pattern.sub("", content)
    return content + ("" if not content or content.endswith("\n") else "\n") + PREFS


def install(profile, styles, backups, images=None):
    profile, styles, backups = map(Path, (profile, styles, backups))
    if not (profile / "prefs.js").is_file():
        print(f"Firefox: perfil ausente, sem alteracoes: {profile}")
        return False
    if profile.is_symlink() or (profile / "chrome").is_symlink():
        raise ValueError("Recusando perfil/diretorio chrome simbolico.")

    photo_link = profile / "chrome/pc-fotos"
    create_photo_link = False
    entries = [
        ("pc-paleta-chrome.css", "userChrome.css"),
        ("pc-paleta-content.css", "userContent.css"),
    ]
    if images is not None:
        images = Path(images).absolute()
        if not images.is_dir():
            print(f"Firefox: fotos indisponiveis, mantendo configuracao existente: {images}")
        else:
            # Nao renomear, copiar, recolorir ou importar fotos pessoais para o Store.
            for name in PHOTO_FILES:
                if not (images / name).is_file():
                    raise ValueError(f"Foto ausente: {images / name}")
            if photo_link.is_symlink():
                if photo_link.resolve() != images.resolve():
                    raise ValueError(f"Link de fotos pessoal nao sera substituido: {photo_link}")
            elif photo_link.exists():
                raise ValueError(f"Pasta de fotos pessoal nao sera substituida: {photo_link}")
            else:
                create_photo_link = True
            entries.append(("pc-paleta-photos.css", "userContent.css"))

    changes = {}
    for name, base in entries:
        source = (styles / name).read_text()
        if not source.startswith(HEADER):
            raise ValueError("CSS fonte sem identificador.")
        target = profile / "chrome" / name
        if target.is_symlink():
            raise ValueError(f"CSS simbolico: {target}")
        if target.exists() and not target.read_text().startswith(HEADER):
            raise ValueError(f"CSS pessoal nao sera sobrescrito: {target}")
        changes[target] = source
        wrapper = profile / "chrome" / base
        if wrapper.is_symlink():
            raise ValueError(f"CSS simbolico: {wrapper}")
        content = changes.get(
            wrapper, wrapper.read_text() if wrapper.exists() else ""
        )
        changes[wrapper] = import_css(content, name)

    user_js = profile / "user.js"
    if user_js.is_symlink():
        raise ValueError("user.js simbolico nao sera alterado.")
    changes[user_js] = preferences(user_js.read_text() if user_js.exists() else "")
    changes = {
        p: text for p, text in changes.items()
        if not p.exists() or p.read_text() != text
    }
    if not changes and not create_photo_link:
        return False
    backup = backups / ("firefox-css-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    backup.mkdir(parents=True, exist_ok=False)
    # Validar tudo antes da primeira escrita; guardar todos os arquivos alterados.
    for path in changes:
        if path.exists():
            saved = backup / path.relative_to(profile)
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, saved)
    (backup / "created-files.txt").write_text("".join(
        str(p.relative_to(profile)) + "\n" for p in changes if not p.exists()
    ) + ("chrome/pc-fotos\n" if create_photo_link else ""))
    for path, text in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    if create_photo_link:
        photo_link.parent.mkdir(parents=True, exist_ok=True)
        photo_link.symlink_to(images, target_is_directory=True)
    print(f"Firefox: CSS preparado. Backup: {backup}")
    print("Reiniciar Firefox uma vez; trocas futuras usam variaveis do Pywalfox.")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--styles", type=Path, required=True)
    parser.add_argument("--backups", type=Path, required=True)
    parser.add_argument("--images", type=Path)
    args = parser.parse_args()
    install(args.profile, args.styles, args.backups, args.images)
