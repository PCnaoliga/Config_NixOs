"""Generate a restrained, vault-specific Obsidian snippet from palette tokens."""

import argparse
import colorsys
import json
import os
from pathlib import Path
import re
import stat
import tempfile


HEADER = "/* PC Paletas - gerado; editar o renderer no repositorio Nix."
ROLES = {
    "surface", "surface_container", "on_surface", "primary", "secondary",
    "error", "red", "green", "yellow", "blue", "purple", "cyan",
}
NAMES = {
    "#720926": "Dark Minimal",
    "#88C0D0": "Nord Polar Night",
    "#B58B59": "Forest Harmony",
    "#CBA6F5": "Magical Night Sky",
    "#00A6F5": "Blue Lagoon",
    "#F4A261": "Sunny Beach Day",
    "#E1DFD0": "Monochrome Chic",
    "#8FBFCB": "Nord Soft - alternativa",
    "#A34862": "Dark Minimal Noir - alternativa",
    "#B7A16C": "Forest Everforest - alternativa",
    "#C7A6E8": "Lilas Mocha - alternativa",
    "#65B7DE": "Oceano Nightfox - alternativa",
    "#DFA16A": "Por do sol Material - alternativa",
    "#D5D0BB": "Monochrome Zen - alternativa",
}


def rgb(color):
    return tuple(int(color[index:index + 2], 16) for index in (1, 3, 5))


def mix(first, second, amount):
    return "#" + "".join(
        f"{round(a + (b - a) * amount):02X}"
        for a, b in zip(rgb(first), rgb(second))
    )


def luminance(color):
    values = [value / 255 for value in rgb(color)]
    linear = [
        value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        for value in values
    ]
    return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722)))


def contrast(first, second):
    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


def readable(color, backgrounds, minimum=4.5):
    target = max(
        ("#FFFFFF", "#000000"),
        key=lambda value: min(contrast(value, bg) for bg in backgrounds),
    )
    for step in range(101):
        candidate = mix(color, target, step / 100)
        if all(contrast(candidate, bg) >= minimum for bg in backgrounds):
            return candidate
    raise ValueError("Nao foi possivel obter contraste nos fundos informados.")


def validate(data):
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Formato de cores Obsidian desconhecido.")
    for role in ROLES:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(data.get(role, ""))):
            raise ValueError(f"Cor invalida ou ausente: {role}")


def build_colors(data):
    validate(data)
    bg = mix(data["surface"], "#17191D", 0.25)
    sidebar = mix(bg, "#000000", 0.12)
    panel = mix(data["surface_container"], bg, 0.50)
    foreground = readable(mix(data["on_surface"], "#E4E4E7", 0.25),
                          (bg, sidebar, panel), 7.0)
    raised = mix(panel, foreground, 0.04)
    accent = data["primary"].upper()
    tag = mix(panel, accent, 0.10)
    active = mix(bg, accent, 0.12)
    backgrounds = (bg, sidebar, panel, raised, tag, active)
    foreground = readable(foreground, backgrounds, 7.0)
    link = readable(accent, backgrounds)
    accent_hover = mix(accent, foreground, 0.10)
    on_accent = max(
        ("#FFFFFF", "#101114"),
        key=lambda value: min(contrast(value, bg)
                              for bg in (accent, accent_hover)),
    )
    colors = {
        "bg": bg, "sidebar": sidebar, "panel": panel, "raised": raised,
        "foreground": foreground,
        "muted": readable(mix(foreground, bg, 0.35), backgrounds),
        "faint": readable(mix(foreground, bg, 0.50), backgrounds, 3.0),
        "accent": accent, "accent_hover": accent_hover, "on_accent": on_accent,
        "link": link,
        "link_hover": readable(mix(link, foreground, 0.15), backgrounds),
        "secondary": readable(data["secondary"], backgrounds),
        "border": mix(panel, foreground, 0.12),
        "border_hover": mix(panel, foreground, 0.20),
        "selection": mix(bg, link, 0.20),
        "tag": tag, "active": active,
    }
    for role in ("error", "red", "green", "yellow", "blue", "purple", "cyan"):
        colors[role] = readable(data[role], backgrounds)
    colors["highlight"] = mix(bg, colors["yellow"], 0.20)
    return colors


