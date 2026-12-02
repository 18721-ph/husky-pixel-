# Asset integrity

approved-assets.json records the approved visual baseline. The pre-existing frozen baseline also covers original animation.py, renderer.py and behaviour.py. verify_frozen.py compares all 126 frozen files and the packaged copies. Additive files live outside assets/ and their loader verifies every SHA-256 before registering the new clip. No original sprite, rendering implementation or animation manifest is replaced. See visual-verification.json for the final package check (file naming is determined by the verification tool).
