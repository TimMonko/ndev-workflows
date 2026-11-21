"""Test saving workflow with full type annotations."""

import sys
sys.path.insert(0, r'C:\Users\timmo\ndev-kit\ndev-workflows\src')

import numpy as np
from magicgui import magic_factory
from ndev_workflows import Workflow
from ndev_workflows._io import save_workflow


# Create test functions
@magic_factory
def load_image(
    path: str,
) -> "napari.types.ImageData":
    """Load an image from file."""
    return np.random.rand(10, 10)


@magic_factory
def gaussian_blur(
    image: "napari.types.ImageData",
    sigma: float = 2.0,
) -> "napari.types.ImageData":
    """Apply Gaussian blur."""
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(image, sigma)


@magic_factory
def threshold(
    image: "napari.types.ImageData",
    labels_layer: "napari.layers.Labels",
    threshold: float = 0.5,
) -> "napari.types.LabelsData":
    """Threshold image to create labels."""
    return (image > threshold).astype(np.uint8)


# Create workflow
workflow = Workflow()
workflow.set("raw", load_image, "path/to/image.tif")
workflow.set("blurred", gaussian_blur, "raw", sigma=1.5)
workflow.set("labels", threshold, "blurred", "existing_labels", threshold=0.3)

# Save to YAML
output_path = "test_full_types.yaml"
save_workflow(
    output_path,
    workflow,
    name="Test Workflow with Full Types",
    description="Demonstrates full type annotations in YAML"
)

print(f"Workflow saved to {output_path}")
print("\nYAML contents:")
print("=" * 80)
with open(output_path, encoding='utf-8') as f:
    print(f.read())
