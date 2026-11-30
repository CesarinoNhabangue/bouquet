# Voxel Bouquet

**Design your own 3D flower bouquet, built entirely from bricks: choose the flowers, colours, size, wrapping and bow, then add a tiny gift tag with your message.**

### ▶ [Open it in your browser](https://ghxfo.github.io/voxel-bouquet/): nothing to install

Works on computers, phones and tablets. Drag to turn the bouquet, tap **Design** to make your own, and **Write** to put your message on the tag. Prefer the desktop app? See [Quick start](#quick-start) below.

<p align="center">
  <img src="assets/hero.png" width="44%" alt="Voxel Bouquet, three-quarter view">
  &nbsp;
  <img src="assets/with-tag.png" width="44%" alt="Voxel Bouquet with a message tag">
</p>

<p align="center">
  <img src="assets/tag-closeup.png" width="90%" alt="Close-up of the message tag">
</p>

Every rose petal, leaf, stem, fold of paper and ribbon loop is made of square, stud-topped bricks on a single voxel grid, then rendered on the GPU with glossy plastic shading, soft shadows and ambient occlusion.

---

<p align="center">
  <img src="assets/gallery.png" width="100%" alt="Four different bouquets designed in the app">
</p>

## Features

- **Eight ready-made bouquets**: pick a preset such as *Classic Romance*, *Red Passion*, *Sunshine* or *Midnight* in one click.
- **Design your bouquet**: open the **Design** panel to choose the flowers, their colours, the size, the wrapping and the bow. The flowers are arranged for you automatically, so every combination looks balanced.
- **Fully 3D, real-time**: a genuine 360° rotation, not a flat image. Drag to turn it, scroll to zoom.
- **Brick-built flowers**: roses with stepped, layered petals, blossoms, tulips, daisies and lavender, plus buds, baby's breath and stepped leaves.
- **Your message on a tag**: press **Enter**, type a sentence, and it appears in raised pixel lettering on a tiny tag tied to the bow. The tag updates live as you type, and long messages wrap onto up to three lines.
- **Animated tag toggle**: press **Tab** and the tag unfurls from the knot with a gentle swing. Press it again and the tag shrinks away.
- **Pixel-art interface**: the whole interface uses the same block language as the bouquet, with pixel-icon tiles, brick colour swatches with studs, pixel headings and stepped corners.
- **Clean, unobtrusive controls**: a small clickable bar fades out when you're not using the mouse. The full control list is one click away.
- **Studio look**: a black background, soft key, fill and rim lights, glossy plastic highlights and real shadows.

---

## Presets

<p align="center">
  <img src="assets/presets.png" width="100%" alt="The eight preset bouquets">
</p>

Open **Design** → **Presets** and tap a bouquet. Each preset tile is a little pixel-art bouquet drawn from that preset's own flowers, colours, wrapping and bow. You can start from a preset and then change anything you like.

## The Design panel

<p align="center">
  <img src="assets/design-panel.png" width="90%" alt="The Design panel">
</p>

Click **Design** on the bar (or press `D`). The panel has four tabs, **Presets**, **Flowers**, **Wrapping** and **Bow**. Every option is a little pixel-art tile drawn in the colours you've chosen, and every change rebuilds the bouquet in a second or two while it keeps turning.

| Option | Choices |
|---|---|
| **Presets** | Classic Romance, Red Passion, Sunshine, Lavender Dream, Spring Garden, Peach Blush, Midnight, Bridal White |
| **Flowers** | Roses, Blossoms, Tulips, Daisies, Lavender (mix as many as you like), plus Baby's breath on/off |
| **Flower colours** | Each flower kind gets its own colour: Mixed pinks, Pink, Blush, Dusty pink, Red, Deep rose, Peach, Yellow, Ivory, White, Lilac, Purple |
| **Colour intensity** | A slider from soft pastel to vivid |
| **Bouquet size** | Small, Medium, Large, Huge. Bigger bouquets get more rings of flowers |
| **Wrapping** | None, Paper (folded sheets), Cone, Ruffle |
| **Wrapping texture** | Plain, Two-tone, Stripes, Dots, Speckle |
| **Wrapping colour** | Cream, Blush, Dusty pink, Kraft, White, Black, Sage, Lilac, Navy, Burgundy |
| **Ribbon & bow** | None, Band, Bow, Grand bow, in Rose, Red, Pink, Ivory, Gold, Black, Sage, Lilac or Navy |

**Surprise me** picks a random design, and **Reset** brings back the original bouquet.

<p align="center">
  <img src="assets/brick-detail.png" width="49%" alt="Brick and stud detail">
  <img src="assets/interface.png" width="49%" alt="The interface">
</p>

---

## Quick start

### 1. Install Python (once)
Download it from **[python.org/downloads](https://www.python.org/downloads/)**.
On Windows, tick **"Add python.exe to PATH"** during setup.

### 2. Download Voxel Bouquet
**[⬇ Download the ZIP](https://github.com/ghxfo/voxel-bouquet/archive/refs/heads/main.zip)** and unzip it.

### 3. Open it
| Windows | Mac |
|---|---|
| Double-click **`run_windows.bat`** | Double-click **`run_mac.command`** <br><sub>If your Mac blocks it: right-click → **Open** → **Open**</sub> |

The first launch installs what it needs (about a minute). After that it opens straight away.

<details>
<summary><b>Prefer the terminal?</b></summary>

```bash
pip install -r requirements.txt
python voxel_bouquet.py
```

Options:

```bash
python voxel_bouquet.py --text "HAPPY BIRTHDAY *"   # start with your message
python voxel_bouquet.py --no-tag                     # start without the tag
python voxel_bouquet.py --speed 30                   # rotation speed (degrees per second)
python voxel_bouquet.py --size 1600x1000             # window size
python voxel_bouquet.py --maximized                  # or --fullscreen
```
</details>

---

## Controls

| Action | Mouse / bar | Key |
|---|---|---|
| Design the bouquet | **Design** | `D` |
| Write your message | **Write** | `Enter` |
| Show / hide the tag | **Tag** switch | `Tab` |
| Close-up of the tag | **Close-up** | `C` |
| Turn the bouquet | drag | |
| Zoom | scroll | |
| Reset the view | double-click | `0` |
| Pause / play | ❚❚ | `Space` |
| Slower / faster | − / + | `←` / `→` |
| Reverse direction | ↻ | `R` |
| Fullscreen | ⛶ | `F` |
| Maximise window | | `M` |
| Smaller / bigger window | | `[` / `]` |
| Shadows on / off | | `S` |
| All controls | **?** | `H` |
| Quit | close the window | `Q` |

**Messages** can use letters, numbers, spaces and `- . , ! ? ' & +`. Type `*` to draw a heart ❤. Messages can be up to 40 characters long.

---

## Customising

All the settings live in the **PARAMETERS** section at the top of [`voxel_bouquet.py`](voxel_bouquet.py):

| Setting | What it changes |
|---|---|
| `DEFAULT_DESIGN` | The bouquet the app opens with (and what **Reset** returns to) |
| `PRESETS` | The ready-made bouquets. Add your own with `_preset(...)` |
| `FLOWER_COLORS`, `WRAP_COLORS`, `BOW_COLORS` | The colours offered in the Design panel |
| `TAG_DEFAULT_TEXT` | The message shown when the app opens |
| `ROTATION_SPEED_DEG` | Default rotation speed |
| `START_WITH_TAG` | Whether the tag is shown at start |
| `STATIC_PALETTE` | Greens, flower centres and the tag colours |
| `WINDOW_SIZE`, `FILL_FRACTION` | Window size and how much of it the bouquet fills |
| `TAG_PIXEL`, `TAG_MAX_WIDTH` | Size of the tag and its lettering |
| `SHADOW_MAP_SIZE`, `MSAA_SAMPLES` | Quality settings (lower them for older computers) |

---

## How it works

1. **Voxel grid**: the bouquet lives in a 3D grid of about 700,000 cells. Each cell is either empty or holds one coloured brick.
2. **Shapes from mathematics**: every part is described by a geometric rule, and each cell that satisfies the rule gets a brick:
   - **Stems**: every flower has its own stem. Each one curves from the flower head to its own spot in the bundle at the ribbon tie, then runs straight down, like a hand-tied bouquet.
   - **Placement**: flowers sit in evenly spaced rings on an invisible dome, placed with *spherical coordinates* and tilted outward with *rotation matrices*. The number of rings and flowers follows from the dome's size and the arc length between flowers, and the chosen kinds are spread around the rings in rotation.
   - **Roses**: these use *polar coordinates*. The petal rings widen along a *parabola*, and *modular arithmetic* splits each ring into separate petals.
   - **Leaves and ivory blooms**: leaves follow a *sine* profile, and ivory petals are *ellipses*.
   - **Wrapping**: the wrap is a *cone* with a gentle quadratic flare. Folds, ruffles and the slanted cone rim are *sine waves* around it, and stripes, dots and speckles are patterns in the angle and height around the cone.
   - **Colours**: each flower colour is turned into a five-tone ramp (dark centre to pale tip) in *HSV colour space*, and the intensity slider scales its saturation.
3. **Meshing**: only visible brick faces are kept. Neighbouring bricks are paired into 1×2 bricks in a running bond, studs are added to exposed tops, and each corner is shaded by *ambient occlusion*.
4. **Rendering**: the GPU draws the bouquet with Blinn-Phong plastic shading, Fresnel reflections, a 2048² *shadow map* and 4× MSAA. About 60 times a second the model turns by *speed × time*.
5. **Design changes** are built in a separate helper process, so the window keeps turning smoothly while the new bouquet is assembled.
6. **The tag**: each character is a 5-row pixel glyph turned into raised micro-bricks. The tag is rebuilt instantly whenever the text changes, and its toggle animation is a scale ease with a damped pendulum swing.

Built with **Python**, **[ModernGL](https://github.com/moderngl/moderngl)** (OpenGL 3.3), **[pygame-ce](https://github.com/pygame-community/pygame-ce)** and **NumPy**.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Failed to build 'pygame'` | Install **`pygame-ce`** instead: `pip install pygame-ce`. The launchers already do this. |
| `python` is not recognised (Windows) | Reinstall Python and tick **"Add python.exe to PATH"**, or use the `run_windows.bat` launcher. |
| Black window, or it closes immediately | Update your graphics driver. The app needs OpenGL 3.3. |
| Low frame rate | Press `S` to turn off shadows, or lower `SHADOW_MAP_SIZE` / `MSAA_SAMPLES`. |

---

<sub>Voxel Bouquet is an independent fan project. It is not affiliated with, sponsored by or endorsed by the LEGO Group. LEGO® is a trademark of the LEGO Group.</sub>
