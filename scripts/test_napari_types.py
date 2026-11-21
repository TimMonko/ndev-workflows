"""
Test how magicgui handles napari type annotations (as strings).
This is critical for understanding what types we'll see in real workflows.
"""

import inspect
from pprint import pprint

from magicgui import magic_factory
import numpy as np

# Create a test function with string annotations (common in napari)
@magic_factory
def napari_widget(
    image: "napari.types.ImageData",
    labels: "napari.layers.Labels",  
    sigma: float = 2.0,
) -> "napari.types.LabelsData":
    """Widget with napari string annotations."""
    return np.ones((10, 10), dtype=np.uint8)


print("=" * 80)
print("TESTING STRING ANNOTATIONS (napari patterns)")
print("=" * 80)

# Try creating widget without napari installed
# magicgui should handle this gracefully
try:
    widget = napari_widget()
    print("\n✅ Widget created successfully (napari not required for creation)")
    print(f"   Type: {type(widget)}")
    print(f"   Widget: {widget}")
    
    print("\n📝 Widget signature:")
    sig = widget.__signature__
    print(f"   {sig}")
    print(f"   Type: {type(sig)}")
    
    print("\n🔍 Parameter annotations:")
    for param_name, param in sig.parameters.items():
        print(f"   {param_name}:")
        print(f"      annotation: {param.annotation}")
        print(f"      type: {type(param.annotation)}")
        
        # Try to get the underlying type (strip Annotated)
        import typing
        if hasattr(typing, 'get_origin'):
            origin = typing.get_origin(param.annotation)
            print(f"      origin: {origin}")
            if origin is typing.Annotated:
                args = typing.get_args(param.annotation)
                print(f"      base type: {args[0] if args else None}")
                print(f"      metadata: {args[1:] if len(args) > 1 else None}")
    
    print("\n🎯 Return annotation:")
    print(f"   {sig.return_annotation}")
    print(f"   Type: {type(sig.return_annotation)}")
    
except Exception as e:
    print(f"\n❌ Error creating widget: {e}")
    print(f"   Type: {type(e).__name__}")
    import traceback
    traceback.print_exc()
    
print("\n" + "=" * 80)
print("TESTING WITHOUT WIDGET CREATION (lazy inspection)")
print("=" * 80)

print("\n1. MagicFactory keywords:")
pprint(napari_widget.keywords)

print("\n2. Original function:")
func = napari_widget.keywords['function']
print(f"   {func}")
print(f"   Type: {type(func)}")

print("\n3. Raw function signature:")
sig = inspect.signature(func)
print(f"   {sig}")
for param_name, param in sig.parameters.items():
    print(f"   {param_name}: {param.annotation}")
