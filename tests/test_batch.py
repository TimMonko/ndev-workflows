"""Tests for batch processing (_batch.py).

Note: The process_workflow_file function is decorated with @batch from nbatch,
which modifies its signature. Direct testing is done via integration tests
in test_workflow_container.py through the WorkflowContainer.batch_workflow().
"""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pytest
from bioio.writers import OmeTiffWriter
from bioio_base.types import PhysicalPixelSizes
from ndevio import nImage, write_layers_to_ome_zarr
from skimage.filters import gaussian
from skimage.measure import label

from ndev_workflows import Workflow, save_workflow
from ndev_workflows._batch import _layer_type, process_workflow_file

if TYPE_CHECKING:
    import napari.types


class TestBatchDecorator:
    """Test the @batch decorator behavior."""

    def test_batch_continues_on_error(self, tmp_path: Path):
        """Test that @batch decorator allows continuing on error."""
        from nbatch import batch

        errors = []

        @batch(on_error='continue')
        def process_item(item: Path, output: Path) -> Path:
            if 'bad' in item.name:
                raise ValueError(f'Bad file: {item}')
            output_file = output / item.name
            output_file.write_text('processed')
            return output_file

        # Create test files
        (tmp_path / 'good1.txt').write_text('test')
        (tmp_path / 'bad_file.txt').write_text('test')
        (tmp_path / 'good2.txt').write_text('test')

        output_dir = tmp_path / 'output'
        output_dir.mkdir()

        files = list(tmp_path.glob('*.txt'))

        # Process all files - should not raise
        results = []
        for f in files:
            try:
                result = process_item(f, output_dir)
                results.append(result)
            except ValueError as e:
                errors.append(str(e))

        # Good files should be processed
        assert (output_dir / 'good1.txt').exists()
        assert (output_dir / 'good2.txt').exists()
        # Bad file should have raised
        assert len(errors) == 1


class TestProcessWorkflowFileImport:
    """Test that process_workflow_file can be imported."""

    def test_import_process_workflow_file(self):
        """Test that the function can be imported."""
        from ndev_workflows._batch import process_workflow_file

        assert callable(process_workflow_file)


def _to_image(x) -> napari.types.ImageData: ...


def _to_labels(x) -> napari.types.LabelsData: ...


def label_objects(x): ...


def _blur(x): ...


class TestLayerType:
    """Test what each result of a workflow is saved as."""

    @pytest.mark.parametrize(
        ('func', 'dtype', 'expected'),
        [
            (_to_labels, 'int32', 'labels'),
            (partial(_to_labels, x=1), 'int32', 'labels'),
            (_to_image, 'uint16', 'image'),
            (label_objects, 'int64', 'labels'),
            (label_objects, 'float32', 'image'),
            (_blur, 'uint16', 'image'),
            (None, 'uint16', 'image'),
        ],
    )
    def test_layer_type(self, func, dtype, expected):
        assert _layer_type(func, np.zeros(1, dtype)) == expected


def test_process_workflow_file_opens_as_saved(tmp_path):
    """Images and labels open as such, with the scale and all label ids."""
    image = np.zeros((3, 1, 8, 9), dtype=np.uint16)
    image[:, :, 2:4, 2:4] = 100
    image_file = tmp_path / 'cells.tiff'
    OmeTiffWriter.save(
        image,
        image_file,
        dim_order='ZCYX',
        channel_names=['nuclei'],
        physical_pixel_sizes=PhysicalPixelSizes(2.0, 0.5, 0.25),
    )
    workflow = Workflow()
    workflow.set('blur (a :: b)', gaussian, 'nuclei')
    workflow.set('objects', label, 'nuclei')
    workflow_file = tmp_path / 'workflow.yaml'
    save_workflow(workflow_file, workflow)
    result_dir = tmp_path / 'results'
    result_dir.mkdir()

    process_workflow_file(
        image_file,
        result_dir=result_dir,
        workflow_file=workflow_file,
        root_index_list=[0],
        task_names=['blur (a :: b)', 'objects'],
        keep_original_images=True,
        root_list=['nuclei'],
        squeezed_img_dims='ZYX',
    )

    saved = nImage(result_dir / 'cells.tiff')
    assert saved.channel_names == ['nuclei', 'blur (a - b)', 'objects']
    layers = saved.get_layer_data_tuples()
    assert [kind for _, _, kind in layers] == ['image', 'image', 'labels']
    np.testing.assert_array_equal(layers[0][0][0], image[:, 0])
    np.testing.assert_array_equal(layers[2][0][0], image[:, 0] > 0)
    for _, attrs, _ in layers:
        assert attrs['scale'] == (2.0, 0.5, 0.25)
        assert attrs['units'] == ('micrometer',) * 3


