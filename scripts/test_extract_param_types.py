"""Test the improved extract_param_types function with magicgui."""

import sys
sys.path.insert(0, r'C:\Users\timmo\ndev-kit\ndev-workflows\src')

from magicgui import magic_factory
import numpy as np

from ndev_workflows._types import extract_param_types, classify_param_type


# Test with napari types (string annotations)
@magic_factory
def napari_func(
    image: "napari.types.ImageData",
    labels: "napari.layers.Labels",
    sigma: float = 2.0,
) -> "napari.types.LabelsData":
    return np.ones((10, 10), dtype=np.uint8)


# Test with regular types
@magic_factory
def regular_func(
    array: np.ndarray,
    threshold: float = 0.5,
) -> np.ndarray:
    return array


print("=" * 80)
print("TEST 1: napari_func (with napari type strings)")
print("=" * 80)

param_names = ['image', 'labels', 'sigma']

# Add debugging
print(f"\nDEBUGGING extract_param_types:")
print(f"  hasattr '_is_magic_factory': {hasattr(napari_func, '_is_magic_factory')}")
if hasattr(napari_func, '_is_magic_factory'):
    print(f"  napari_func._is_magic_factory: {napari_func._is_magic_factory}")
print(f"  type(napari_func).__name__: {type(napari_func).__name__}")

try:
    result = extract_param_types(napari_func, param_names)
    print(f"\nSUCCESS")
except Exception as e:
    print(f"\nERROR: {e}")
    import traceback
    traceback.print_exc()
    result = {}

print(f"\nInput function: {napari_func}")
print(f"Parameter names: {param_names}")
print(f"\nExtracted types:")
for name, type_str in result.items():
    print(f"  {name}: {type_str}")

# Verify against raw function
print(f"\nRaw function annotation (for comparison):")
raw_func = napari_func.keywords['function']
import inspect
sig = inspect.signature(raw_func)
for name in param_names:
    if name in sig.parameters:
        print(f"  {name}: {sig.parameters[name].annotation}")

# Test widget creation and signature
print(f"\nWidget signature (magicgui resolved):")
try:
    widget = napari_func()
    for name in param_names:
        if name in widget.__signature__.parameters:
            param = widget.__signature__.parameters[name]
            print(f"  {name}: {param.annotation}")
except Exception as e:
    print(f"  Error creating widget: {e}")


print("\n" + "=" * 80)
print("TEST 2: regular_func (with numpy types)")
print("=" * 80)

param_names = ['array', 'threshold']
result = extract_param_types(regular_func, param_names)

print(f"\nInput function: {regular_func}")
print(f"Parameter names: {param_names}")
print(f"\nExtracted types:")
for name, type_str in result.items():
    print(f"  {name}: {type_str}")


print("\n" + "=" * 80)
print("TEST 3: Type classification tests")
print("=" * 80)

test_cases = [
    "napari.types.ImageData",
    "napari.layers.Image",
    "napari.layers.Labels",
    "napari.types.LabelsData",
    "numpy.ndarray",
    "float",
    "str",
]

for type_str in test_cases:
    result = classify_param_type(type_str)
    print(f"  {type_str:35s} -> {result}")
