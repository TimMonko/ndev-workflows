# AGENTS.md - ndev-workflows

**Reproducible processing workflows with napari**

This document provides guidance for AI assistants and developers working on the `ndev-workflows` package. For workspace-level guidance, see the root `AGENTS.md`.

---

## Quick Start for Development

**Setting up the development environment**:

```powershell
# Navigate to ndev-workflows directory
cd C:\Users\timmo\ndev-kit\ndev-workflows

# Create and activate virtual environment (using uv)
uv venv
.venv\Scripts\activate

# Install in editable mode with dev dependencies
uv pip install -e . --group dev

# Run tests to verify setup
pytest -v
```

**IMPORTANT**: Always activate the virtual environment (`.venv\Scripts\activate`) before running tests or development commands!

---

## Package Purpose

`ndev-workflows` is the workflow management backend for the ndev-kit ecosystem. It provides:

1. **Workflow representation** — Dask-compatible task graphs for image processing pipelines
2. **Safe YAML persistence** — Human-readable, secure workflow serialization (no code execution)
3. **Backwards compatibility** — Loads legacy napari-workflows files and migrates them
4. **Undo/redo support** — Track and revert workflow changes for interactive editing
5. **Batch integration** — Works with `nbatch` for applying workflows to multiple images
6. **Visual Workflow Builder** — "Assistant" interface for discovering and chaining operations (merged from ndev-assistant)
7. **Future npe2 compatibility** — Designed for upcoming napari workflow plugin specifications

This package is a **safe re-implementation of napari-workflows** by Robert Haase, with enhanced security and modern architecture while maintaining backwards compatibility.

---

## Project Goals & Status

### Current Status

- ✅ **Core Workflow class** — Dask-compatible task graph implementation
- ✅ **Safe YAML I/O** — v3 format with `yaml.safe_load()` (no arbitrary code execution)
- ✅ **Legacy YAML support** — Automatic detection and migration of napari-workflows files
- ✅ **Lazy loading** — Inspect workflows without importing functions
- ✅ **Undo/redo controller** — History tracking for interactive workflow building
- ✅ **WorkflowManager** — Manage multiple workflows with state tracking
- ✅ **Batch processing integration** — Via `nbatch` package
- ✅ **Assistant Widget** — Visual workflow builder with npe2 discovery
- 🔄 **Widget container** — Basic napari widget for workflow interaction (in progress)
- ⏳ **npe2 workflow contributions** — Designed for future napari workflow spec (pending napari core)
- ⏳ **Code generation** — Export workflows as Python scripts/Jupyter notebooks (planned)

**Status Key**: ✅ Complete | 🔄 In Progress | ⏳ Planned

---

## Architecture & Design Principles

### Separation of Concerns

Following ndev-kit patterns, **business logic is separate from UI**:

```
src/ndev_workflows/
├── _workflow.py       # Core Workflow class (pure Python, no napari)
├── _io.py             # YAML save/load (safe_load only)
├── _io_legacy.py      # Legacy napari-workflows YAML parser
├── _spec.py           # Workflow <-> YAML spec conversion
├── _undo_redo.py      # Undo/redo controller
├── _manager.py        # WorkflowManager for multi-workflow management
├── _batch.py          # Batch processing utilities
├── assistant/         # Assistant discovery and categories (merged from ndev-assistant)
│   ├── _discovery.py  # npe2 menu discovery
│   └── _categories.py # Category definitions
├── widgets/           # napari/Qt widgets (UI layer)
│   ├── _workflow_container.py
│   └── _assistant.py  # Visual workflow builder
└── napari.yaml        # Plugin manifest
```

**Core modules** (`_workflow.py`, `_io.py`, `_spec.py`) have **NO napari or Qt dependencies**.

### Security-First Design

**Critical principle**: YAML files must be **safe to load and share**.

#### ❌ The Problem with napari-workflows

The original napari-workflows used **unsafe YAML loading**:

```yaml
!python/object:napari_workflows.Workflow
tasks:
  blurred: !!python/tuple
  - !!python/name:skimage.filters.gaussian ''
  - input_image
```

This allowed arbitrary code execution via malicious YAML files. **Never use `yaml.FullLoader` or `yaml.UnsafeLoader` with untrusted input.**

#### ✅ ndev-workflows Solution

**Safe YAML format** (v3):

