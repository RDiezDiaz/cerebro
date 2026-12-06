import io
import re
import discord
import matplotlib
matplotlib.use("Agg")  # Modo sin interfaz gráfica (obligatorio en VPS)
import matplotlib.pyplot as plt

LATEX_BLOCK_PATTERN = re.compile(r"\$\$(.+?)\$\$", re.DOTALL)

def render_latex_to_png(formula: str, index: int) -> discord.File:
    clean_formula = formula.strip().replace("\n", " ")

    fig = plt.figure(figsize=(0.01, 0.01), dpi=220)
    fig.patch.set_facecolor("#2b2d31")  # Fondo oscuro a juego con Discord

    text = fig.text(
        0.5, 0.5,
        f"${clean_formula}$",
        fontsize=16,
        color="#f2f3f5",  # Texto blanco suave
        ha="center",
        va="center"
    )

    # Calcula el tamaño exacto de la fórmula para recortar los bordes sobrantes
    fig.canvas.draw()
    bbox = text.get_window_extent(renderer=fig.canvas.get_renderer())
    width_in = (bbox.width / fig.dpi) + 0.35
    height_in = (bbox.height / fig.dpi) + 0.25
    fig.set_size_inches(width_in, height_in)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=220, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    buf.seek(0)

    return discord.File(fp=buf, filename=f"formula_{index}.png")

def extract_formulas_and_files(text: str) -> tuple[str, list[discord.File]]:
    files: list[discord.File] = []

    def _replace(match: re.Match) -> str:
        formula = match.group(1)
        idx = len(files) + 1
        try:
            files.append(render_latex_to_png(formula, idx))
            return f"\n*(Fórmula {idx} adjunta)*\n"
        except Exception:
            # Si una expresión tiene sintaxis no soportada por mathtext, deja el código legible
            return f"\n```latex\n{formula.strip()}\n```\n"

    cleaned_text = LATEX_BLOCK_PATTERN.sub(_replace, text)
    # Limpia saltos de línea triples excesivos
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text).strip()
    return cleaned_text, files