"""Batch-processing helpers for ndev-workflows."""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from nbatch import batch

if TYPE_CHECKING:
    from collections.abc import Callable

    import numpy as np
    from ndevio import nImage


def _layer_type(
    func: Callable | None, data: np.ndarray
) -> Literal['image', 'labels']:
    """Whether the result of a workflow step is an image or labels.

    napari plugins say it in the return type. Other functions, such as
    scikit-image's and pyclesperanto's, only say it in their name.
    """
    if data.dtype.kind not in 'iub':
        return 'image'  # labels are integers
    while isinstance(func, partial):
        func = func.func
    returns = str(getattr(func, '__annotations__', {}).get('return', ''))
    if 'LabelsData' in returns:
        return 'labels'
    if 'ImageData' in returns:
        return 'image'
    name = getattr(func, '__name__', '')
    return 'labels' if 'label' in name.lower() else 'image'


def _grid_attrs(img: nImage, dims: str) -> dict[str, Any]:
    """The axes, scale and units of *img* for layers that have only *dims*."""
    attrs = img.layer_attrs
    scale = dict(zip(attrs.axis_labels, attrs.scale, strict=True))
    units = dict(zip(attrs.axis_labels, attrs.units, strict=True))
    for dim in 'ZYX':
        # Some readers give sizes without a unit. bioio's are micrometers.
        if getattr(img.physical_pixel_sizes, dim, None):
            units[dim] = units.get(dim) or 'micrometer'
    return {
        'axis_labels': tuple(dims),
        'scale': tuple(scale.get(dim, 1.0) for dim in dims),
        'units': tuple(units.get(dim) for dim in dims),
    }


def _save_result(
    image_file: Path, directory: Path, layers: list[tuple]
) -> Path:
    """Save the result for *image_file* in *directory*, and return its path.

    The result of an OME-Zarr is an OME-Zarr of the same name, and of any
    other image an OME-TIFF. Earlier results are replaced, but never the image.
    """
    from ndevio import write_layers_to_ome_tiff, write_layers_to_ome_zarr

    if image_file.suffix.lower() == '.zarr':
        path = directory / image_file.name
        write = write_layers_to_ome_zarr
    else:
        path = directory / (image_file.stem + '.tiff')
        write = write_layers_to_ome_tiff
    if path.exists() and path.samefile(image_file):
        raise FileExistsError(
            f'Choose another output directory: saving there would replace '
            f'the image {image_file.name}.'
        )
    write(path, layers, overwrite=True)
    return path


@batch(on_error='continue')
def process_workflow_file(
    image_file: Path,
    result_dir: Path,
    workflow_file: Path,
    root_index_list: list[int],
    task_names: list[str],
    keep_original_images: bool,
    root_list: list[str],
    squeezed_img_dims: str,
) -> Path:
    """Process a single image file through a workflow.

    Loads a fresh workflow instance per file for thread safety.

    Parameters
    ----------
    image_file : Path
        Path to the image file to process.
    result_dir : Path
        Directory to save results.
    workflow_file : Path
        Path to the workflow YAML file.
    root_index_list : list[int]
        Indices of channels to use as workflow roots.
    task_names : list[str]
        Names of workflow tasks to execute.
    keep_original_images : bool
        Whether to concatenate original images with results.
    root_list : list[str]
        Names of root channels (for output naming).
    squeezed_img_dims : str
        Squeezed dimension order of the image.

    Returns
    -------
    Path
        Path to the saved output file.
    """
    import numpy as np
    from ndevio import nImage

    from ._io import load_workflow
    from ._spec import ensure_runnable

    workflow = load_workflow(workflow_file, lazy=True)
    workflow = ensure_runnable(workflow)

    img = nImage(image_file)

    # Capture roots before modifying workflow (stable list of graph inputs)
    root_names = workflow.roots()

    root_images = []
    for idx, root_index in enumerate(root_index_list):
        if 'S' in img.dims.order:
            root_img = img.get_image_data('TSZYX', S=root_index)
        else:
            root_img = img.get_image_data('TCZYX', C=root_index)

        root_img = np.squeeze(root_img)
        root_images.append(root_img)
        workflow.set(name=root_names[idx], func_or_data=root_img)

    results = [np.asarray(r) for r in workflow.get(name=task_names)]

    layers = []
    if keep_original_images:
        layers += [
            (data, name, 'image')
            for data, name in zip(root_images, root_list, strict=True)
        ]
    layers += [
        (data, name, _layer_type(workflow.get_function(name), data))
        for data, name in zip(results, task_names, strict=True)
    ]

    grid = _grid_attrs(img, squeezed_img_dims)
    return _save_result(
        image_file,
        result_dir,
        [
            # ndevio drops what follows ' :: ' in a name
            (data, {'name': name.replace(' :: ', ' - '), **grid}, layer_type)
            for data, name, layer_type in layers
        ],
    )
