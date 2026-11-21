"""Debug script to test Assistant widget recording.

FIXED: Assistant now uses the global WorkflowManager hook.
This script verifies that widgets launched from Assistant
are properly recorded to the workflow.
"""

import numpy as np
from ndev_workflows import WorkflowManager

# Create test data
sample_image = np.random.random((100, 100))

# IMPORTANT: Install WorkflowManager BEFORE opening Assistant
# This sets up the global hook that intercepts ALL widgets
manager = WorkflowManager.install(viewer)
print("[Setup] WorkflowManager installed with global hooks")

# Add the sample image
input_layer = viewer.add_image(sample_image, name="input_image")

# Register it as a root task
manager.workflow.set("input_image", sample_image)

print("=" * 60)
print("TEST: Assistant Widget Recording (FIXED)")
print("=" * 60)
print("\nInitial workflow state:")
print(f"  Tasks: {list(manager.workflow._tasks.keys())}")
print(f"  Roots: {manager.workflow.roots()}")

print("\n" + "=" * 60)
print("THE FIX")
print("=" * 60)
print("\nAssistant._launch_operation() now:")
print("  1. Creates widget (MagicFactory or magicgui)")
print("  2. Calls add_dock_widget() WITHOUT connecting")
print("  3. Global hook intercepts and connects automatically")
print("\nAssistant.__init__() now:")
print("  - Calls WorkflowManager.install() FIRST")
print("  - Ensures hooks are ready before any operations")

print("\n" + "=" * 60)
print("TEST INSTRUCTIONS")
print("=" * 60)
print("\n1. Open Assistant widget:")
print("   Plugins > ndev-workflows > Assistant")

print("\n2. Launch a widget from Assistant:")
print("   - Find 'Gaussian filter' in categories")
print("   - Click button")
print("   - You should see: [WorkflowManager] Connected ... to workflow recording")

print("\n3. Execute the widget:")
print("   - Select 'input_image' layer")
print("   - Set sigma=2.0")
print("   - Click 'Run' or 'Apply'")

print("\n4. Check the workflow:")
print("   Run in console:")
print("   >>> print('Tasks:', list(manager.workflow._tasks.keys()))")
print("   >>> print('Roots:', manager.workflow.roots())")
print("   >>> print('Leaves:', manager.workflow.leaves())")

print("\n5. Verify in Inspector:")
print("   - Open: Plugins > ndev-workflows > Workflow Inspector")
print("   - Enable 'Watch Live'")
print("   - Should show: input_image → gaussian blur")

print("\n" + "=" * 60)
print("EXPECTED OUTPUT")
print("=" * 60)
print("\nIn console, you should see:")
print("  [WorkflowManager] Connected Gaussian filter to workflow recording")
print("  [WorkflowManager] Widget called: <FunctionGui>")
print("  [WorkflowManager] Result type: <class 'tuple'>")
print("  [WorkflowManager] Params: {'img_layer': <Image>, 'sigma': 2.0, ...}")
print("  [WorkflowManager] Output name: input_image_gaussian_σ=2.0")
print("  Recorded workflow step: input_image_gaussian_σ=2.0")

print("\n" + "=" * 60)
print("TROUBLESHOOTING")
print("=" * 60)
print("\nIf it STILL doesn't work:")
print("  1. Check: Did WorkflowManager.install() run before opening Assistant?")
print("  2. Check: Do you see 'Connected ... to workflow recording' message?")
print("  3. Check: Does the widget have a .called attribute?")
print("     >>> dock_widgets = viewer.window._dock_widgets")
print("     >>> for name, w in dock_widgets.items():")
print("     >>>     print(f'{name}: {hasattr(w.widget, \"called\")}')")
print("\nIf widget has .called but still not recording:")
print("  - The signal might not be emitting")
print("  - Check if result is None (some widgets don't return properly)")
print("=" * 60)


