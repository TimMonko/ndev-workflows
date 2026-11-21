# Session Progress Summary - MagicFactory Integration

**Date:** 2026-01-08  
**Focus:** Integrating MagicFactory support into ndev-workflows and fixing layer resolution

---

## What We Accomplished

### 1. MagicFactory Callable Extraction ✅

**Problem:** YAML stored MagicFactory instances, but needed the underlying function for execution.

**Solution:** Added extraction logic in `_spec.py`:
```python
callable_type = getattr(func, '_ndev_callable_type', 'callable')
if callable_type == 'magic_factory':
    # Extract function from MagicFactory via widget creation
    real_func = func()._function
```

Also stores `callable_type` in YAML for proper reconstruction.

### 2. Terminology Update: 'function' → 'callable' ✅

**Change:** Renamed YAML field from `function:` to `callable:` for accuracy.

**Backward Compatibility:** Added fallback in loading:
```python
func_path = task_data.get('callable') or task_data.get('function')
```

Files updated:
- `_spec.py` - YAML serialization
- `scripts/workflows/*.yaml` - Example workflows

### 3. Layer Resolution Bug Fixes 🔧

**Multiple issues discovered and fixed:**

#### Issue 1: Not resolving input layers
- **Bug:** Checked if string was in task_names (all task names), skipping valid inputs
- **Fix:** Changed to `isinstance(tasks.get(value), tuple)` to check if it's a computed task specifically

#### Issue 2: Wrong mapping of root dropdowns to inputs
- **Bug:** Used positional index from enumeration, but dropdowns could be in wrong order
- **Fix:** Maintained pure positional mapping (dropdown 0 → input 0) with debug logging

#### Issue 3: Viewer layers overriding pre-set data  
- **Bug:** Resolution logic checked viewer before checking if data already in tasks
- **Fix:** Check `value in tasks` FIRST, only resolve from viewer if not found

#### Issue 4: Variable name collision
- **Bug:** Reassigned `task_value` inside loop, breaking tuple concatenation
- **Fix:** Use separate variable `referenced_task` to avoid collision

### 4. Discovered Fundamental Architecture Issue ⚠️

**The Dask + MagicFactory Incompatibility:**

- **Dask:** Only resolves string references in tuple positions (positional args)
- **MagicFactory:** Requires keyword arguments
- **Our Solution:** Use `partial` with kwargs, but dask doesn't look inside partial.keywords

This means we MUST manually resolve kwargs before dask sees them.

Current resolution strategy:
```python
if isinstance(value, str) and value in tasks:
    referenced_task = tasks[value]
    if not isinstance(referenced_task, tuple):  # Raw data
        resolved_kwargs[key] = referenced_task  # Get actual data
```

---

## Current Code State

### Files Modified

1. **`src/ndev_workflows/_workflow.py`**
   - Lines 266-290: Layer resolution logic with task data priority
   - Added debug logging for resolution decisions
   - Fixed variable naming to avoid `task_value` collision

2. **`src/ndev_workflows/_spec.py`**
   - Lines 50, 96-102: Changed 'function' to 'callable'
   - Lines 142: Added backward compatibility
   - Lines 180-200: MagicFactory extraction logic

3. **`src/ndev_workflows/widgets/_workflow_container.py`**
   - Lines 437-448: Positional root mapping with debug output

4. **`scripts/workflows/skimage-quick.yaml`**
   - Updated to use 'callable:' field

### Debug Output Currently Active

```python
# In _workflow_container.py
print(f'[viewer_workflow] Setting input "{input_name}" = layer "{root_layer.name}" (shape={root_layer.data.shape})')

# In _workflow.py  
print(f'[resolve] param={key}, value={value} -> using pre-set task data')
print(f'[resolve] param={key}, value={value}, needs_layer_object={needs_layer_object}')
```

---

## Known Issues & Limitations

### 1. Computed Task References in kwargs Won't Work

```python
# ❌ BROKEN: 'gaussian_result' is computed, dask won't resolve it in kwargs
workflow.set('gaussian_result', partial(gaussian, image='input'))
workflow.set('threshold', partial(threshold, image='gaussian_result'))

# ✅ WORKS: Use positional args for computed dependencies  
workflow.set('threshold', threshold, 'gaussian_result')
```

