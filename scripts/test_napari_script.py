import napari
import numpy as np
from skimage.filters import gaussian

from ndev_workflows._manager import WorkflowManager

viewer = napari.Viewer()

sample_image = np.random.random((512, 512))
layer_in = viewer.add_image(sample_image, name="input_image")

blurred = gaussian(sample_image, sigma=2.0)
layer_out = viewer.add_image(blurred, name="blurred_image")