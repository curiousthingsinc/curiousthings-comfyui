"""Curious Things for ComfyUI: companion nodes for the apps, a package for each app. See README.md."""


async def comfy_entrypoint():
    # Imported here rather than at the top, so this file loads without ComfyUI: pytest imports it
    # as the package around the tests, and only ComfyUI has comfy_api and folder_paths.
    from .zymogen.nodes import ZymogenExtension

    return ZymogenExtension()
