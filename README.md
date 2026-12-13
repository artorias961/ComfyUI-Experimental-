# Video AI — ComfyUI

Local video extension for the painted travelers animation. Target: travelers walk away toward the mountains, same artwork and atmosphere; final MP4 at 3840 x 2160, 60 FPS, silent, no text.

## Requirements

- Windows, NVIDIA RTX 5080 (16 GB VRAM), current working NVIDIA driver.
- Existing ComfyUI Desktop and its own Python environment. Do not reinstall CUDA, Python or PyTorch just for this project.
- Custom nodes: [Wan VACE Prep](https://github.com/stuttlepress/ComfyUI-Wan-VACE-Prep) and [VideoHelperSuite](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite).
- Models (installed in ComfyUI's configured model folders, not this project):

| Folder | File |
|---|---|
| diffusion_models | `wan2.1_vace_1.3B_fp16.safetensors` |
| vae | `wan_2.1_vae.safetensors` |
| text_encoders | `umt5_xxl_fp8_e4m3fn_scaled.safetensors` |

Model source: [Comfy-Org Wan 2.1](https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged). Keep the existing Wan 2.2 5B model and its VAE if using the alternate image-to-video workflow; the two VAEs are not interchangeable here.

## Project layout (recommended)

```text
video_ai/
  README.md
  input/       # original non-looping MP4, end_walk.jpg, original recording
  workflows/   # VACE JSON; optional saved Wan 2.2 JSON
  output/      # accepted experiments copied from ComfyUI
  final/       # final 4K 60 FPS render
  archive/     # installer backups and rejected tests, if needed
```

ComfyUI currently loads and saves media in its own shared folders:
`%LOCALAPPDATA%\Comfy-Desktop\ComfyUI-Shared\input` and `...\output\video`.
Project path: `%USERPROFILE%\OneDrive\Desktop\Notas\Project\video_ai`.

## Run

1. In ComfyUI, save your currently working graph as a workflow JSON in `workflows/` (keep the old baseline). Drag that JSON onto the canvas to reopen it.
2. In Load Video, select `animation_4k_60fps_silent_no_loop.mp4`. Use the non-looping source; inspect its ending for unwanted backward motion.
3. Use the following settings. Save the graph as a separate experiment before changing settings.
4. Run. Inspect `vace_context_preview` for continuity, then use `vace_new_only` for the new footage. Do not append the entire context preview to the source.

## Settings

| Node / parameter | Working baseline | Next forward-motion test |
|---|---:|---:|
| Load Video: width x height | 768 x 432 | 768 x 432 |
| Load Video: force_rate | 16 | 16 |
| Load Video: frame_load_cap / skip_first_frames | 0 / 0 | 0 / 0 |
| Load Video: select_every_nth / format | 1 / None | 1 / None |
| VACE Extend: extend_from_idx | -1 | -1 |
| VACE Extend: context_frames | 24 | 16 |
| VACE Extend: new_frames | 57 | 65 |
| WanVaceToVideo: strength | 1.0 | 0.85 |
| WanVaceToVideo: batch_size | 1 | 1 |
| ModelSamplingSD3: shift | 8 | 8 |
| KSampler: seed / behavior | 961 / fixed | 961 / fixed |
| KSampler: steps / CFG | 30 / 5.0 | 30 / 5.0 |
| KSampler: sampler / scheduler | uni_pc / simple | uni_pc / simple |
| KSampler: denoise | 1.0 | 1.0 |
| New-only: batch_index / length | 25 / 56 | 17 / 64 |
| Create Video (both): FPS | 16 | 16 |
| Save Video: format / codec | MP4 / H.264 | MP4 / H.264 |

Both audio inputs stay disconnected. The forward-motion settings are a proposed test, not a verified improvement. To isolate causes, start with the new prompts only, then change context, then strength.

VACE dimensions must be multiples of 16; context is a multiple of 4; new_frames = 4n+1. Total frames = context + new. For this graph at extend_from_idx=-1, retaining the entire original, use batch_index = context+1 and length = new_frames-1. The selected boundary frame itself is not included in the context; check the join visually. If using an earlier boundary, trim the source at that boundary before joining and recheck the indexing. See [VACE Extend code](https://github.com/stuttlepress/ComfyUI-Wan-VACE-Prep/blob/main/vace_extend.py).

## Prompts

**Positive:** The same travelers walk forward away from the stationary camera, backs facing the viewer, toward the distant mountains. Their feet advance along the winding path toward the upper-right vanishing point; their silhouettes gradually become smaller. Independent natural walking cycles, stable character count, clothing, backpacks and spacing. Preserve the original painterly brushwork, blue mountains, warm sky, lighting and landscape. Slowly drifting clouds and mountain mist, subtle celestial glow, gentle grass movement, and individual shadows following each traveler. Continuous peaceful animation, fixed composition.

**Negative:** Backward walking, moonwalking, moving toward the viewer, increasing character size, sliding feet, walking in place, camera movement, zoom, missing or new characters, merged characters, changing clothing, extra limbs, merged shadows, flicker, abrupt color shifts, landscape distortion, frozen atmosphere, photorealism, 3D rendering, text, subtitles, logos, watermarks, scene cuts.

## What to tinker with (in order)

| Setting | Try | Why |
|---|---|---|
| Source ending | Choose an earlier forward-moving segment if needed | Avoid teaching VACE backward motion. |
| Prompt | Explicit away-from-camera direction and shrinking silhouettes | Prioritize the intended movement. |
| Context | 8, 16, 24, 32 frames | Less can loosen unwanted motion; more can improve continuity. Keep total at 81 initially. |
| Strength | 1.0, 0.9, 0.85 | Lower may give prompt more influence but reduce artwork fidelity. |
| Seed | 961, then a few different seeds | Compare motion alternatives at identical settings. |
| Steps / CFG | 20-40 / 4-6 | Quality and prompt influence; more is not always better. |
| Resolution | 768x432 first; 1024x576 experimental | Higher detail, more VRAM; 1.3B is primarily a 480p-class model. |
| Length | 49 or 81 total frames initially | Shorter sequences can help memory use and reduce drift. |

Keep a fixed seed while testing one variable. If OOM, shorten the sequence or lower resolution; do not change playback FPS to fix GPU memory. Monitor with `nvidia-smi -l 1`. If backward walking persists, consider first/last-frame or pose guidance, not simply more sampling steps.

## Final export (not configured yet)

Accept only clips with correct direction, stable artwork and a smooth seam. Join the source and approved extensions, use motion interpolation (e.g. RIFE) to 60 FPS at unchanged speed, upscale to 3840 x 2160 (e.g. a suitable Real-ESRGAN model), then encode silent MP4 using FFmpeg. For 16-to-60 FPS, use timestamp-aware resampling after interpolation if the interpolator only supports integer factors. Do not just set Create Video to 60 FPS. RIFE/upscaling are optional additional installations; they do not generate new scenes. Inspect for interpolation artifacts and verify resolution/FPS/audio before export.