```yaml
version: 3
name: Cell Segmentation Pipeline
description: Segment cells using Gaussian blur and Otsu threshold
modified: 2025-12-22

inputs:
  - raw_image

outputs:
  - labeled_cells

tasks:
  blurred:
    function: skimage.filters.gaussian
    params:
      arg0: raw_image
      sigma: 2.0

  binary:
    function: skimage.filters.threshold_otsu
    params:
      arg0: blurred

  labeled_cells:
    function: skimage.measure.label
    params:
      arg0: binary
```

- Uses `yaml.safe_load()` — no code execution
- Functions referenced by **module path** (imported explicitly)
- Parameters use `arg0`, `arg1`, etc. for positional args and keyword names for kwargs
- Lazy loading option — inspect without importing

### Backwards Compatibility Strategy

**Goal**: Load legacy napari-workflows YAML files without unsafe deserialization.

**Approach**:

1. **Detect legacy format** — Check for `!python/object` or `!python/tuple` tags
2. **Parse with regex** — Extract function paths and parameters via text parsing (not YAML deserialization)
3. **Convert to v3 spec** — Normalize to safe format
4. **Construct workflow** — Build Workflow from parsed spec

**Key insight**: We **never deserialize Python objects** from legacy YAML. We parse the text representation and reconstruct the workflow safely.

See `_io_legacy.py` for implementation details.

---

## Key Components

### Workflow Class

The core data structure representing a task graph.

**Located in**: `_workflow.py`

**Key concepts**:

```python
class Workflow:
    """A dask-compatible task graph for image processing."""

    def __init__(self):
        self._tasks = {}  # Dict[str, tuple | Any]

    def set(self, name: str, value, *args, **kwargs):
        """Add or update a task in the workflow.

        Args:
            name: Task name (output layer name)
            value: Callable function or raw data
            *args: Positional arguments (can reference other task names)
            **kwargs: Keyword arguments (can reference other task names)
        """
        if callable(value):
            # Store as (function, *args) tuple + kwargs in partial
            if kwargs:
                value = partial(value, **kwargs)
            self._tasks[name] = (value, *args)
        else:
            # Raw data (e.g., input image)
            self._tasks[name] = value

    def get(self, name: str):
        """Evaluate and return a task result (lazy execution)."""
        # Dask-style recursive evaluation
        # ...

    @property
    def tasks(self):
        """Read-only view of tasks."""
        return MappingProxyType(self._tasks)
```

**Design notes**:

- Tasks stored as `(function, *args)` tuples (dask format)
- Keyword arguments stored in `functools.partial`
- Lazy evaluation — tasks computed on demand
- Immutable view via `MappingProxyType` for safe access

### CallableRef — Lazy Function Placeholder

When loading workflows with `lazy=True`, functions are represented as `CallableRef` objects instead of being imported:

```python
class CallableRef:
    """Placeholder for a callable that hasn't been imported yet."""

    def __init__(self, module: str, name: str):
        self.module = module
        self.name = name
        self.kwargs = {}

    def __call__(self, *args, **kwargs):
        raise WorkflowNotRunnableError([
            MissingCallable(module=self.module, name=self.name, ...)
        ])
```

**Use cases**:

- **Inspect workflows** without installing dependencies
- **Validate YAML** before importing expensive packages
- **Migrate workflows** without executing them

### YAML I/O

**Safe loading and saving** in `_io.py`:

```python
def save_workflow(
    filename: Path,
    workflow: Workflow,
    *,
    name: str | None = None,
    description: str | None = None
) -> None:
    """Save workflow to YAML (safe format)."""
    data = workflow_to_spec_dict(workflow, name=name, description=description)
    with open(filename, 'w') as f:
        yaml.safe_dump(data, f, ...)  # ALWAYS safe_dump

def load_workflow(
    filename: Path,
    *,
    lazy: bool = False
) -> Workflow:
    """Load workflow from YAML (auto-detects legacy)."""
    if is_legacy_format(filename):
        spec = legacy_yaml_to_spec_dict(filename)
    else:
        with open(filename) as f:
            spec = yaml.safe_load(f)  # ALWAYS safe_load

    return spec_dict_to_workflow(spec, lazy=lazy)
```

**Key functions**:

- `workflow_to_spec_dict()` — Convert Workflow → dict (in `_spec.py`)
- `spec_dict_to_workflow()` — Convert dict → Workflow (in `_spec.py`)
- `is_legacy_format()` — Detect legacy napari-workflows YAML (in `_io_legacy.py`)
- `legacy_yaml_to_spec_dict()` — Parse legacy YAML safely (in `_io_legacy.py`)

### Undo/Redo Controller

**Interactive workflow editing** with history tracking:

```python
from ndev_workflows import UndoRedoController

controller = UndoRedoController(workflow)

# Track changes
controller.set_with_history("blurred", gaussian, "input", sigma=2.0)
controller.set_with_history("thresholded", threshold_otsu, "blurred")

# Undo/redo
controller.undo()  # Reverts last change
controller.redo()  # Re-applies change
controller.clear_history()  # Reset history
```

**Implementation notes**:

- Uses `deepcopy` to snapshot workflow state
- Stores list of past/future states
- Does NOT track individual task changes (snapshots entire workflow)

### WorkflowManager

**Manage multiple workflows** with active workflow tracking:

```python
from ndev_workflows import WorkflowManager

manager = WorkflowManager()
manager.add_workflow("segmentation", workflow1)
manager.add_workflow("measurement", workflow2)

# Switch active workflow
manager.set_active("segmentation")
result = manager.execute("output", input_data)

# List available workflows
print(manager.list_workflows())
```

---

## YAML Format Specification

### V3 Format (Current)

**Human-readable and safe**:

```yaml
name: Cell Segmentation Pipeline
description: Segment cells using Gaussian blur and Otsu threshold
modified: '2025-12-22'

inputs:
  - raw_image

outputs:
  - labeled_cells

tasks:
  blurred:
    function: skimage.filters.gaussian
    params:
      arg0: raw_image
      sigma: 2.0

  binary:
    function: skimage.filters.threshold_otsu
    params:
      arg0: blurred

  labeled_cells:
    function: skimage.measure.label
    params:
      arg0: binary
```

**Format rules**:

1. `name`, `description` — Optional metadata
2. `modified` — ISO 8601 date (auto-generated on save)
3. `inputs` — List of expected input layer names
4. `outputs` — List of output step names
5. `tasks` — Dict of step definitions:
   - `function` — Full module path `module.function_name`
   - `params` — Dict of parameters:
     - `arg0`, `arg1`, etc. for positional arguments
     - Named keys for keyword arguments
     - String values matching task/input names → layer references
     - Other values → literal parameters

**Advantages**:

- No Python object tags (safe with `yaml.safe_load()`)
- Human-editable (can modify in text editor)
- Self-documenting (explicit inputs/outputs)
- Version-controlled friendly (readable diffs)

### Legacy Format (napari-workflows)

**Detected automatically** and migrated:

```yaml
!!python/object:napari_workflows._workflow.Workflow
_tasks:
  blurred: !!python/tuple
  - !!python/name:skimage.filters.gaussian ''
  - image
  - 2.0
  labels: !!python/tuple
  - !!python/name:skimage.measure.label ''
  - blurred
```

**Migration process**:

1. Regex parsing (not YAML deserialization)
2. Extract function paths and parameters
3. Convert to v3 spec dict
4. Build Workflow from spec

**See**: `_io_legacy.py` for implementation

---

## Development Guidelines

### Testing Strategy

**Priority areas**:

1. **Core Workflow functionality** (90%+ coverage)
   - Task setting and getting
   - Lazy evaluation
   - Dependency resolution
   - Error handling

2. **Safe YAML I/O** (Critical)
   - v3 format save/load roundtrip
   - Legacy format detection and migration
   - Lazy loading (no imports)
   - Error handling for malformed YAML

3. **Undo/redo controller**
   - History tracking
   - State restoration
   - Edge cases (empty history, consecutive operations)

4. **Batch processing integration**
   - Via `nbatch` (tested in nbatch package)

**Test fixtures**:

```python
# In conftest.py
import pytest
from ndev_workflows import Workflow

@pytest.fixture
def simple_workflow():
    """Simple two-step workflow."""
    from skimage.filters import gaussian
    w = Workflow()
    w.set("blurred", gaussian, "input", sigma=2.0)
    return w

@pytest.fixture
def legacy_workflow_yaml(tmp_path):
    """Legacy napari-workflows YAML file."""
    content = """
!python/object:napari_workflows.Workflow
tasks:
  blurred: !!python/tuple
  - !!python/name:skimage.filters.gaussian ''
  - input_image
"""
    path = tmp_path / "legacy.yaml"
    path.write_text(content)
    return path
```

**Running tests**:

```powershell
# Activate environment
.venv\Scripts\activate

# Run all tests
pytest --cov=src/ndev_workflows --cov-report=html

# Test specific module
pytest tests/test_workflow.py -v
pytest tests/test_io.py -k "legacy"
```

### Code Organization

