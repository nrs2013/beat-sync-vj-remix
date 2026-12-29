> **旧版（控え・読むだけ）。今の正本は [nrs2013/codex-skills](https://github.com/nrs2013/codex-skills) の main（記憶は nrs2013/nomura-hokanko の枝 kioku）。ここを読んで仕事をしない。2026-12-29**

# Beat Sync VJ Remix

An Agent Skill that turns a folder of existing video loops into varied,
BPM-synchronized VJ material with local FFmpeg processing. No paid video
generation API is required.

The mixer changes source assignment and effect family by musical position. Its
initial bank includes Screen, Difference, Multiply, Hard Light, Exclusion,
luma-key-style mixing, displacement, temporal echo, RGB glitch, edge layers,
quadrants, mirrored kaleidoscope, stripes, and nested frames.

## Install

After publishing this repository, install the skill with:

```bash
npx skills add nrs2013/beat-sync-vj-remix --skill beat-sync-vj-remix -g -y
```

For a local checkout:

```bash
npx skills add "/absolute/path/to/beat-sync-vj-remix-repo" --skill beat-sync-vj-remix -g -y
```

Requirements: Python 3.9 or newer, FFmpeg, and FFprobe.

## Example request

> Use the clips in this folder to make a 30-second VJ at 135 BPM. Use aggressive
> geometric mixing, black/white/red only, and make every bar feel different.

The skill creates a deterministic render plan, scene segments, an H.264 output,
a validation report, and a contact sheet. User footage and rendered videos are
excluded from Git by default.

## License

MIT. See [LICENSE](LICENSE).
