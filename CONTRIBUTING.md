# Contributing to fantech-linux

Thanks for helping. This project is early and safety-focused. Read this page before
you open a change.

## The short rules

1. Do not invent USB IDs, protocols or commands. Every device fact needs a public
   source.
2. Do not add code that writes to a device until a documented source or capture proves
   the command and a hardware test confirms it.
3. No firmware flashing, no DFU, no bootloader commands.
4. Do not install or change udev rules, drivers or system settings from the tool.
5. Keep the core dependency-free (Python 3.11+ standard library). Optional
   dependencies belong to optional backends.
6. Do not claim testing that did not happen. Say what you ran and on which model.

## Development setup

```sh
git clone <your-fork-url> fantech-linux
cd fantech-linux

# run from source
PYTHONPATH=src python3 -m fantech_linux list

# or install in a venv
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
fantechctl scan
```

## Checks

Run these before you send a change:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
PYTHONPATH=src python3 tools/validate_data.py
```

Tests must not need real hardware. Use `make_fixture()` from
`tests/test_detection.py` to build a synthetic sysfs tree.

## Adding a device

See [docs/device-database.md](docs/device-database.md) for the TOML format,
verification levels, evidence checklist and conflict handling.

Summary:

- one TOML file per USB ID in `src/fantech_linux/data/devices/`;
- file name matches the ID (`258a-0027.toml`);
- at least one public source URL;
- use `confirmed` only when a public source shows the exact ID;
- use `community-reported` for community claims, and keep both sides of a conflict.

## Reporting a Fantech device you own

Run the read-only report script and attach the output to an issue:

```sh
./tools/collect_hardware_info.sh > fantech-report.txt
```

Check the file for serial numbers or personal data before you post it. The script
needs no `sudo`, opens no `/dev/hidraw` node and changes nothing.

Ideas for useful reports:

- `lsusb -v` output for the device (descriptors only);
- the output of `fantechctl scan`;
- what works out of the box (mouse movement, keyboard, audio, volume keys);
- what the vendor Windows software can change that Linux cannot.

Do not attach firmware files or vendor software.

## Code style

- Python 3.11+, standard library first. Type hints on public functions.
- Small modules with one job. Keep device I/O out of the CLI and the database layer.
- Comments should explain safety-relevant behavior.
- No auto-formatter is required yet; match the style of nearby code.
- Tests use `unittest`. Do not add a test framework dependency.

## Documentation

Update the docs when behavior or knowledge changes:

- `docs/research.md` - public support findings;
- `docs/feasibility-report.md` - features, architecture, roadmap;
- `docs/device-database.md` - data and evidence rules;
- `README.md` - user-facing commands and device table.

## License

By contributing you agree that your contributions are licensed under
GPL-3.0-or-later. Do not paste code from another project unless its license is
compatible and you keep the attribution.
