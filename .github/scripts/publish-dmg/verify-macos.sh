#!/usr/bin/env bash
# Optional local check: verify each dist/Blowhorn-*-mac-*.dmg for image
# integrity, code signature, Gatekeeper assessment and stapled notarization.
# macOS only. Not part of publish-dmg.yml; signing, notarization and stapling
# already ran when the DMG was built. Run with: make dmg-verify
set -euo pipefail
for dmg in dist/Blowhorn-*-mac-*.dmg; do
  hdiutil verify "$dmg"
  codesign --verify --verbose=2 "$dmg"
  spctl --assess --type open --context context:primary-signature --verbose=2 "$dmg"
  xcrun stapler validate "$dmg"
done