**Root cause:** Dask only resolves strings in tuple positions, not in `partial.keywords`.

### 2. Layer Object vs Data Type Confusion

Functions expecting `napari.types.Image` (Layer object) receive numpy array data instead.

**Current workaround:** Pass data anyway (may break some functions).

**Better solution:** Wrap data in temporary Layer when type hints indicate Layer expected.

### 3. Type Hint Detection from Wrapped Functions

When functions are wrapped by decorators, extracting the signature for type hint inspection is complex.

**Current fix:** Check if wrapper is our `_unwrap_layer_data_tuple_wrapper` and extract sig from `func.args[1]`.

---

## Testing Status

### What Works ✅

- Loading workflows with MagicFactory functions
- Extracting callable from MagicFactory
- YAML roundtrip (save/load)
- Setting workflow inputs from viewer dropdowns
- Resolving pre-set task data

### What Needs Testing 🧪

- Multi-step workflows (computed task → computed task)
- Layer object type expectations
- Batch processing with root remapping
- Error handling for missing layers

---

## Next Steps

### Immediate (To Get Working)

1. **Remove debug print statements** once stable
2. **Test multi-step workflows** with the dask limitation
3. **Handle Layer object wrapping** for functions expecting `napari.types.Image`

### Medium Term

1. **Document the dask kwargs limitation** in user docs
2. **Add warnings** when computed tasks referenced in kwargs
3. **Improve error messages** for resolution failures
4. **Write comprehensive tests** for resolution logic

### Long Term Considerations

1. **Custom dask executor?** Could resolve kwargs properly (but very complex)
2. **Don't use dask?** Build custom graph executor (loses parallelization)
3. **Convert to positional args?** Can't - magicgui uses kwargs
4. **Accept the limitation** and document clearly (current path)

---

## Key Learnings

### 1. napari-workflows vs ndev-workflows

| Aspect | napari-workflows | ndev-workflows |
|--------|-----------------|----------------|
| Function style | Simple functions, positional args | MagicFactory, keyword args |
| Task storage | `(func, arg1, arg2)` | `(partial(func, kw1=val1),)` |
| Dask resolution | Native (positional args) | Manual (kwargs) |
| Complexity | Simple | Complex resolution layer |

### 2. Why We Need Manual Resolution

Dask's graph execution model:
```python
# Dask understands this:
tasks = {'result': (func, 'input_data')}
# Dask resolves 'input_data' from tasks['input_data']

# Dask DOESN'T understand this:
tasks = {'result': (partial(func, param='input_data'),)}
# Dask never looks inside partial.keywords!
```

### 3. The Price of MagicFactory Support

We accept architectural complexity to support modern napari plugins:
- Extra resolution pass before dask execution
- More complex error scenarios
- Limitations on computed task references in kwargs

But we gain:
- Full magicgui/MagicFactory compatibility
- Support for existing napari-skimage, napari-assistant functions
- Modern parameter widgets with type annotations

---

## Questions for Future Discussion

1. Should we warn users about the kwargs limitation?
2. Can we auto-convert computed task kwargs to positional args?
3. Is there a way to make dask understand partial.keywords?
4. Should we write our own simpler executor optimized for our use case?

---

## Files to Reference When Resuming

- `docs/dask-kwargs-problem.md` - Detailed technical discussion
- `src/ndev_workflows/_workflow.py` - Core resolution logic (lines 209-375)
- `src/ndev_workflows/_spec.py` - YAML serialization with MagicFactory support
- `AGENTS.md` (ndev-workflows) - Package-level guidance

---

## Context for Next Session

When you resume:

1. The core issue is **dask doesn't resolve kwargs in partial objects**
2. We manually resolve them in `_resolve_layer_references()`
3. Current bug was variable name collision (`task_value` reassigned in loop)
4. The fix uses `referenced_task` to avoid collision
5. Resolution order: Check tasks first, then viewer layers, then Layer objects
6. Positional root mapping working (dropdown order = input order)

The workflow should now properly use whatever layer is selected in dropdown 0 for input 0, regardless of layer names.
