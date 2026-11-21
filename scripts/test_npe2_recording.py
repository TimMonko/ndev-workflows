"""Test script for npe2 widget recording.

Drop this onto napari or run with:
    python scripts/test_npe2_recording.py

This tests whether npe2 widgets (like napari-skimage) automatically record
steps into the workflow when opened from napari menus vs the Assistant.
"""

import numpy as np
from ndev_workflows._manager import WorkflowManager
import napari

viewer = napari.Viewer()

# Create test data
sample_image = np.random.random((100, 100))

# Install the workflow manager
manager = WorkflowManager.install(viewer)

# Add the sample image
input_layer = viewer.add_image(sample_image, name="input_image")

# Register it as a root task
manager.workflow.set("input_image", sample_image)

print("=" * 60)
print("TEST: npe2 Widget Recording")
print("=" * 60)
print("\nSetup complete:")
print(f"  - Input layer: {input_layer.name}")
print(f"  - Workflow roots: {manager.workflow.roots()}")
print(f"  - Workflow tasks: {list(manager.workflow._tasks.keys())}")

print("\n" + "=" * 60)
print("EXPERIMENT 1: Widget from napari menu")
print("=" * 60)
print("\nInstructions:")
print("  1. Open Plugins > napari-skimage > Gaussian filter")
print("  2. Apply filter to 'input_image'")
print("  3. Run this in napari console:")
print("     manager.workflow._tasks")
print("\nExpected result:")
print("  ❌ New task NOT recorded (no connection to record_step)")

print("\n" + "=" * 60)
print("EXPERIMENT 2: Widget from Assistant")
print("=" * 60)
print("\nInstructions:")
print("  1. Open Plugins > ndev-workflows > Assistant")
print("  2. Find 'Gaussian filter' in categories")
print("  3. Click button to launch widget")
print("  4. Apply filter to 'input_image'")
print("  5. Check manager.workflow._tasks again")
print("\nExpected result:")
print("  ✅ New task IS recorded (Assistant connects widget.called)")

print("\n" + "=" * 60)
print("CONCLUSION")
print("=" * 60)
print("\nFor MVP:")
print("  - Document that users should launch widgets via Assistant")
print("  - OR add global widget hook (post-MVP feature)")
print("\nWorkflow Inspector will only show steps launched via Assistant.")
print("=" * 60)
