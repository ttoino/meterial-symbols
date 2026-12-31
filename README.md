# Meterial Symbols

A [Material Symbols](https://github.com/google/material-design-icons) compatible font for all your meter/progress needs!

Have you ever wished your icons could be more granular?
Sure, you have battery icons for 0%, 10%, 20%, etc., but there are 100 possible values, creating 100 different icons is just cumbersome.

Meterial solves this by using variable fonts!
A single icon can support potentially infinite progress values seamlessly.

## Usage

Simply include the font in your project as you would any other font.
TrueType and WOFF2 files are provided.

Code-points for different icons can be found in [the symbols file](src/meterial_symbols/data/symbols.json).
Alternatively, you can use equivalent Material Symbols code-points from [Google Fonts](https://fonts.google.com/icons).
For example: the `battery` icon can use `U+FF000`, or the code-points for `battery_full`, `battery_0_bar`, `battery_1_bar`, etc., from Material symbols.

### Axes

The font exposes five variable axes:

| Axis   | Range   | Default | Description  |
| ------ | ------- | ------- | ------------ |
| `FILL` | 0–1     | 0       | Fill         |
| `GRAD` | −50–200 | 0       | Grade        |
| `opsz` | 20–48   | 24      | Optical size |
| `wght` | 100–700 | 400     | Weight       |
| `PGRS` | 0–100   | 0       | Progress     |

Use `font-variation-settings` to set any of them; omitted axes use their default values.

### Web example

#### Material Symbols

Here's how you would show a battery value in an icon using Material Symbols, you need to define all usable icons and a function to choose the correct one based on the battery value.

```html
<span class="battery">
    <!-- Defined in script -->
</span>

<script>
    const BATTERY_ICONS = [
        "battery_0_bar",
        "battery_1_bar",
        "battery_2_bar",
        "battery_3_bar",
        "battery_4_bar",
        "battery_5_bar",
        "battery_6_bar",
        "battery_full",
    ];

    const iconRange = (icons, value, min = 0, max = 100) => {
        value = (value - min) / (max - min) * (icons.length - 1);
        value = Math.min(Math.max(Math.floor(value), 0), icons.length - 1)
        return icons[value];
    };

    const battery = document.querySelector(".battery");
    battery.textContent = iconRange(BATTERY_ICONS, batteryValue);
</script>

<style>
    .battery {
        font-family: 'Material Symbols';
    }
</style>
```

#### Meterial Symbols

Using Meterial is much simpler, you just need to change the `PGRS` axis on the font! Everything else is taken care of for you.

```html
<span class="battery">&#xFF000;</span>

<script>
    const battery = document.querySelector(".battery");
    battery.style.setProperty("--battery", batteryValue);
</script>

<style>
    .battery {
        font-family: 'Meterial Symbols';
        font-variation-settings: 'PGRS' var(--battery);
    }
</style>
```

## Development

Meterial uses Python and [fonttools](https://github.com/fonttools/fonttools) to generate the font.
The project uses [uv](https://docs.astral.sh/uv/) for dependency management.

### Building

To generate the fonts, run:

```shell
uv run python -m meterial_symbols
```

This will create a `dist` folder with a `.ttf` and a `.woff2` file.

### Verification

This repository uses ruff and pyright to check the code.
You should run these tools before pushing your code, to keep the coding style consistent.

```shell
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```

### Adding new symbols

To add new symbols, add a new object to the array in [`symbols.json`](src/meterial_symbols/data/symbols.json), and a new directory with the appropriate name in [`symbols`](src/meterial_symbols/data/symbols).

The JSON fields are validated by `parse_symbol()` in [`font_generator.py`](src/meterial_symbols/font_generator.py); in short:

- the `name` parameter can be anything you want, but should be somewhat descriptive;
- the `codepoints` parameter defines the code-points that should represent this icon, in hex format. The custom code-point is allocated from Supplementary Private Use Area-A: currently `U+FF000`–`U+FF009` (next free `U+FF00A`); Material Symbols code-points are aliases for the same symbol (clients still set `PGRS` to choose the state);
- the `ligatures` parameter defines the ligatures that should represent this icon;
- the `_.svg` file has the SVG path definition for the default version of the icon (at the default values of all axes). It should fit in a 960x960 square;
- the remaining master files are named `TAG=VALUE.svg` (or comma-separated overrides like `PGRS=100,FILL=1.svg`) to set the axes that differ from their defaults. Missing axes use their default value. If a symbol varies on an axis, its masters must cover both ends of that axis;
- all SVG masters for a symbol must be compatible, by having the same number of contours, points, and point flags in the same order;

## Planned features

- Ligature support: not implemented yet.
- Support for all of Material Symbols' styles; currently only *Outlined* is supported.
- Improve `battery_charging`, maybe using `COLR` tables.
