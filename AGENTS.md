# Working in this repository

Read app/README.md and docs/SKILLS.md first. Modify role prompts in app/crew.py and regenerate the guides with python scripts/skills.py. Preserve relative Go embed paths, upstream licenses and asset hashes.

Run python -B -m unittest discover -v from app. Use temporary project storage, synthetic voices and mocked channels. Never run live uploads in tests. Require permission for voice samples and fresh approval for changed proofs. Document new downloads, fallback behavior and hardware assumptions.
