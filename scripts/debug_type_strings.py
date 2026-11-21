"""Debug what type strings we're building from magicgui annotations."""

from magicgui import magic_factory
import numpy as np
import typing


@magic_factory
def test_func(
    image: "napari.types.ImageData",
    labels: "napari.layers.Labels",
    sigma: float = 2.0,
) -> "napari.types.LabelsData":
    return np.ones((10, 10), dtype=np.uint8)


# Create widget
widget = test_func()

print("Exploring resolved types:")
for param_name, param in widget.__signature__.parameters.items():
    annotation = param.annotation
    print(f"\n{param_name}:")
    print(f"  annotation: {annotation}")
    print(f"  type: {type(annotation)}")
    
    # Unwrap Annotated
    if typing.get_origin(annotation) is typing.Annotated:
        args = typing.get_args(annotation)
        base_type = args[0]
        print(f"  base_type: {base_type}")
        print(f"  base_type type: {type(base_type)}")
        
        # Try to build type string
        if hasattr(base_type, '__module__') and hasattr(base_type, '__name__'):
            type_str = f"{base_type.__module__}.{base_type.__name__}"
            print(f"  type_str: {type_str}")
            
            # Test classification
            from ndev_workflows._types import classify_param_type
            result = classify_param_type(type_str)
            print(f"  classified as: {result}")