```
src/ndev_workflows/
├── __init__.py           # Public API exports
├── _workflow.py          # Core Workflow class (NO napari/Qt)
├── _io.py                # YAML save/load (safe_load only)
├── _io_legacy.py         # Legacy format parser
├── _spec.py              # Workflow <-> spec dict conversion
├── _undo_redo.py         # Undo/redo controller (NO napari/Qt)
├── _manager.py           # WorkflowManager (NO napari/Qt)
├── _batch.py             # Batch processing utilities
├── _version.py           # Auto-generated version
├── napari.yaml           # Plugin manifest
└── widgets/              # napari/Qt widgets (UI layer)
    ├── __init__.py
    └── _workflow_container.py
```

**Import rules**:

- Core modules (`_workflow.py`, `_io.py`, etc.) — NO napari, NO Qt
- `widgets/` — napari and Qt allowed
- All modules can import from `ndevio`, `nbatch`, `ndev_settings`

### Adding New Functionality

**Before implementing**:

1. **Does this belong in core or UI?**
   - Core logic → `_workflow.py`, `_io.py`, etc.
   - User interaction → `widgets/`

2. **Is this a workflow concern?**
   - Workflow management → `ndev-workflows`
   - Batch processing → `nbatch`
   - Settings management → `ndev-settings`

3. **Backwards compatibility?**
   - Will this break existing workflows?
   - Can legacy workflows still load?

**Implementation order**:

1. Add core functionality (pure Python)
2. Write unit tests for core
3. Add widget/UI layer (if needed)
4. Write integration tests
5. Update documentation (README, docstrings)
6. Consider impact on YAML format (requires migration?)

---

## Common Patterns

### Creating a Workflow

```python
from ndev_workflows import Workflow

# Initialize
workflow = Workflow()

# Add raw data (not a processing step)
workflow.set("input_image", my_image_array)

# Add processing steps (function references)
workflow.set("blurred", gaussian_func, "input_image", sigma=2.0)
workflow.set("edges", edge_func, "blurred")

# Execute
result = workflow.get("edges")
```

### Lazy Function Import

```python
from ndev_workflows._workflow import CallableRef

# Instead of importing function directly
ref = CallableRef(module="skimage.filters", name="gaussian")

# Later, resolve to actual function
import importlib
module = importlib.import_module(ref.module)
func = getattr(module, ref.name)
```

### Safe YAML Save/Load Pattern

```python
import yaml

# ALWAYS use safe_dump for saving
with open("workflow.yaml", "w") as f:
    yaml.safe_dump(workflow_dict, f, default_flow_style=False)

# ALWAYS use safe_load for loading
with open("workflow.yaml") as f:
    data = yaml.safe_load(f)  # Never FullLoader or UnsafeLoader
```

### Legacy YAML Detection

```python
def is_legacy_format(filename: Path) -> bool:
    """Check if YAML file uses legacy napari-workflows format."""
    with open(filename) as f:
        first_line = f.readline().strip()
    return first_line.startswith("!python/object:napari_workflows")
```

---

## Anti-Patterns to Avoid

### ❌ Don't: Use unsafe YAML loading

```python
# DANGEROUS — allows code execution
import yaml
with open("workflow.yaml") as f:
    data = yaml.load(f, Loader=yaml.FullLoader)  # NEVER DO THIS
```

### ✅ Do: Always use safe_load

```python
# SAFE
import yaml
with open("workflow.yaml") as f:
    data = yaml.safe_load(f)  # Always safe
```

---

### ❌ Don't: Store non-serializable objects in workflows

```python
# BAD — Can't save to YAML
workflow.set("result", ComplexCustomClass())
```

### ✅ Do: Store numpy arrays or basic Python types

```python
# GOOD
workflow.set("result", np.array([[1, 2], [3, 4]]))  # Serializable
```

---

### ❌ Don't: Hardcode function references

```python
# BAD — Function must be imported
workflow.set("blurred", gaussian, "input")  # What if gaussian isn't defined?
```

### ✅ Do: Import functions explicitly or use CallableRef

```python
# GOOD — Explicit import
from skimage.filters import gaussian
workflow.set("blurred", gaussian, "input")

# OR use CallableRef for lazy loading
ref = CallableRef("skimage.filters", "gaussian")
```

---

### ❌ Don't: Mix UI logic with workflow logic

```python
# BAD
class Workflow:
    def set(self, name, value):
        self._tasks[name] = value
        self.update_napari_viewer()  # UI logic in core!
```

### ✅ Do: Separate concerns