def test_process_ome_zarr(tmp_path):
    """The result is an OME-Zarr too, and never replaces the image."""
    image = np.zeros((8, 9), dtype=np.uint16)
    image[2:4, 2:4] = 100
    attrs = {
        'name': 'nuclei',
        'axis_labels': ('Y', 'X'),
        'scale': (0.5, 0.25),
        'units': ('micrometer', 'micrometer'),
    }
    image_file = tmp_path / 'images' / 'cells.ome.zarr'
    write_layers_to_ome_zarr(image_file, [(image, attrs, 'image')])
    workflow = Workflow()
    workflow.set('blur', gaussian, 'nuclei')
    workflow.set('objects', label, 'nuclei')
    workflow_file = tmp_path / 'workflow.yaml'
    save_workflow(workflow_file, workflow)
    result_dir = tmp_path / 'results'
    result_dir.mkdir()
    settings = {
        'workflow_file': workflow_file,
        'root_index_list': [0],
        'task_names': ['blur', 'objects'],
        'keep_original_images': True,
        'root_list': ['nuclei'],
        'squeezed_img_dims': 'YX',
        'save_as_zarr': True,
    }

    # the second run replaces the first one's result
    for _ in range(2):
        path = process_workflow_file(
            image_file, result_dir=result_dir, **settings
        )

    assert path == result_dir / 'cells.ome.zarr'
    layers = nImage(path).get_layer_data_tuples()
    assert [kind for _, _, kind in layers] == ['image', 'image', 'labels']
    for _, layer_attrs, _ in layers:
        assert layer_attrs['scale'] == (0.5, 0.25)

    # a run that only makes labels leaves nothing of the earlier result
    settings |= {'task_names': ['objects'], 'keep_original_images': False}
    process_workflow_file(image_file, result_dir=result_dir, **settings)
    assert [k for _, _, k in nImage(path).get_layer_data_tuples()] == [
        'labels'
    ]

    with pytest.raises(FileExistsError, match='another folder'):
        process_workflow_file(
            image_file, result_dir=image_file.parent, **settings
        )
    assert len(nImage(image_file).get_layer_data_tuples()) == 1


def test_warns_about_other_scenes(tmp_path, caplog):
    image_file = tmp_path / 'scenes.ome.tiff'
    scene = np.zeros((1, 1, 1, 8, 9), dtype=np.uint16)
    OmeTiffWriter.save([scene, scene], image_file)
    workflow = Workflow()
    workflow.set('blur', gaussian, 'nuclei')
    workflow_file = tmp_path / 'workflow.yaml'
    save_workflow(workflow_file, workflow)
    result_dir = tmp_path / 'results'
    result_dir.mkdir()

    process_workflow_file(
        image_file,
        result_dir=result_dir,
        workflow_file=workflow_file,
        root_index_list=[0],
        task_names=['blur'],
        keep_original_images=False,
        root_list=['nuclei'],
        squeezed_img_dims='YX',
    )

    assert 'only the first of 2 scenes was processed' in caplog.text
