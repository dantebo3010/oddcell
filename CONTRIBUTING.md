# Contributing

- `src/pythonpath/oddcell_rules.py` decides what is odd. It is plain Python and knows nothing about LibreOffice.
- `src/oddcell.py` reads the sheet and shows the window.

The rules can be tested without LibreOffice:

```
pip install pytest
python -m pytest tests/test_rules.py
```

A new rule needs a test that finds the mistake, and one with a similar sheet that is fine. A false alarm costs more trust than a missed cell.

To try the extension, zip the contents of `src` into `oddcell.oxt` and run `unopkg add --force oddcell.oxt`. `tests/office.sh` does this and then uses it like a person would. It needs Linux and a screen, for example `xvfb-run`.
