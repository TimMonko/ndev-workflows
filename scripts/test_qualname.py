"""Test using __qualname__ vs __name__."""

from magicgui import magic_factory
import numpy as np
import typing


@magic_factory
def test_func(
    labels: "napari.layers.Labels",
) -> "napari.types.LabelsData":
    return np.ones((10, 10), dtype=np.uint8)


widget = test_func()
param = widget.__signature__.parameters['labels']
annotation = param.annotation

# Unwrap Annotated
args = typing.get_args(annotation)
base_type = args[0]

print(f"base_type: {base_type}")
print(f"type: {type(base_type)}")
print(f"__module__: {base_type.__module__}")
print(f"__name__: {base_type.__name__}")
print(f"__qualname__: {base_type.__qualname__}")

print(f"\nUsing __module__ + __name__: {base_type.__module__}.{base_type.__name__}")
print(f"Using __module__ + __qualname__: {base_type.__module__}.{base_type.__qualname__}")

# Check what we want
print(f"\nWant to match: 'napari.layers.Labels'")
print(f"Built __name__ contains 'napari.layers.Labels': {'napari.layers.Labels' in (base_type.__module__ + '.' + base_type.__name__)}")
print(f"Built __qualname__ contains 'napari.layers.Labels': {'napari.layers.Labels' in (base_type.__module__ + '.' + base_type.__qualname__)}")

# Alternative: use first two module parts + qualname
module_parts = base_type.__module__.split('.')
short_module = '.'.join(module_parts[:2])  # napari.layers
print(f"\nShort module: {short_module}.{base_type.__qualname__}")