```python
# GOOD — Workflow is pure data structure
class Workflow:
    def set(self, name, value):
        self._tasks[name] = value
        # No UI logic

# UI logic in widget
class WorkflowWidget:
    def _on_workflow_changed(self):
        result = self.workflow.get("output")
        self.viewer.add_image(result)  # UI update in widget
```

---

## Migration from napari-workflows

**For users of napari-workflows**:

Most code can be migrated by simply changing imports:

```python
# Old
from napari_workflows import Workflow

# New (drop-in replacement)
from ndev_workflows import Workflow
```

**Caveats**:

1. **Custom functions**: Must be importable by module path
   - ❌ Functions defined in `__main__` won't serialize
   - ✅ Functions in modules (e.g., `my_package.utils.my_func`) work

2. **Workflow YAML files**: Load automatically, but consider re-saving to v3 format:
   ```python
   from ndev_workflows import load_workflow, save_workflow
   workflow = load_workflow("old.yaml")  # Migrates internally
   save_workflow("new.yaml", workflow)   # Save as v3 format
   ```

3. **Dask compatibility**: Maintained, but some dask features may require updates

---

## Future Directions

### npe2 Workflow Contributions

When napari core finalizes the workflow contribution spec, `ndev-workflows` will support:

- **Declarative workflow plugins** — Workflows defined in `napari.yaml`
- **Auto-generated widgets** — napari creates widgets from workflow definitions
- **Standardized discovery** — All workflow plugins follow same pattern

**Estimated timeline**: TBD (waiting on napari core team)

### Code Generation

Planned features:

- **Python script export** — Generate `.py` file from workflow
- **Jupyter notebook export** — Generate `.ipynb` with step-by-step execution
- **Documentation generation** — Auto-create method descriptions

### Enhanced Provenance

Future metadata tracking:

- Package versions (e.g., `scikit-image==0.21.0`)
- Execution timestamps
- Input/output layer metadata
- Computational environment (Python version, OS)

---

## Resources

### napari-workflows

- [napari-workflows GitHub](https://github.com/haesleinhuepf/napari-workflows)
- [napari-workflows PyPI](https://pypi.org/project/napari-workflows/)

### Related Projects

- [napari-assistant](https://github.com/haesleinhuepf/napari-assistant) — Interactive workflow builder
- [napari-workflow-optimizer](https://github.com/haesleinhuepf/napari-workflow-optimizer) — Parameter optimization
- [napari-workflow-inspector](https://github.com/haesleinhuepf/napari-workflow-inspector) — Workflow visualization

### ndev-kit Ecosystem

- [ndevio](../ndevio/) — Image I/O
- [nbatch](../nbatch/) — Batch processing
- [ndev-settings](../ndev-settings/) — Settings framework
- Root [AGENTS.md](../AGENTS.md) — Workspace-level guidance

### Python Standards

- [YAML Specification](https://yaml.org/spec/1.2.2/)
- [Dask Task Graphs](https://docs.dask.org/en/stable/custom-graphs.html)

---

## AI Assistant Checklist

Before making changes to ndev-workflows:

- [ ] Read this AGENTS.md and root AGENTS.md
- [ ] Understand the security requirements (safe YAML only)
- [ ] Check separation between core and UI layers
- [ ] Review existing tests for patterns
- [ ] Verify no unsafe YAML operations (`yaml.FullLoader`, `yaml.UnsafeLoader`)
- [ ] Run tests before and after changes
- [ ] Update docstrings and type hints
- [ ] Consider backwards compatibility with legacy workflows

When implementing features:

- [ ] Core functionality first (pure Python, no napari/Qt)
- [ ] Unit tests for core
- [ ] Widget/UI layer (if needed)
- [ ] Integration tests
- [ ] Update YAML format spec (if changing format)
- [ ] Test legacy workflow loading (if affecting I/O)
- [ ] Update README with usage examples

---

## Changelog

- **2025-12-22**: Initial ndev-workflows AGENTS.md created
  - Documented package purpose and architecture
  - Outlined security-first design principles
  - Established backwards compatibility strategy
  - Defined YAML format specifications
  - Added development guidelines and testing strategy

---

## Contact

**Package Maintainer**: Tim Monko (timmonko@gmail.com)

**Issues**: [ndev-workflows GitHub Issues](https://github.com/ndev-kit/ndev-workflows/issues)

For general ndev-kit questions, see the root AGENTS.md contact section.

---

*This is living documentation. Update as the package evolves and new patterns emerge.*
