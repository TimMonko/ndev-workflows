import sys
from unittest.mock import MagicMock
from qtpy.QtWidgets import QApplication
from ndev_workflows.widgets._workflow_inspector import WorkflowInspector
from ndev_workflows._manager import WorkflowManager

app = QApplication(sys.argv)

# Mock Viewer
mock_viewer = MagicMock()

# Initialize Manager first (simulate Assistant usage)
manager = WorkflowManager.install(mock_viewer)
# Stop worker to avoid hanging
manager.stop()

manager.workflow.set("test_step", lambda x: x, "input")

# Initialize Inspector
inspector = WorkflowInspector(mock_viewer)
inspector._use_live_mode = True # Simulate toggle

# Check _get_manager
retrieved_manager = inspector._get_manager()
print(f"Manager retrieved: {retrieved_manager}")
print(f"Manager matches: {retrieved_manager is manager}")

# Check _get_workflow
workflow = inspector._get_workflow()
print(f"Workflow retrieved: {workflow}")
if workflow:
    print(f"Workflow has tasks: {len(workflow._tasks) > 0}")
    print(f"Tasks: {list(workflow._tasks.keys())}")

    if "test_step" in workflow._tasks:
        print("SUCCESS: Inspector connected to live workflow")
    else:
        print("FAILURE: Inspector failed to see live workflow")
else:
    print("FAILURE: Workflow is None")