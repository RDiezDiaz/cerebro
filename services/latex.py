import asyncio
import io
import os
import re
import subprocess
import tempfile
import discord

LATEX_BLOCK_PATTERN = re.compile(
    r"(?:\$\$(.+?)\$\$|\\\[(.+?)\\\]|```(?:latex|tex|math)?\s*(.+?)\s*```)",
    re.DOTALL | re.IGNORECASE
)

TEX_TEMPLATE = r"""
\documentclass[border=0pt]{standalone}
\usepackage[utf8]{inputenc}
\usepackage{amsmath,amssymb,amsfonts,mathtools}
\usepackage{xcolor}
\definecolor{discordbg}{HTML}{2B2D31}
\begin{document}
\setlength{\fboxsep}{12pt}%
\colorbox{discordbg}{%
  \color{white}%
  \begin{tabular}{@{}c@{}}
  $\displaystyle %s $
  \end{tabular}%
}
\end{document}
"""

def _compile_latex_sync(formula: str, index: int) -> discord.File:
    # Limpia posibles delimitadores residuales si Gemini los puso dentro de ```latex ... ```
    clean_formula = formula.strip()
    clean_formula = re.sub(r"^\$\$|\$\$$", "", clean_formula).strip()
    clean_formula = re.sub(r"^\\\[|\\\]$", "", clean_formula).strip()

    tex_source = TEX_TEMPLATE % clean_formula

    with tempfile.TemporaryDirectory() as tmpdir:
        tex_path = os.path.join(tmpdir, "formula.tex")
        pdf_path = os.path.join(tmpdir, "formula.pdf")
        png_prefix = os.path.join(tmpdir, "formula")

        with open(tex_path, "w", encoding="utf-8") as f:
            f.write(tex_source)

        result = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "formula.tex"],
            cwd=tmpdir,
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode != 0:
            print(f"[LaTeX Error] Fórmula:\n{clean_formula}\nLog:\n{result.stdout[-600:]}")
            raise RuntimeError("Fallo al compilar LaTeX")

        subprocess.run(
            ["pdftoppm", "-png", "-r", "300", "-singlefile", pdf_path, png_prefix],
            cwd=tmpdir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=10
        )

        with open(f"{png_prefix}.png", "rb") as img_file:
            buf = io.BytesIO(img_file.read())

    buf.seek(0)
    return discord.File(fp=buf, filename=f"formula_{index}.png")

async def extract_formulas_and_files(text: str) -> tuple[str, list[discord.File]]:
    matches = list(LATEX_BLOCK_PATTERN.finditer(text))
    print(f"[LaTeX Debug] Bloques detectados: {len(matches)} | Respuesta cruda: {repr(text[:250])}")

    if not matches:
        return text, []

    files: list[discord.File] = []
    replacements: list[str] = []

    for match in matches:
        formula = next(g for g in match.groups() if g is not None)
        idx = len(files) + 1
        try:
            discord_file = await asyncio.to_thread(_compile_latex_sync, formula, idx)
            files.append(discord_file)
            replacements.append(f"\n*(Fórmula {idx})*\n")
        except Exception as e:
            print(f"[LaTeX Exception] {e}")
            replacements.append(f"\n```latex\n{formula.strip()}\n```\n")

    result_parts = []
    last_end = 0
    for match, rep in zip(matches, replacements):
        result_parts.append(text[last_end:match.start()])
        result_parts.append(rep)
        last_end = match.end()
    result_parts.append(text[last_end:])

    cleaned_text = re.sub(r"\n{3,}", "\n\n", "".join(result_parts)).strip()
    return cleaned_text, files