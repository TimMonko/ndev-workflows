"""Test how to detect if something is a MagicFactory."""

from functools import partial
from magicgui import magic_factory
import numpy as np


@magic_factory
def test_func(x: np.ndarray, y: float = 1.0) -> np.ndarray:
    return x * y


print("Testing MagicFactory detection:")
print(f"  type(test_func): {type(test_func)}")
print(f"  type(test_func).__name__: {type(test_func).__name__}")
print(f"  isinstance(test_func, partial): {isinstance(test_func, partial)}")
print(f"  hasattr '_is_magic_factory': {hasattr(test_func, '_is_magic_factory')}")
print(f"  hasattr 'func': {hasattr(test_func, 'func')}")
print(f"  hasattr 'keywords': {hasattr(test_func, 'keywords')}")

if hasattr(test_func, 'func'):
    print(f"\n  test_func.func: {test_func.func}")
    print(f"  test_func.func.__name__: {test_func.func.__name__}")
    
if hasattr(test_func, 'keywords'):
    print(f"\n  'function' in keywords: {'function' in test_func.keywords}")

# Test reliable detection
print("\n\nReliable detection methods:")
print(f"1. Type name check: {type(test_func).__name__ == 'MagicFactory'}")
print(f"2. Type module check: {type(test_func).__module__ == 'magicgui.type_map._magicgui'}")
print(f"3. Check func is FunctionGui: {test_func.func.__name__ == 'FunctionGui'}")
