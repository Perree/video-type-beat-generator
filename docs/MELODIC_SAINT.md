# Melodic Saint — Dropbox → YouTube

Independent channel. No BeatStars credentials, catalog or worker changes. All media belongs to the existing Dropbox folders:

- Beats: `/Music Production Stuff/AI Beats - Pro` (since 2026-12-04; beats may sit in nested folders at any depth, stems folders are ignored). `payhip_links.json` stays in `/Music Production Stuff/AI Beats - Testing`.
- Backgrounds: `/Soft Projects/Type Beat Generator/contenido/canales/melodic-saint/fondos`
- State: `/Soft Projects/Type Beat Generator/datos/melodic-saint.json` (created only when a live upload is reserved).

MP3 filename: `Name_132bpm_F#Major_prod_melodicsaint.mp3`; the metadata is read rather than inferred from audio. The catalog reloads every run and ignores malformed filenames, other formats and exact duplicate content hashes. Every resource completes a cycle; new files receive priority; repeats across a cycle boundary are avoided when possible. Separate deterministic reshuffles reduce duplicate combinations. A catalog of one beat can still run every day.

Intro: 9 seconds of original synthetic dial tones/ringing/disconnection (10 variants), black frame with a rotating phrase (30), followed by the complete unmodified beat audio apart from normal video AAC encoding. All backgrounds are center-cropped without stretching into 1080×1080, padded by exactly 420 black pixels on each side to 1920×1080. Thumbnail uses the same frame.

## Test locally

```powershell
python -m pytest scripts/smoke_melodic_saint.py -q
python scripts/melodic_saint_run.py --output exported_videos/melodic_saint_pilot.mp4
```

The default mode downloads and renders without upload or state writes. Requires accessible FFmpeg/ffprobe and Dropbox worker credentials (`BEAT_DROPBOX_APP_KEY` and `BEAT_DROPBOX_REFRESH_TOKEN` or the existing desktop keyring). The second command uses real files; do not mistake the fake-media smoke tests for a successful complete video render.

## Connect and pilot

Import the Google desktop OAuth client configuration into the application's Conexiones if absent, then run:

```powershell
python scripts/melodic_saint_run.py --connect
python scripts/melodic_saint_run.py --check
python scripts/melodic_saint_run.py --private-pilot
```

Choose the Melodic Saint channel in Google's consent screen. Only an OAuth result labeled exactly Melodic Saint with a channel ID is saved, and every upload then verifies both. `tokens/melodic-saint.json` and `tokens/melodic-saint.identity.json` are ignored by git. A pilot is private with no publication date and no rotation-state write.

Tags rotate by publication date (`core/melodic_saint_tags.py`): three fixed tags plus ten from a 23-tag bank, and one fixed hashtag plus two from seven. The same list fills the YouTube tags and the "Tags (ignore)" line.

In the title only one word changes by date: "Love" rotates through Love, Sad, Lost, Pain, Dark, Emo. Everything else keeps the approved format (user request, 2026-12-04).

## Spacing between repeats (2026-12-23)

A beat does not come back until half of the sellable catalog has gone out (12 publications with 24 beats), including across the end of a cycle. New beats still go first and every beat still appears once per cycle. Videos already scheduled were not changed.

## Titles when a beat repeats (2026-12-23)

The first publication of a beat keeps its own name. When the same beat (same content hash or same name) is published again, the title takes a name from `core/melodic_saint_names.py` (335 original names) that the channel has never used and that is not the name of any current beat. The state entry keeps it in `title_name`; entries without that field are read as before. The description adds `🎧 Original beat name: <name>` under the purchase links so the buyer finds the Payhip product. Title format, mood word and tags are unchanged.

The choice is deterministic. Every run prints `names_left`; when the bank runs out the channel does not stop, it reuses the bank name used longest ago, so add names before it reaches zero (about one per day once every beat has been published).

Catalog on 2026-12-23: 24 of 24 MP3s sellable (September Ache, Nobody Calls Anymore, Last Call Again and Moonlit Voicemail added after checking their public pages).

## Cloud deployment

`.github/workflows/melodic-saint-daily.yml` has a dry-run default for manual invocation, an optional private pilot, and a daily 07:17 Argentina check gated by repository variable `MELODIC_SAINT_ENABLED=true`. Publication is daily at 10:00 Argentina (changed from every three days on 2026-12-04), anchored to 2026-12-05, with a two-day scheduling buffer. Live mode requires all profile gates and the verified OAuth channel. The user approved the pilot/metadata and local publication flag on 2026-12-04; the workflow remains undeployed until Git and credentials are available.

## Metadata and Payhip handoff

The title retains `[FREE] Juice WRLD x Guitar Type Beat -` followed by the beat name in Unicode bold script and the Love/Chill SEO suffix, shortened as needed to fit 100 characters. The description includes the product URL, intended non-profit terms, actual intro/beat timestamps (0:00 and 0:09), filename BPM/key, original descriptive copy, tags and hashtags. No Instagram or email. Do not publish until licensing is confirmed; no outro timestamp is invented.

