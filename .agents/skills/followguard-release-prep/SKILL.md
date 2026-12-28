---
name: followguard-release-prep
description: Klargør FollowGuard lokalt til udgivelse. Gennemgå ændringerne, vælg versionen, skriv udgivelsesnoter, kør tests og byg en valideret ZIP.
---

# Lokal klargøring af FollowGuard

1. Læs [reporeglerne](../../../AGENTS.md) og [vejledningen til lokal klargøring](../../../docs/CURSEFORGE.md#prepare-a-release). Arbejd på en separat branch med de gældende release-tags tilgængelige.
2. Gennemgå ændringer i addon, ZIP og offentlig distribution siden seneste udgivelse. Sammenlign ZIP-filerne ved pakkeændringer, og medtag relevante ændringer til CurseForge-siden, som ejeren har oplyst. Brug patch til kompatible rettelser, minor til kompatible funktioner og major til brydende ændringer, også før 1.0.
3. Brug den committede TOC-version ved første udgivelse. Behold en allerede klargjort version, hvis den stadig dækker ændringerne. Registrér version, begrundelse, udgivelsesnoter og gennemgået indhold med `scripts/prepare_release.py`.
4. Kør release-policy, pakketjek og offline-tests på det klargjorte commit. Aflever den validerede ZIP med version og testresultater. Ejeren vælger udgivelseskanal og starter [publiceringen på `main`](../../../docs/CURSEFORGE.md#publish-and-recover).
