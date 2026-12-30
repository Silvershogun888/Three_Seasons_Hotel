# Three Seasons Hotel Explorer · P02

The local React Three Fiber viewer opens on the ground floor. The web model combines the Blender export and equipment register with the architectural plans and sections in DOC-20261123-WA0005.pdf. The original 20 guide pages are followed by a five-page illustrated walkthrough. The app needs a WebGL 2 browser. Hardware acceleration is recommended.

![Ground floor, stair lobbies and room labels](docs/hotel-explorer.png)

[Visual guide](public/guide.pdf) · [3D model](public/hotel.glb) · [Room data](public/rooms.json) · [Equipment register](public/equipment.json)

## Run from GitHub

Install Node.js 22.12 or later with npm and use a WebGL 2 browser. Run these commands in a terminal.

```sh
git clone https://github.com/Silvershogun888/Three_Seasons_Hotel.git
cd Three_Seasons_Hotel
npm ci
npm run build
npm run preview -- --port 4173 --strictPort
```

Open [Hotel Explorer](http://127.0.0.1:4173/). Use `npm run dev` for live editing. The production build goes into `dist`. For static hosting, serve the contents of that directory at the site root.

## Open the viewer on Windows

If the preview is running, open [Hotel Explorer](http://127.0.0.1:4173/). To restart the prebuilt copy, double-click **Start Hotel Explorer.cmd** in this folder and follow the URL printed in the terminal. Leave that terminal running while browsing. Use Ctrl+C to stop it.

The launcher builds the app on first use if `dist` is absent. It uses Python 3 or npm preview to serve the build locally. Opening index.html directly from File Explorer will prevent the model loading in most browsers.

## Explore

- **Floor plan** isolates a level. Use R, 03, 02, 01, G, B1 or GT to choose the rooftop, third, second, first, ground, basement or gatehouse. Top aligns the view to the plan. Orbit restores the angled view.
- **Building** shows the façade, approach and site. **Exploded** separates the six main levels with the gatehouse at the ground datum. Click a level label to isolate it.
- Drag to orbit, scroll or pinch to zoom, and right-drag or use two fingers to pan. The compass faces north. Fit view resets the camera. Labels are prioritised by available space. Zoom closer or use search to find a hidden one.
- Select a room label or click its floor area. The room panel links to equipment and the relevant PDF page. Click **Assets** for equipment pins across the active level. Select a pin to inspect its record. The room list gives access to tightly clustered items.
- Press **/** to search. Try `G-Z16`, `L1-U01-W1`, `CORE-A`, `CCTV room` or `VLAN 60`. For an attached endpoint use **Locate** to jump to the serving switch. Use Escape to close search or return from details.
- Choose **Walk** or **Walk here**. Drag to look and move with WASD, the arrow keys or the on-screen pad. Approach a door to open it. The map is north-up and the green arrow shows your heading. **Exit walk** or Escape returns to the current floor. The app reduces rendering resolution during motion on slow hardware and restores it when you stop.
- **Stairs** offers a guided climb or descent. Click **Walk from landing** to start at the stair and steer yourself. Turn around the middle rail on the flat landing and follow the second flight until you reach the lobby. Drag, use a movement key or click **Take over** to leave a guided route. The east stair connects B1 through R. The west stair connects B1 through 03. GT is a separate building.
- **Visual guide** opens page 21. See page 22 for stairs, 23 for rooms, 24 for equipment and 25 for model changes. Room cards keep their original page references.
- **Layers** controls room labels, equipment visibility, cable trays and individual drops. In Building view the tray toggle includes the five OS2 home runs and local DAC connections. The PDF has the diagram on page 4. Equipment colours follow the guide.

## Files and coordinates

| File under public | Contents |
| --- | --- |
| hotel.glb | P02 glTF 2.0 binary, Y up, in metres. Includes the original site and devices plus rebuilt floors, stairs, supports, partitions and fittings. |
| rooms.json | Seven selectors, 131 rooms and service zones, source labels, approximate navigation extents, display names, guide pages and equipment IDs. |
| equipment.json | 607 records with GLB node indices and housing or network details where applicable. Includes 456 cabled points, 63 local locks, 86 cabinet items and two displays. |
| architecture.json | Stair positions, landings, risers, level-specific collision rectangles, doors, material colours and wayfinding plaques. Horizontal coordinates are metres east and north. |
| guide.pdf | 25-page visual guide with bookmarks, a cover shortcut and the P02 walkthrough. |

The coordinate mapping is Blender (x, y, z) to GLB (x, z, −y). Width follows east and depth follows north. Room extents are navigation aids derived from the model. Overlapping service areas and point positions are preliminary. The IT suite and security office use the proposed partition. The accommodation count follows 31 planned units on each of L1 and L2 plus the penthouse. Verify all installation details, wireless coverage and final room usage on site.

The GLB stores vertex colours and node extras, including level, layer and assetId or endpoint where present. It contains optional layers together. The app isolates them by mode and batches geometry for interactive display. Presentation camera scenes and diagram labels stay in Blender. The web labels are generated from JSON. The public data describes proposed network and security locations. Keep deployment credentials and live system records out of this repository.

## What the walking model represents

Floor elevations in metres are B1 −3.06, G 0, L1 +4.25, L2 +7.31, L3 +10.37 and R +13.43. The eye sits 1.64 m above the walking surface. Vertical travel follows the stair pitch, with a flat turn around the centre rail. Doors retract on approach as a visual aid. The lifts and vehicle ramp are static. The collision model covers partitions, stairs, floor edges, openings and principal furniture. Small fittings and individual loose chairs can still be crossed.

The web revision uses the original equipment IDs and switch ports. Fourteen visual positions moved to clear the stair openings, lobby void and door head. The old origins remain in `scheduleOrigin`. Device selection shows the proposed mounting method. Ceiling mounts are hidden in cutaway mode, where the asset pins show their positions. The IT suite partition, telecom entrance, furniture and finishes are illustrative. The 100-room brief still needs reconciliation with the drawings.

## Develop and rebuild

Use a current Node.js installation compatible with Vite 7. This project was built locally with Node 26. From this directory run `npm ci` on a fresh copy, then `npm run dev`. The local project already has its dependencies installed.

- `npm run check` checks JSON IDs, GLB links, 36 manual and guided stair routes, 738 suggested positions, floor connectivity, selected obstacles and mount records.
- `npm run build` runs the checks and creates the production website in dist.
- `npm run preview` serves that production build locally.
- `npm run smoke` runs browser checks against the preview at port 4173. It uses installed Chrome and Playwright Core. Screenshots go into checks. The optional URL environment variable selects another preview URL.

- `node tools/walk-test.mjs` runs the walkthrough and captures the guide views against port 4173. Allow additional time when Chrome uses software rendering.

The distributed GLB and JSON are ready to use. To regenerate the geometry, run `python tools/refine.py` using Python 3.10 or later. It reads the **original P01** hotel.glb, rooms.json and equipment.json from the workspace backup `work/web-P01`. To use the earlier archive, set HOTEL_BASE to its extracted public directory. The script replaces the P02 model and JSON in public. Keep the original Blender export separate. The Blender export scripts in tools produce the earlier base and require the original project files.

To refresh the PDF after capturing the walkthrough, run `python tools/guide.py` with PyMuPDF, ReportLab and the Windows Segoe UI fonts. It reads the original 20-page Hotel visual guide.pdf in the parent directory or the file specified by HOTEL_GUIDE. Run `npm run build` after updating any public assets.

The website can be served from the root of a local HTTP server. No external map services or remote fonts are required.
