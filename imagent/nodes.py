"""The node, over ComfyUI's V3 schema. Everything it decides is in inbox.py and cli.py, which are tested."""

from __future__ import annotations

import os

import folder_paths
from comfy_api.latest import ComfyExtension, io, ui

from . import inbox
from .cli import ImagentError


class SendToInbox(io.ComfyNode):
    """Saves like Save Image, then sends what it saved: Save Image has no output to take its paths from."""

    @classmethod
    def define_schema(cls) -> io.Schema:
        # The workspace is typed, not picked: a list filled from Imagent would run its command line
        # whenever ComfyUI lists its nodes, and that starts Imagent when it is not running.
        return io.Schema(
            node_id="ImagentSendToInbox",  # Saved workflows find the node by it, so it stays.
            display_name="Send to Inbox",
            category="Curious Things",
            description=(
                "Saves the images to ComfyUI's output folder, as Save Image does, and sends them to a workspace's "
                "Inbox in the Curious Things app, where you keep the ones you want."),
            search_aliases=["curious things", "inbox", "save image", "send"],
            inputs=[
                io.Image.Input("images", tooltip="The images to save and send."),
                io.String.Input(
                    "workspace", default="",
                    tooltip="The workspace whose Inbox gets the images, by its name in the app."),
                io.String.Input(
                    "filename_prefix", default="ComfyUI",
                    tooltip="The prefix for the saved files, as Save Image takes it: it may name a subfolder."),
            ],
            outputs=[io.String.Output(display_name="result")],
            hidden=[io.Hidden.prompt, io.Hidden.extra_pnginfo],
            is_output_node=True,
        )

    @classmethod
    def execute(cls, images, workspace: str, filename_prefix: str) -> io.NodeOutput:
        # Saved first, so an Imagent that is closed, unlicensed or switched off never costs a generation.
        saved = ui.ImageSaveHelper.save_images(images, filename_prefix, io.FolderType.output, cls)
        output = folder_paths.get_output_directory()
        paths = [os.path.join(output, item.subfolder, item.filename) for item in saved]
        try:
            text = inbox.add(workspace, paths)
        except ImagentError as e:
            raise ImagentError(e.code, f"Saved to ComfyUI's output folder, but not sent to the app: {e.message}",
                               e.hint, e.details) from None
        return io.NodeOutput(text, ui={"images": saved, "text": (text,)})


class ImagentExtension(ComfyExtension):
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return [SendToInbox]
