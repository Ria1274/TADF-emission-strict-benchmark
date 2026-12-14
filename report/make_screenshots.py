"""Renders selected executed notebook cells (heading, code, printed output) in JupyterLab style and saves
PNG screenshots for the report. Uses nbconvert's 'lab' template and a headless Chrome/Edge."""
import copy, subprocess, shutil
from pathlib import Path
import nbformat
from nbconvert import HTMLExporter
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report" / "figures" / "screens"
OUT.mkdir(parents=True, exist_ok=True)
CELLS = {  # name: (notebook, [code cell indices])
    "nb00_download": ("00_data_preparation/00_data_preparation.ipynb", [5]),
    "nb00_counts": ("00_data_preparation/00_data_preparation.ipynb", [62]),
    "exp0_E": ("experiment_0/experiment_0_median_baseline.ipynb", [20]),
    "exp1_H": ("experiment_1/experiment_1_ridge_rdkit_fingerprint.ipynb", [5]),
    "exp1_E": ("experiment_1/experiment_1_ridge_rdkit_fingerprint.ipynb", [20]),
    "exp2i_E": ("experiment_2/experiment_2i_ridge_generic_descriptors.ipynb", [17]),
    "exp2ii_E": ("experiment_2/experiment_2ii_ridge_morgan.ipynb", [17]),
    "exp3i_E": ("experiment_3/experiment_3i_ridge_physics_descriptors.ipynb", [17]),
    "exp3ii_E": ("experiment_3/experiment_3ii_ridge_all_descriptors.ipynb", [17]),
    "exp4i_E": ("experiment_4/experiment_4i_forest_generic_descriptors.ipynb", [17]),
    "exp4ii_E": ("experiment_4/experiment_4ii_forest_morgan.ipynb", [17]),
    "exp4iii_E": ("experiment_4/experiment_4iii_forest_physics_descriptors.ipynb", [17]),
    "exp5_rounds": ("experiment_5/experiment_5_prediction_intervals.ipynb", [8]),
    "exp6_pick": ("experiment_6/experiment_6_explaining_predictions.ipynb", [6]),
}
BROWSER = next(p for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                           r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", shutil.which("chrome")] if p and Path(p).exists())


def mini(nb, idxs):
    out = nbformat.v4.new_notebook(metadata=nb.metadata)
    for i in idxs:
        if i > 0 and nb.cells[i - 1].cell_type == "markdown" and nb.cells[i - 1].source.lstrip().startswith("#"):
            out.cells.append(copy.deepcopy(nb.cells[i - 1]))
        c = copy.deepcopy(nb.cells[i])
        c.outputs = [o for o in c.outputs if o.output_type == "stream" or
                     (o.output_type in ("execute_result", "display_data") and "text/html" in o.get("data", {}))]
        for o in c.outputs:
            if "data" in o:
                o["data"] = {k: v for k, v in o["data"].items() if k == "text/html"}
        out.cells.append(c)
    return out


def trim(path):
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).getbbox()
    if box:
        l, t, r, b = box
        im = im.crop((max(l - 20, 0), max(t - 20, 0), min(r + 20, im.width), min(b + 20, im.height)))
    im.save(path)


def main():
    ex = HTMLExporter(template_name="lab")
    for name, (nbp, idxs) in CELLS.items():
        nb = nbformat.read(ROOT / nbp, as_version=4)
        html, _ = ex.from_notebook_node(mini(nb, idxs))
        html = html.replace("</head>", "<style>body{background:#fff} .jp-Notebook{padding:8px 24px}</style></head>")
        hp = OUT / f"{name}.html"
        hp.write_text(html, encoding="utf-8")
        png = OUT / f"{name}.png"
        subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--screenshot={png}", "--window-size=1150,1400", hp.as_uri()],
                       check=True, capture_output=True, timeout=120)
        trim(png)
        hp.unlink()
        print(name, Image.open(png).size)


if __name__ == "__main__":
    main()
