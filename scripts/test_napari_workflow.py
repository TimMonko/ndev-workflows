"""Drag and Drop ndev-workflows Demo
=====================================

This example demonstrates the ndev-workflows package integration with napari.

To use this example, open napari and drag this file into the viewer.

The script will:
1. Install WorkflowManager for the viewer
2. Add sample data
3. Record a workflow step
4. Display workflow information

After running, open 'Workflow Inspector' widget and enable 'Watch Live'
to see the workflow graph.

.. tags:: interactivity, workflows
"""

import napari
import numpy as np
from skimage.filters import gaussian

from ndev_workflows._manager import WorkflowManager

viewer = napari.Viewer()
# Install workflow manager (singleton pattern - one per viewer)
# The 'viewer' variable is automatically provided by napari when dropped
manager = WorkflowManager.install(viewer)
print(f"WorkflowManager installed: {manager}")

# Add sample image
sample_image = np.random.random((512, 512))
layer_in = viewer.add_image(sample_image, name="input_image")

# Register the input data in the workflow (roots need to be set as data tasks)
manager.workflow.set("input_image", sample_image)

# Manually record a processing step (simulating what Assistant does)
print("\nRecording gaussian blur step...")
blurred = gaussian(sample_image, sigma=2.0)
layer_out = viewer.add_image(blurred, name="blurred_image")

# Record the step in the workflow
manager.record_step(
    gaussian,
    {"image": layer_in, "sigma": 2.0},
    "blurred_image"
)

# Add another step for demonstration
blurred_more = gaussian(blurred, sigma=1.0)
layer_out_more = viewer.add_image(blurred_more, name="blurred_image_more")
manager.record_step(
    gaussian,
    {"image": layer_out, "sigma": 1.0},
    "blurred_image_more"
)

# Inspect the workflow
print("\nWorkflow after recording:")
print(f"  Tasks: {list(manager.workflow._tasks.keys())}")
print(f"  Roots: {manager.workflow.roots()}")
print(f"  Leaves: {manager.workflow.leaves()}")

print("\nWorkflow manager is active!")
print("Open 'Workflow Inspector' widget and enable 'Watch Live' to see the workflow.")
print("\nTip: Open the Assistant widget to record more steps interactively.")
