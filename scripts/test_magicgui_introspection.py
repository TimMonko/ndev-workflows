"""Test script to understand MagicFactory and FunctionGui structure.

This explores how to properly extract function signatures from magicgui widgets
for use in workflow type detection.
"""

import inspect
from functools import partial
from pprint import pprint

import numpy as np
from magicgui import magic_factory


# Create a test function - use numpy to avoid napari import issues
@magic_factory
def test_widget(
    image: np.ndarray,
    threshold: float = 0.5,
    label: str = "test",
) -> np.ndarray:
    """Test function with image types."""
    return (image > threshold).astype(np.uint8)


print("=" * 80)
print("EXPLORING MAGICFACTORY STRUCTURE")
print("=" * 80)

print("\n1. MagicFactory instance (the decorator result):")
print(f"   Type: {type(test_widget)}")
print(f"   test_widget: {test_widget}")
print(f"   Is partial?: {isinstance(test_widget, partial)}")

print("\n2. MagicFactory attributes:")
for attr in dir(test_widget):
    if not attr.startswith('_'):
        print(f"   {attr}: {getattr(test_widget, attr, '...')}")

print("\n3. MagicFactory keywords (partial.keywords):")
pprint(test_widget.keywords, indent=4)

print("\n4. Creating a FunctionGui instance:")
widget = test_widget()
print(f"   Type: {type(widget)}")
print(f"   widget: {widget}")

print("\n5. FunctionGui public attributes:")
interesting_attrs = []
for attr in dir(widget):
    if not attr.startswith('_') or attr in ['__signature__', '__call__', '__annotations__']:
        interesting_attrs.append(attr)
        
for attr in interesting_attrs[:20]:  # First 20
    try:
        val = getattr(widget, attr)
        print(f"   {attr}: {val!r}")
    except Exception as e:
        print(f"   {attr}: <error: {e}>")

print("\n6. FunctionGui private/magic attributes:")
magic_attrs = ['_function', '_param_options', '_call_button', '_bound_instances']
for attr in magic_attrs:
    if hasattr(widget, attr):
        try:
            val = getattr(widget, attr)
            print(f"   {attr}: {val!r}")
        except Exception as e:
            print(f"   {attr}: <error: {e}>")

print("\n7. Trying to get the underlying function:")
if hasattr(widget, '_function'):
    func = widget._function
    print(f"   widget._function: {func}")
    print(f"   Type: {type(func)}")
    print(f"   Signature: {inspect.signature(func)}")

if hasattr(widget, 'function'):
    func = widget.function
    print(f"   widget.function: {func}")
    print(f"   Type: {type(func)}")

print("\n8. Trying to get the signature:")
if hasattr(widget, '__signature__'):
    sig = widget.__signature__
    print(f"   widget.__signature__: {sig}")
    print(f"   Type: {type(sig)}")
    print(f"   Parameters: {list(sig.parameters.keys())}")
    for param_name, param in sig.parameters.items():
        print(f"      {param_name}: annotation={param.annotation}, default={param.default}")

if hasattr(widget, 'signature'):
    sig = widget.signature
    print(f"   widget.signature: {sig}")
    print(f"   Type: {type(sig)}")

print("\n9. Checking MagicSignature (from magicgui.signature):")
try:
    from magicgui.signature import magic_signature
    if hasattr(widget, '_function'):
        magic_sig = magic_signature(widget._function)
        print(f"   magic_signature(widget._function): {magic_sig}")
        print(f"   Type: {type(magic_sig)}")
        print(f"   Parameters:")
        for param_name, param in magic_sig.parameters.items():
            print(f"      {param_name}: annotation={param.annotation}, default={param.default}")
except Exception as e:
    print(f"   Error: {e}")

print("\n10. Exploring widget parameters (the actual widgets for each param):")
if hasattr(widget, '__iter__'):
    try:
        for child_widget in widget:
            print(f"   {child_widget.name}: {type(child_widget).__name__}")
            if hasattr(child_widget, 'annotation'):
                print(f"      annotation: {child_widget.annotation}")
    except Exception as e:
        print(f"   Error iterating: {e}")

print("\n" + "=" * 80)
print("CONCLUSIONS")
print("=" * 80)
print("""
The correct way to extract function info from magicgui widgets:

1. MagicFactory.keywords['function'] -> original function
2. widget = factory() -> FunctionGui instance  
3. widget._function or widget.function -> underlying function
4. widget.__signature__ -> MagicSignature with resolved types
5. MagicSignature parameters have proper annotations

Key insight: magicgui has already resolved all type hints through
its type resolution system. We should use those annotations directly
instead of re-inspecting the raw function.
""")
