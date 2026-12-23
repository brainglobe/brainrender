from pathlib import Path

from myterial import orange
from rich import print

from brainrender import Scene, settings
from brainrender.atlas_specific import GeneExpressionAPI

print(f"[{orange}]Running example: {Path(__file__).name}")

settings.SHOW_AXES = False

scene = Scene(inset=False)

gene = "Gpr161"
geapi = GeneExpressionAPI()
expids = geapi.get_gene_experiments(gene)
if not expids:
    raise ValueError(f"No experiments found for gene {gene}")
data = geapi.get_gene_data(gene, expids[1])

gene_actor = geapi.griddata_to_volume(data, min_quantile=99, cmap="inferno")
scene.add(gene_actor)

ca1 = scene.add_brain_region("CA1", alpha=0.2, color="skyblue")
ca3 = scene.add_brain_region("CA3", alpha=0.5, color="salmon")


scene.add_silhouette(gene_actor)

scene.render(zoom=1.6)
