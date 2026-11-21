"""Debug parameter type extraction."""

import sys
sys.path.insert(0, r'C:\Users\timmo\ndev-kit\ndev-workflows\src')

import numpy as np
from magicgui import magic_factory
from ndev_workflows._types import extract_type_strings


@magic_factory
def gaussian_blur(
    image: "napari.types.ImageData",
    sigma: float = 2.0,
) -> "napari.types.ImageData":
    """Apply Gaussian blur."""
    return image


# Test extraction
param_names = ['image', 'sigma']
result = extract_type_strings(gaussian_blur, param_names, include_return=True)

print("Parameter names:", param_names)
print("Extracted types:")
for name, type_str in result.items():
    print(f"  {name}: {type_str}")

# Now test with the unwrapped function
widget = gaussian_blur()
func = widget.function
print(f"\nUnwrapped function: {func}")
print(f"Has _ndev_parent_factory: {hasattr(func, '_ndev_parent_factory')}")

# Try extracting from unwrapped function
result2 = extract_type_strings(func, param_names, include_return=True)
print("\nExtracted from unwrapped function:")
for name, type_str in result2.items():
    print(f"  {name}: {type_str}")
