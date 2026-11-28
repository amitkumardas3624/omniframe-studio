# Kinetic head edit

Cut a talking-head video into a highlight reel in the style of the
kinetic-type template (examples/kinetic-type-railway): a flat green field,
heavy condensed caps in dark teal, a pink underline stroke, and a logo lockup
at the end.

Each shot opens on a green word card; the words in SEGMENTS are placeholders
for the real beats of the talk. The audio is cut to the same beats, so the
speech and the picture stay together.

## Run it

```powershell
python examples/kinetic-head-edit/edit_kinetic_head.py
```

Set SOURCE to the video to edit. The script writes the picture frames to
`out/kinetic-head/frames/`, cuts the audio in one pass, encodes with the
OmniFrame compositor and muxes the result to
`out/kinetic-head/kinetic-head-edited.mp4`.