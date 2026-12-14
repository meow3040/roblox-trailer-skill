# roblox-trailer

A Claude Code skill that makes trailers for the Roblox game open in Roblox Studio. Claude stages and records every shot itself, so you don't record anything.

By default it makes two videos:

| | Style A: Hype | Style B: Clean showcase |
|---|---|---|
| For | YouTube, TikTok, ads | the video on the game page |
| Length | 40–48 s | 30 s |
| Look | shouted headlines, hit words, beat zoom, punches, light rays, coin rain, letter-by-letter logo | real first-person gameplay, small white captions, blurred end card with "Play free on Roblox" |

Both are 1920x1080, exactly 30 fps, H.264 + AAC, at −14 LUFS.

## Install

```powershell
git clone https://github.com/meow3040/roblox-trailer-skill "$HOME\.claude\skills\roblox-trailer"
```

## Requirements

- Roblox Studio with its MCP server connected to Claude Code
- Python 3 with `numpy` and `Pillow`
- `ffmpeg` and `ffprobe`

## Use

Ask Claude Code for a trailer for the game open in Studio, for example: "make a trailer for my game". The skill talks Hebrew by default. The text on screen is English.

## Files

| Path | What it is |
|---|---|
| `SKILL.md` | the whole pipeline: from exploring the game, through shot plan, directing, recording, retiming, compositing and audio, to encoding |
| `scripts/director.luau` | the director: camera, actor and props, run in the playtest client |
| `scripts/grab.py` | cuts the recorded segments using a magenta sync marker |
| `scripts/assemble.py` | retimes the cut segments to exactly 30 fps |
| `scripts/sheet.py` | builds contact sheets to check the frames |
| `scripts/comp.py` | adds captions, the dopamine layer (Style A) or the clean style (Style B), and the end card |
| `scripts/audio.py` | synthesizes the music and sound effects |
| `assets/example_trailer.json` | a Style A timeline (42 s) |
| `assets/example_clean_trailer.json` | a Style B timeline (30 s) |
| `references/pitfalls.md` | problems already met, each with its fix |

## License

MIT. See [LICENSE](LICENSE).
