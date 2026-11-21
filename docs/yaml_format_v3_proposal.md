# YAML Format v3: Human-Readable Workflow Format

## Design Decisions (Confirmed)

Based on Tim's feedback:

1. **Structured approach** (Option A) - clearer yaml-to-python mapping
2. **Named params only** - safer and easier going forward
3. **Type hints for params** - enables magicgui widget generation
4. **Workflow metadata** - name, inputs, outputs, creation/modification dates
5. **Both programmatic and GUI creation/editing** equally supported
6. **No function signatures** - overkill
7. **No unsafe loading** - use lazy loading + migration instead

---

## Final Format Specification

```yaml
# ndev-workflows YAML format v3
version: 3

# Optional metadata
name: Nucleus Segmentation Pipeline
description: Segment nuclei from fluorescence images
created: 2025-12-19T10:30:00
modified: 2025-12-19T14:45:00

# Declare expected inputs (layer names from napari)
inputs:
  - nuclei_image

# Declare outputs (what this workflow produces)
outputs:
  - labeled_nuclei

# Processing steps
steps:
  # Step name → output layer name
  blurred:
    function: skimage.filters.gaussian
    params:
      image: nuclei_image   # Reference to input
      sigma: 2.0            # Literal value

  binary:
    function: skimage.filters.threshold_otsu
    params:
      image: blurred        # Reference to previous step

  labeled_nuclei:
    function: skimage.measure.label
    params:
      label_image: binary
```

### Format Rules

1. **`version`**: Always `3` for this format
2. **`name`**, **`description`**: Optional human-readable metadata
3. **`created`**, **`modified`**: Optional ISO 8601 timestamps
4. **`inputs`**: List of expected input layer names
5. **`outputs`**: List of output step names (what the workflow produces)
6. **`steps`**: Dict of step_name → step definition
7. **`function`**: Full module path `module.submodule.function_name`
8. **`params`**: Dict of parameter_name → value
   - String values that match step names or inputs → layer references
   - Other values → literal parameters

### Type Hints (Optional Enhancement)

For widget generation, params can include type hints:

```yaml
steps:
  blurred:
    function: skimage.filters.gaussian
    params:
      image:
        value: nuclei_image
        type: ImageData        # napari type for widget generation
      sigma:
        value: 2.0
        type: float
        min: 0.0
        max: 10.0
        description: Standard deviation for Gaussian kernel
```

This is optional - simple `param: value` syntax is always valid.

---

## Comparison with v2

### v2 (Current - Being Replaced)

```yaml
!ndev_workflows.Workflow
tasks:
  blurred:
    args:
    - input
    function:
      kwargs:
        sigma: 2.0
      module: skimage.filters
      name: gaussian
  binary:
    args:
    - blurred
    function:
      kwargs: {}
      module: skimage.filters
      name: threshold_otsu
```

**Problems:**
- Custom YAML tag requires special loader
- `function` nested with `module`, `name`, `kwargs` - verbose
- `args` and `kwargs` separated - confusing
- `kwargs: {}` clutter when empty
- No metadata support

### v3 (New)

```yaml
version: 3
name: Simple Segmentation

inputs: [input]
outputs: [binary]

steps:
  blurred:
    function: skimage.filters.gaussian
    params:
      image: input
      sigma: 2.0

  binary:
    function: skimage.filters.threshold_otsu
    params:
      image: blurred
```

**Benefits:**
- Plain YAML (no custom tags) - `yaml.safe_load()` works directly
- Single `function` string is readable
- Unified `params` - no args/kwargs distinction
- No empty fields
- Metadata support
- Clear inputs/outputs

---

## app-model Integration

### Discovering Available Functions

napari's app-model provides access to ALL registered plugin commands:

```python
from napari._app_model import get_app_model

def get_available_workflow_functions():
    """Get all functions that could be used in a workflow."""
    app = get_app_model()

    functions = []
    for cmd_id, registered_cmd in app.commands:
        callback = registered_cmd.resolved_callback
        # Check if it has compatible signature (image in → image out)
        sig = inspect.signature(callback)
        # ... filter based on type annotations ...
        functions.append({
            'id': cmd_id,
            'title': registered_cmd.title,
            'function': callback,
            'module': callback.__module__,
            'name': callback.__name__,
        })

    return functions
```

### Auto-Compatibility

Functions from plugins like **napari-skimage**, **devbio-napari**, **pyclesperanto** work automatically if they:

1. Have proper type annotations (`ImageData`, `LabelsData`, etc.)
2. Are registered with npe2 (appear in napari's menus)

**No special ndev-workflows compatibility needed!**

---

## No Unsafe Loading Required

### Migration Flow (Safe Only)

```
Legacy file (napari-workflows format)
    ↓
load_workflow_lazy()  → FunctionReference placeholders (100% safe)
    ↓
migrate_workflow()    → Save as v3 format
    ↓
load_workflow()       → Import functions, ready to execute
```

### API Simplification

```python
# Core API
save_workflow(path, workflow)           # Save as v3
load_workflow(path)                     # Load v3 (imports functions)
load_workflow_lazy(path)                # Load any format (no imports)

# Migration
migrate_workflow(old_path, new_path)    # Legacy → v3
is_legacy_format(path)                  # Check format

# REMOVED (not needed)
# load_workflow_legacy() - unsafe, replaced by lazy + migrate
```

---

## Widget UI Mapping

| YAML Field | Widget Type |
|------------|-------------|
| `function` | Searchable dropdown (from app-model commands) |
| `params.image` | Layer dropdown (filter by type) |
| `params.sigma` (float) | FloatSpinBox |
| `params.radius` (int) | SpinBox |
| `params.connectivity` (int) | SpinBox with choices |
| Step name | Editable text field |

### With Type Hints

If params have type annotations:

```yaml
sigma:
  value: 2.0
  type: float
  min: 0.0
  max: 10.0
```

magicgui can generate:
```python
sigma = FloatSpinBox(value=2.0, min=0.0, max=10.0)
```

---

## Implementation Plan

### Phase 1: v3 Format (Now)
- [ ] `save_workflow_v3()` - Save in new format
- [ ] `load_workflow_v3()` - Load v3 format
- [ ] Update `save_workflow()` to use v3 by default
- [ ] Update `load_workflow()` to handle both v2 and v3

### Phase 2: Remove Unsafe Loading
- [ ] Remove `load_workflow_legacy()`
- [ ] Update docs to recommend `load_workflow_lazy()` + `migrate_workflow()`

### Phase 3: app-model Integration
- [ ] Query available functions from napari's command registry
- [ ] Function browser widget
- [ ] Auto-detect compatible functions based on type hints

### Phase 4: Widget Development
- [ ] Workflow editor widget
- [ ] Step editor (function + params)
- [ ] Visual workflow graph (optional)

---

## Questions Resolved

1. ✅ Structured approach (Option A)
2. ✅ No function signatures in YAML
3. ✅ Type hints in params are useful (optional enhancement)
4. ✅ Named params only (no positional)
5. ✅ Metadata useful but not priority
6. ✅ Both programmatic and GUI editing
7. ✅ Hook into npe2/app-model - YES, possible!
8. ✅ No unsafe loading needed - use lazy + migrate
