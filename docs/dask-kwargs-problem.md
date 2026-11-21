# The Dask + MagicFactory Incompatibility Problem

## The Core Issue

We've discovered a fundamental architectural tension between two requirements:

1. **Dask's task resolution** only works with positional arguments in tuples
2. **MagicFactory functions** require keyword arguments (how magicgui works)

## Why This Matters

### napari-workflows Approach (Works with Dask)

```python
# Simple functions with positional args
def gaussian(image, sigma):
    return filters.gaussian(image, sigma)

# Stored as tuple with positional args
workflow._tasks = {
    'blurred': (gaussian, 'input', 2.0)  # ✅ Dask resolves 'input' from tasks
}
```

When dask executes this, it:
1. Sees `'input'` in tuple position 1
2. Looks up `tasks['input']` 
3. Replaces string with actual data
4. Calls `gaussian(input_data, 2.0)`

### ndev-workflows Challenge (MagicFactory)

```python
# MagicFactory function with keyword args
@magic_factory
def gaussian_widget(img_layer: Image, sigma: float = 1.0):
    return filters.gaussian(img_layer.data, sigma)

# Must use partial to handle kwargs
workflow._tasks = {
    'blurred': (partial(gaussian_widget, img_layer='input', sigma=2.0),)
}
```

**The problem:** Dask NEVER looks inside `partial.keywords` to resolve strings!

When dask executes:
1. Sees `partial(func, img_layer='input')`
2. Calls the partial directly
3. `img_layer` remains as the string `'input'` ❌
4. Function tries `'input'.data` → AttributeError

## Current Solution: Manual kwarg Resolution

We implement `_resolve_layer_references()` to manually do what dask would do for positional args:

```python
def _resolve_layer_references(self, tasks, viewer):
    """Pre-resolve kwargs before dask sees them."""
    for key, value in func.keywords.items():
        if isinstance(value, str) and value in tasks:
            # Get the actual data from tasks
            resolved_kwargs[key] = tasks[value]  # ✅ Now it's data, not string
        
        elif isinstance(value, str) and value in viewer.layers:
            # Get from viewer
            resolved_kwargs[key] = viewer.layers[value].data
    
    # Create new partial with resolved data
    new_func = partial(func.func, **resolved_kwargs)
```

This works around dask's limitation by:
1. Extracting kwargs from the partial
2. Resolving any string references to actual data
3. Creating a new partial with resolved data
4. Passing that to dask

## Alternative Approaches Considered

### Option 1: Switch to Positional Args (❌ Not Viable)

Convert MagicFactory functions to positional-only:

```python
# Would need to do this somehow
tasks = {
    'blurred': (gaussian_widget, input_data, 2.0)
}
```

**Problems:**
- MagicFactory generates functions with keyword parameters
- Can't change magicgui's internal behavior
- Would break all existing napari plugins using magicgui

### Option 2: Custom Dask Executor (⚠️ Complex)

Write our own dask-compatible executor that understands `partial`:

```python
def custom_get(tasks, key):
    """Dask-compatible executor that resolves partial kwargs."""
    # Would need to reimplement dask's entire resolution logic
    # Plus add kwarg resolution
```

**Problems:**
- Very complex - need to reimplement dask's graph traversal
- Maintenance burden - must keep up with dask changes
- Loses dask's parallelization features

### Option 3: Don't Use Dask (⚠️ Major Rewrite)

Build our own task graph execution:

```python
def execute_workflow(tasks, key):
    """Custom recursive executor."""
    # Manually traverse dependency graph
    # Handle kwargs properly
```

**Problems:**
- Loses dask's benefits (parallelization, caching, etc.)
- Must reimplement complex graph algorithms
- napari-workflows compatibility lost

### Option 4: Pre-resolve Everything (✅ Current Approach)

Resolve kwargs before passing to dask:

**Advantages:**
- Works with existing dask
- Maintains parallelization capabilities
- Relatively simple implementation
- Can handle both viewer layers and pre-set data

**Disadvantages:**
- Extra resolution pass
- String references to computed tasks in kwargs won't work:
  ```python
  # This won't work:
  tasks = {
      'a': (func1, 'input'),
      'b': (partial(func2, dep='a'))  # 'a' is computed, can't resolve yet
  }
  ```

## Current Limitations

1. **Computed task references in kwargs don't resolve**
   - If a kwarg value is a string referencing another computed task, dask won't resolve it
   - Workaround: Put computed task dependencies in positional args

2. **Layer object vs data confusion**
   - Functions expecting `napari.types.Image` (Layer object) but we only have data
   - Current workaround: Pass data anyway, may break some functions

3. **Multiple resolution passes**
   - Each time `workflow.get()` is called with a viewer, we re-resolve
   - Could cache resolved tasks, but viewer state changes

## Recommended Path Forward

**Stick with Option 4** (current approach) but with improvements:

1. **Document the limitation** clearly for users:
   ```python
   # ✅ WORKS: Raw data reference
   workflow.set('input', raw_data)
   workflow.set('blurred', partial(gaussian, image='input'))
   
   # ❌ DOESN'T WORK: Computed task reference in kwarg
   workflow.set('a', partial(func1, image='input'))
   workflow.set('b', partial(func2, source='a'))  # 'a' won't resolve!
   
   # ✅ WORKAROUND: Use positional args for computed deps
   workflow.set('b', func2, 'a')  # Works!
   ```

2. **Detect and warn** when computed task references appear in kwargs:
   ```python
   if is_computed_task:
       warnings.warn(
           f"Parameter '{key}' references computed task '{value}'. "
           "This may not resolve correctly in kwargs. "
           "Consider using positional args instead."
       )
   ```

3. **Improve Layer object handling**:
   - When function expects Layer but we have data, wrap in a temporary Layer
   - Cache layer wrappers to avoid recreation

4. **Better documentation** about the dask limitation and why we do this differently from napari-workflows

## Conclusion

This is an architectural trade-off:
- **napari-workflows**: Simple, dask-native, but limited to positional args (no modern magicgui support)
- **ndev-workflows**: Complex resolution, but supports modern napari plugins with magicgui

The current approach is the pragmatic choice - we accept the complexity to gain MagicFactory compatibility.
