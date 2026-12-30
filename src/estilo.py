"""Estilo visual "Bosque y granada" para las gráficas del proyecto."""

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import PathPatch
from matplotlib.path import Path as Trazo

SERIE_1 = "#003E26"  # bosque-1: el dato importante
SERIE_2 = "#C95463"  # granada-3: la segunda serie
NEUTRO = "#C9CEC9"  # el resto de los datos
REJILLA = "#E5E8E5"
TINTA = "#17211B"
TINTA_SUAVE = "#5B645E"


def aplicar_estilo():
    instaladas = {fuente.name for fuente in font_manager.fontManager.ttflist}
    if "Hanken Grotesk" in instaladas:
        plt.rcParams["font.family"] = "Hanken Grotesk"
    plt.rcParams.update({
        "figure.dpi": 110, "figure.facecolor": "white", "axes.facecolor": "white",
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.edgecolor": REJILLA, "grid.color": REJILLA, "axes.axisbelow": True,
        "axes.titlelocation": "left", "axes.titleweight": "bold",
        "axes.titlesize": 13.5, "axes.titlepad": 14, "axes.titlecolor": TINTA,
        "text.color": TINTA, "axes.labelcolor": TINTA_SUAVE,
        "xtick.color": TINTA_SUAVE, "ytick.color": TINTA_SUAVE,
        "xtick.major.size": 0, "ytick.major.size": 0,
    })


def redondear(ax, barras, horizontal=False, radio=4):
    """Redondea el extremo de cada barra y deja recta la base.

    Llámala al final: el radio va en píxeles y depende de los límites de los ejes.
    """
    ax.set_xlim(ax.get_xlim())
    ax.set_ylim(ax.get_ylim())
    a_pixeles, a_datos = ax.transData, ax.transData.inverted()
    for barra in barras:
        (x0, y0), (x1, y1) = a_pixeles.transform(barra.get_bbox())
        largo, ancho = (x1 - x0, y1 - y0) if horizontal else (y1 - y0, x1 - x0)
        r = min(radio, largo, ancho / 2)
        if r <= 0:
            continue
        # Se dibuja en vertical (a lo ancho, a lo largo) y se gira si hace falta.
        puntos = [(0, 0), (0, largo - r), (0, largo), (r, largo), (ancho - r, largo),
                  (ancho, largo), (ancho, largo - r), (ancho, 0), (0, 0)]
        puntos = [(x0 + b, y0 + a) if horizontal else (x0 + a, y0 + b) for a, b in puntos]
        pasos = [Trazo.MOVETO, Trazo.LINETO, Trazo.CURVE3, Trazo.CURVE3, Trazo.LINETO,
                 Trazo.CURVE3, Trazo.CURVE3, Trazo.LINETO, Trazo.CLOSEPOLY]
        ax.add_patch(PathPatch(Trazo(a_datos.transform(puntos), pasos),
                               facecolor=barra.get_facecolor(), linewidth=0))
        barra.set_visible(False)