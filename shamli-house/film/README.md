# The one-minute film of the house

This draws a 60-second film of the house, 4:3, with sound: dawn over the street, in at the gate to the baithak, the first floor and stairs, monsoon, evening, then Diwali night. It is all ordinary code. It needs no AI and no internet once it is set up, and it uses the processor, not the graphics card.

## Once, on a new Mac

```
xcode-select --install          # the C compiler (skip it if you have it)
brew install ffmpeg             # makes the video file; Homebrew is at https://brew.sh
git clone --depth 1 https://github.com/gaursagar21/gaursagar21.github.io.git
```

You also need Python 3.9 or newer (`python3 --version`).

## Run it

```
cd gaursagar21.github.io/shamli-house/film
./run.sh preview                # start here: small and grainy, but the whole minute
./run.sh hd                     # 1440 x 1080, the one to share
./run.sh best                   # 1920 x 1440, smoother edges, about 4 times the work of hd
```

The video lands in this folder as `shamli-film-preview.mp4`, `shamli-film-hd.mp4` or `shamli-film-best.mp4`.

- The first run puts numpy, scipy and Pillow in a private `.venv` folder here, then works out the light. The light is done once and used by all three sizes.
- It shows how many minutes are left. Keep the Mac plugged in with the lid open.
- You can stop it with Ctrl-C and run the same command again: it carries on from where it was.
- Time: `hd` is about 2 hours of work for one core of a cloud machine, spread over all your cores. On an M4 Pro I would guess 10 to 20 minutes, and about an hour for `best`. Neither has been timed on a Mac.
- Memory: about half a GB per process, one process per core, and fewer if the Mac has little memory.

## Change things

| What | Where |
|---|---|
| Camera paths, shot times, sunlight, rain, exposure | `shots.py` (notes at the top) |
| Words on screen, and when they show | pictures in `cards/` (white on black, 2880 x 2160) and `CARDS` in `build_film.py` |
| Music, rain and thunder | `music.py` (its times are separate from `shots.py`) |
| Picture size and smoothness | `SIZES` in `build_film.py` |
| Fireworks, flames, raindrops | `film.c` |

Only the parts that changed are drawn again, except after a change to `film.c`, which redraws everything.

The house itself is a copy taken on 27 December 2026, packed in `scene/`. Later changes to the house page do not reach the film.

## If something goes wrong

- **The Mac becomes slow or runs out of memory:** `JOBS=6 ./run.sh hd` uses fewer processes.
- **pip can't find a package:** delete `.venv`, install a newer Python (`brew install python`) and run again.
- **Anything odd in the picture or a failed light step:** delete the `work` folder and run again.
- **Too big for WhatsApp:** `ffmpeg -i shamli-film-hd.mp4 -c:v libx264 -b:v 1900k -maxrate 3M -bufsize 6M -preset slow -c:a aac -b:a 128k small.mp4` makes a copy of about 15 MB.
