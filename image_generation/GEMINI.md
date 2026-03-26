# Gemini Code Intelligence File

## Project Overview

This project is a data generation pipeline for creating the CLEVR dataset, a collection of synthetic 3D scenes. It uses Blender for rendering and Python for scripting and scene management. The primary goal is to generate images of scenes with varying numbers of objects, each with different shapes, sizes, colors, and materials, along with a detailed JSON file describing the ground truth of each scene.

The main components are:
- **`render_images.py`**: The core script that, when run with Blender, generates the images and individual scene JSON files.
- **`collect_scenes.py`**: A utility script to aggregate the individual scene files into a single master JSON file for the dataset.
- **`data/` directory**: Contains all the assets and configurations needed for rendering, including the base Blender scene, object properties (shapes, colors, materials), and the `.blend` files for shapes and materials.

## Building and Running

### Prerequisites

1.  **Blender**: This project requires Blender (tested with version 2.78c). You can download it from [blender.org](https://www.blender.org/).
2.  **Python Environment**: Blender comes with its own Python environment. You need to make the scripts in this project available to Blender's Python. You can do this by adding the project directory to Blender's Python `site-packages`.

    For example, on macOS:
    ```bash
    echo $PWD >> /Applications/blender/blender.app/Contents/Resources/2.78/python/lib/python3.5/site-packages/clevr.pth
    ```

### Running the Rendering Pipeline

The main rendering process is initiated by running `render_images.py` through Blender in the background.

**1. Render Images and Scenes:**

```bash
# General command
blender --background --python render_images.py -- [options]
```

*   All arguments after `--` are passed to the `render_images.py` script.
*   On systems without audio drivers, you might need the `-noaudio` flag: `blender --background -noaudio --python render_images.py -- [options]`

**Example:**

```bash
# Render 10 images with default settings
blender --background --python render_images.py -- --num_images 10
```

The script has many options to customize the output. You can view them all by running:
```bash
python render_images.py --help
```

**2. Collect Scene Files:**

After rendering, the individual scene JSON files can be collected into a single file using `collect_scenes.py`.

```bash
python collect_scenes.py --input_dir ../output/scenes/ --output_file ../output/CLEVR_scenes.json
```

## Development Conventions

*   **Configuration over Code**: The properties of the generated world (shapes, colors, materials, sizes) are defined in `data/properties.json`. To add new object types or properties, it's preferred to modify this file and add corresponding `.blend` files in `data/shapes` or `data/materials`.
*   **Blender as an Engine**: The Python scripts are designed to control the Blender application. Core logic for rendering, object placement, and scene setup is delegated to Blender's Python API.
*   **Modularity**: The project is structured with a clear separation of concerns:
    - `render_images.py` for the main rendering loop.
    - `collect_scenes.py` for post-processing.
    - `utils.py` for Blender-specific helper functions.
    - The `data` directory for all assets and configuration.