BeatOps writes `/Music Production Stuff/AI Beats - Testing/payhip_links.json` with the schema `{"version":2,"store":"https://payhip.com/MelodicSaint","products":{"<Dropbox content_hash>":{"content_hash":"<same hash>","product_url":"<verified https://payhip.com/b/... URL>","commercial_rights_confirmed":true,"status":"ready","visibility":"publicly_accessible","sale_link_verified":true,"verification_method":"manual_seller"}}}`. The worker reloads it each run, checks the correct store, and uses the hash of the actual file (stable if renamed), never a guessed link. Only verified, distinct, purchasable product URLs with individual commercial rights and an explicit verification method (`manual_seller` or `automated_public`) are eligible in live mode. Beats without one remain available for private previews with a pending marker. On 2026-12-04 the catalog was created in Dropbox with the two existing seller-dashboard links (Fading Memories and Never Coming Back) in status observed only; neither is ready or eligible for public rotation. Five other MP3s have no registered product. See BeatOps `docs/PAYHIP_MELODIC_SAINT.md` for its separate Chrome profile, calibration and manual link workflow while Payhip blocks automation.

Set the repository secret `MELODIC_SAINT_YT_TOKEN_JSON` from the authorized token file and variable `MELODIC_SAINT_CHANNEL_ID` from the verified identity; never paste secret contents into chat or commit them. The secret and variable live in the `kit-weekly` environment, which also provides the Dropbox worker secrets (`KIT_DROPBOX_*`). Consider total YouTube quota shared with other channels before activation. The background fades in from black for 3 seconds at 0:09; audio and intro duration are unchanged. A product with explicit `public_metadata_matches_local=false` is withheld from public rotation until corrected.

A live run reserves its date in Dropbox using CAS *before* uploading. A confirmed upload records the ID and clears the reservation. If the response or state write is lost, `pending` intentionally blocks subsequent live uploads until YouTube Studio and the state are reconciled. Do not clear it blindly or rerun an uncertain upload.

## Status (2026-12-04)

Catalog checked through authenticated Dropbox connector: six named MP3s, 30 JPG backgrounds. Local SDK credential unavailable; Google OAuth client absent in the current executor; GitHub CLI login invalid; FFmpeg installation not accessible from this executor. No live upload, schedule, token or remote state has been created. Local source and smoke tests only.

Update 2026-12-04: The seller confirmed commercial rights for the current seven MP3s and correct public purchase availability of the two existing products at USD 29.99. Their catalog entries are now ready with manual_seller verification. Public YouTube publication and metadata gate remain disabled; no video was uploaded.

Activated 2026-12-04: channel connected and verified, private pilot passed, `MELODIC_SAINT_ENABLED=true` (repository-level variable, since job conditions cannot read environment variables). First video scheduled for 2026-12-05 10:00 Argentina. Earlier status paragraphs above are historical.

## PAUSED (2026-12-04)

The user is remaking the beats (the current seven are wrong). `MELODIC_SAINT_ENABLED=false` and the workflow is disabled manually (the watchdog ignores it). The video uploaded for 2026-12-05 (67kmSszG8-g) must be unscheduled by hand in YouTube Studio: the app token cannot edit videos.

To resume, only when the user asks: replace the old MP3s in the Dropbox beats folder with the new ones, with their `payhip_links.json` entries; confirm commercial rights for the new files; run a dry-run; then `gh workflow enable melodic-saint-daily.yml` and `gh variable set MELODIC_SAINT_ENABLED --body true`.

## RESUMED (2026-12-05)

The pause above is over. Six new beats from `AI Beats - Pro` are live, daily at 10:00 Argentina: 2026-12-05 (Still Here), 06 and 07 already scheduled. The old 2026-12-05 upload (67kmSszG8-g) was removed from the rotation state. Still Here's Payhip page says 140 BPM but the audio measures 136 (as the filename); included at the seller's request, page to be corrected.

Thumbnails (channel verified 2026-12-05): every upload sets the still frame, never the black intro (`core/melodic_saint_thumb.py`). If YouTube rejects it, the state entry keeps `thumbnail_ok: false` and later live runs retry without re-uploading.

AI disclosure (2026-12-10): every upload from now on is sent with `containsSyntheticMedia` (YouTube declaration only; the description does not mention it). Videos uploaded before were not changed.

## Promos rotativas

`promos` en `config/melodic_saint.json`: desde `start`, cada publicación toma el siguiente paso de
`cycle` (2x1 → nada → 50 % → nada → `WELCOME20` → nada) y lo pone debajo del link de compra.
Los textos solo anuncian: la venta cruzada del 50 % y el cupón se manejan en Payhip (Marketing) y
siguen activos todos los días; si se cambian o borran allá, hay que cambiar el texto acá.
El 2x1 se entrega a mano. Nunca configurar un 100 % en Payhip: la descarga gratis también lo activa.
