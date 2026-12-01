# Contributing

1. Pick an issue scoped to one skill or fixture.
2. Create a focused branch and reproduce the issue with synthetic input.
3. Add an offline regression test before changing implementation.
4. Keep dependencies minimal and changes focused; never add secrets or client data.
5. Run `python -m unittest discover -s tests -v` and the relevant CLI examples.
6. Open a PR describing behavior, caveats, and test evidence. Keep licenses clean.
