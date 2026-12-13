WAN VACE - RTX 5080 / ComfyUI Desktop setup

1. Save your existing Wan 2.2 workflow and fully exit ComfyUI Desktop.
2. Extract this ZIP into a folder. Keep setup.ps1, setup_vace.py and the JSON together.
3. Open PowerShell in the extracted folder and run:
   Unblock-File -LiteralPath .\setup.ps1
   powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
4. Restart ComfyUI Desktop. Drag the generated workflow JSON from the project's workflows folder into the canvas. Select/upload animation_4k_60fps_silent_no_loop.mp4 in Load Video if needed. Press Run.

The installer reads the instance model-path YAML from the screenshot, uses ComfyUI's own .venv Python, and installs the two public custom-node packs from GitHub main-branch ZIPs. It checks for existing model files by filename and safetensors structure (not a cryptographic integrity check), then downloads missing weights from Comfy-Org on Hugging Face. It does not modify existing workflows, update the core, or reinstall PyTorch/CUDA. It installs missing VideoHelperSuite dependencies only; their package resolver may install transitive dependencies. No administrator access is intended. Custom nodes execute Python when ComfyUI starts; inspect the installer and repositories if desired. If a path differs from the supplied screenshot, the installer stops rather than guessing the instance.

Generation settings: 768x432, 16fps, 24 context frames, 57 generated frames, 30 steps, CFG 5, seed 961. The 1.3B model is a lightweight motion-continuity test, not a guaranteed quality improvement. The preview includes 81 frames. The new-only clip contains 56 frames (3.5 sec): this VACE Extend implementation excludes the selected last source frame from context, so the workflow discards the 24 decoded context frames and the first generated frame at the nominal last-source timestamp. Review the boundary before joining. If you change the context/new frame settings, adjust ImageFromBatch to context+1 and new_frames-1 respectively. Keep Load Video format None to avoid frame truncation. Source must have at least 25 loaded frames. Both clips are silent.

Output: %LOCALAPPDATA%\Comfy-Desktop\ComfyUI-Shared\output\video
Project: %USERPROFILE%\OneDrive\Desktop\Notas\Project\video_ai

RIFE, AI upscaling and final 4K/60fps assembly are intentionally not installed/configured at this stage. First verify the continuation. No generation was executed on your computer by the author of this setup. The installer and graph are prepared from public node definitions; the Windows/GPU execution has not been tested.

Repositories:
https://github.com/stuttlepress/ComfyUI-Wan-VACE-Prep
https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite
https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged
