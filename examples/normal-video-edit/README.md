# Edit a normal video with the OmniFrame pipeline

A demonstration that the pipeline is not only a template renderer: it cuts a
real talking-head video into a produced edit.

## What the edit does

- **Hook card.** A title card in our own type opens the piece, before the first
  word of the source.
- **Jump cuts on a beat grid.** The source is cut into shots on a two second
  grid, so the dead air between takes is dropped rather than kept.
- **Punch in.** Some shots are scaled up and cropped so the edit has rhythm.
- **Lower third.** The channel name sits over the first live shot.
- **A light grade.** Contrast and saturation are lifted so the cut reads as
  produced rather than raw.
- **End card.** Our mark and line close the piece.
- **The audio is cut to the same beats** and muxed back, so this is a real edit
  of the original, not a re-encode of the same timeline.

## Run it

```powershell
python examples/normal-video-edit/edit_normal_video.py
```

The source path is set in the script (`SOURCE`). The script writes its frames
under `out/edit/frames/`, cuts the audio in one ffmpeg pass, encodes the
picture with the OmniFrame compositor and muxes the result to
`out/edit/normal-edited.mp4`.
