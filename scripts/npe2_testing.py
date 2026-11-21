import napari
import npe2

viewer = napari.Viewer()

pm = npe2.PluginManager.instance()

print(pm._manifests.items())
