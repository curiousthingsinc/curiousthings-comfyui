# Curious Things for ComfyUI

Nodes that connect [ComfyUI](https://www.comfy.org) to the apps from
[Curious Things](https://curiousthings.ai). They need nothing beyond what ComfyUI already has.

**The app these nodes work with is not released yet**, and they do nothing useful without it.

## Installing

Search for **Curious Things** in ComfyUI Manager, or clone this repository into ComfyUI's
`custom_nodes` folder:

```
git clone https://github.com/curiousthingsinc/curiousthings-comfyui custom_nodes/curiousthings
```

Then restart ComfyUI.

## Send to Inbox

Saves a graph's images to ComfyUI's output folder, the way Save Image does, and sends them to the
Inbox of a workspace in our Windows app for image collections. You look them over in the app's Inbox
and keep the ones you want. The rest stay in ComfyUI's output folder.

You need the app on the same PC as ComfyUI, with **Command Line** turned on in its Settings › Beta
Features.

Put the node (under **Curious Things**) where you would put Save Image, and type the workspace's name
as the app shows it. Each run saves the images and sends them. The node then shows how many reached
the Inbox, how many were already in it, and how many are already images of the workspace.

The images are always saved first, so a run is never lost. If the app can't take them, because the
command line is off, the workspace's name is wrong or the app isn't installed, the node says why, and
the files are still in ComfyUI's output folder.

## Problems

Report them in [Issues](https://github.com/curiousthingsinc/curiousthings-comfyui/issues). The nodes
are developed alongside the apps, and each release is copied here, so a fix arrives in the next
release rather than as a merged pull request.

## Tests

The tests answer the nodes with a stand-in command line and canned replies, so they need neither
ComfyUI nor the apps:

```
uv run --no-project --with pytest python -m pytest
```