def render(data):
    c = build_colors(data)
    variables = {}

    def assign(value, *names):
        for name in names:
            variables[name] = value

    assign(c["bg"], "background-primary")
    assign(c["sidebar"], "background-primary-alt", "background-secondary",
           "background-secondary-alt", "code-background", "ribbon-background",
           "titlebar-background", "titlebar-background-focused")
    assign(c["panel"], "background-modifier-form-field", "interactive-normal",
           "tab-background-active", "blockquote-background-color")
    assign(c["raised"], "background-modifier-hover",
           "background-modifier-form-field-highlight", "interactive-hover")
    assign(c["border"], "background-modifier-border", "divider-color",
           "indentation-guide-color", "graph-line", "blockquote-border-color")
    assign(c["border_hover"], "background-modifier-border-hover")
    assign(c["accent"], "background-modifier-border-focus", "interactive-accent",
           "color-accent", "checkbox-color")
    assign(c["accent_hover"], "interactive-accent-hover", "color-accent-1",
           "checkbox-color-hover")
    assign(c["foreground"], "text-normal", "code-normal", "inline-title-color",
           "bold-color", "italic-color", "titlebar-text-color-focused",
           "nav-item-color-active", "tab-text-color-focused-active",
           "tab-text-color-active", "icon-color-hover")
    assign(c["muted"], "text-muted", "nav-item-color", "tab-text-color",
           "icon-color", "code-comment", "checklist-done-color", "graph-text")
    assign(c["faint"], "text-faint", "icon-color-disabled")
    assign(c["on_accent"], "text-on-accent", "checkbox-marker-color")
    assign(c["link"], "text-accent", "link-color", "link-external-color",
           "link-url", "tag-color", "icon-color-active", "icon-color-focused",
           "list-marker-color", "graph-node-focused", "code-operator")
    assign(c["link_hover"], "text-accent-hover", "link-color-hover",
           "link-external-color-hover", "tag-color-hover")
    assign(c["selection"], "text-selection", "cursor-line-background")
    assign(c["highlight"], "text-highlight-bg", "text-highlight-bg-active")
    assign(c["foreground"], "text-highlight-fg")
    assign(c["tag"], "tag-background")
    assign(c["raised"], "tag-background-hover")
    assign(c["active"], "nav-item-background-active",
           "background-modifier-active-hover")
    assign(c["error"], "text-error")
    assign(c["yellow"], "text-warning", "code-function", "code-value")
    assign(c["green"], "text-success", "code-string")
    assign(c["purple"], "code-keyword")
    assign(c["cyan"], "code-property", "code-tag")
    for level in range(1, 7):
        assign(c["foreground"], f"h{level}-color")
    for name in ("red", "green", "yellow", "blue", "purple", "cyan"):
        assign(c[name], f"color-{name}", name)
        assign(", ".join(map(str, rgb(c[name]))), f"color-{name}-rgb", f"{name}_x")
    # Another Nord uses its own variables in addition to the Obsidian API.
    aliases = {
        "dark0": c["bg"], "dark1": c["panel"],
        "dark2": c["raised"], "dark3": c["border"],
        "light0": c["foreground"], "light1": c["foreground"],
        "light2": c["foreground"], "light3": c["foreground"],
        "frost0": c["link"], "frost1": c["link"],
        "frost2": c["secondary"], "frost3": c["blue"],
    }
    for name, value in aliases.items():
        assign(value, name)
        assign(", ".join(map(str, rgb(value))), f"{name}_x")
    hue, lightness, saturation = colorsys.rgb_to_hls(
        *(value / 255 for value in rgb(c["accent"]))
    )
    variables.update({
        "accent-h": f"{hue * 360:.3f}",
        "accent-s": f"{saturation * 100:.3f}%",
        "accent-l": f"{lightness * 100:.3f}%",
    })
    title = NAMES.get(c["accent"], "Paleta personalizada")
    lines = [
        HEADER,
        f" * Perfil: {title}; destaque original: {c['accent']}.",
        " * Apenas cores no modo escuro; fontes, tamanhos e layout preservados.",
        " * Links/textos recebem ajuste de contraste; destaque nao e copiado cegamente.",
        " */",
        "body.theme-dark {",
    ]
    for name, value in variables.items():
        # Obsidian may set accent HSL inline from appearance.json.
        important = " !important" if name.startswith("accent-") else ""
        lines.append(f"  --{name}: {value}{important};")
    lines += ["}", ""]
    return "\n".join(lines)


def write_css(path, css):
    path = Path(path)
    if path.suffix != ".css" or path.is_symlink():
        raise ValueError("O destino deve ser um arquivo CSS regular, fora do Store.")
    original = path.read_text() if path.exists() else None
    if original is not None and not original.startswith(HEADER):
        raise ValueError("Arquivo existente nao pertence a esta integracao.")
    if original == css:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent,
            prefix=".pc-paletas-", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            os.fchmod(stream.fileno(), mode)
            stream.write(css)
        if path.is_symlink() or (
            path.exists() and path.read_text() != original
        ):
            raise ValueError("O destino mudou durante a geracao.")
        os.replace(temporary, path)
        return True
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    write_css(args.output, render(data))


if __name__ == "__main__":
    main()
