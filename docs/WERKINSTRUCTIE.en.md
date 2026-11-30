# ScenarioDossier user guide

```mermaid
flowchart LR
    A["1. Select source"] --> B["2. Review scenario"]
    B --> C["3. Create dossier"]
    C --> D["Open in QGIS or ArcGIS"]
    C --> E["Transfer to archive or DMS"]
```

## 1. Create a dossier

Open ScenarioDossier in your browser using the link provided by the province. You do not need to install anything.

### Log in and select a project

1. Enter your Tygron username and password and choose **Log in**. An existing login key can also be used; for accounts
   with two-factor authentication, contact Tygron Support about API access.
2. Under **Connection settings**, you can change the Tygron URL or enter a domain. If omitted, the domain is read from
   your account.
3. Find your project by name in **Projects** and select its row.
4. Selecting a project opens **Step 3: Map and selection** directly. Review the active project version and choose the
   items to export. After export, **Step 4: Success** shows the download.
5. Follow steps 4–8 below. The temporary project session is closed after each review or export.
6. Choose **Log out** when finished. App sessions expire after 30 minutes; login keys are kept only in server memory.
   Passwords are used only to obtain a login key.

The **NL / EN** buttons change the interface language. The choice remains available across pages and browser refreshes.
The dossier format and source data are unchanged.

### Demo

1. Choose **Open demo** on the login page. Step 2 shows the project dashboard.
2. Select a project row to open the map and item selection in step 3.
3. Optionally choose another scenario in the scenario field above the selection.
4. Review the counts and map preview.
    - Use **Measures** and **Alerts** to show or hide individual map layers.
    - Click a point, line or polygon to view its name, status and description.
    - Search **Items in dossier** by name, type or status.
    - Select or deselect individual overlays, indicators, measures and alerts. The counter shows how many records will
      be included; excluded spatial records disappear from the map.
    - Click a spatial record's name to centre the map on it. A previously deselected object is automatically selected. *
      *All** and **None** update the entire selection.
    - The top right of the map shows which basemap you see. **OpenMapTiles active** or **Public basemap active** means a
      basemap is loaded. When **Basemap unavailable** is shown, scenario objects remain visible against a neutral background.
5. Record the reasons for the decision under **Notes and considerations**.
6. Open **Dossier passport** and review reference, owner, author, decision date and status, alternatives, classification
   and retention period.
7. Review the individual selection in **Items in dossier** and choose **Create dossier**. Only selected records are
   written to JSON, CSV, GeoJSON, GeoPackage, the report and any raster exports.
8. Download the ZIP file straight away and transfer it to the designated dossier location. ScenarioDossier is not an
   archive: the dossier stays on the server for at most 24 hours and only you can download it, in the same browser.

### Active Tygron session

1. Open the correct project/scenario in the Tygron Editor and wait for calculations to finish.
2. Open **Tools > API Overview** and copy the API token.
3. Choose **Use an active session** on the login page, or **Active session** in the source selector.
4. Enter session URL, API token, project name and scenario name.
5. Follow demo steps 3–8.
6. Remove the token from your clipboard and close the Tygron session when it is no longer needed.

The application cannot determine which policy alternative an active session represents. Verify the project and scenario
names with the project team.

### Existing login key

1. Obtain a Tygron login key and treat it as a secret.
2. Use it in the login page's password field, or choose **Use a login key** on the login page or the project
   dashboard for the existing manual method.
3. For the manual method, enter the Tygron URL, username and login key. The domain can be empty if your account provides
   it.
4. Choose **Load projects**.
5. Select a project. The application shows the active project version opened by the Tygron start API.
6. Choose **Check connection**, review the counts and create the dossier.
7. Temporary sessions close automatically after review or export. Clear the login key from the form on a shared
   workstation.

Use an active session to archive a specific alternative that is already open. The project route opens the active project
version.

## 2. Open in QGIS

The extended instructions with images (in Dutch) are in `docs/QGIS_WERKINSTRUCTIE.md` in the project folder. Below is the short version.

Tested with QGIS 3.44 on 29 November 2026 (headless, with a demo dossier in WGS 84 and RD New):

1. Extract the ZIP dossier without changing its internal directory structure.
2. Open QGIS and choose **Layer > Add Layer > Add Vector Layer**.
3. Select `gis/scenario.gpkg`.
4. Add the required layers and tables. `measures` and `alerts` are always map layers. `overlays` and `indicators` are
   tables without geometry.
5. Open the attribute table. Besides the fixed fields (name, status, value, unit, description), every Tygron property
   has its own column, such as `cost` or `severity`. The full original is stored in `source_json`.
6. Add files from `rasters/` using **Layer > Add Layer > Add Raster Layer**.
7. Styling loads automatically. `measures` and `alerts` use the ScenarioDossier map colours (stored in the
   `layer_styles` table). A raster uses the colour ramp from the `.qml` file with the same name. Save custom styling in
   a separate QGIS project and do not change the files in the dossier.
8. Compare a sample of object counts with `metadata/validatierapport.json`.

The GeoPackage uses the CRS selected under **Dossier details -> GIS output**. The individual files in
`gis/*.geojson` use WGS 84. Each received GeoTIFF retains its own CRS.

## 3. Open in ArcGIS Pro

1. Extract the ZIP dossier.
2. In the Catalog pane, choose **Folders > Add Folder Connection** and select the dossier directory.
3. Expand `gis/scenario.gpkg` and drag feature classes and tables onto the map.
4. Add GeoTIFF files from `rasters/` as raster layers.
5. Use **Data > Export Features** only for working copies. Keep the original dossier unchanged.

ArcGIS Online/Enterprise can import GeoJSON and CSV. Publish only a verified working copy and consider any sensitive
attributes.

A draft guide for the NL3D 3D viewer (in Dutch) is in `docs/NL3D_HANDLEIDING.md` in the project folder. It lists which
dossier files NL3D can read.

## 4. Check integrity

### Using ScenarioDossier

1. Choose **Validate dossier** in the header.
2. Select the original ZIP dossier or drag it into the upload area.
3. Choose **Validate dossier**.
4. Confirm that the result is **Approved**, particularly the **SHA-256 manifest** check.

The dossier is extracted temporarily for validation and is not retained. **Rejected** means the contents are incomplete,
modified or technically unreadable.

### Manually

On macOS/Linux, from the extracted dossier directory:

```bash
shasum -a 256 -c metadata/manifest-sha256.txt
```

On Windows PowerShell, use `Get-FileHash -Algorithm SHA256 <file>` for each line. A difference means a file was changed
or corrupted after export. The manifest verifies all dossier contents except the manifest itself.

Automatic content validation is recorded in `metadata/validatierapport.json`. A dossier is offered only when required
metadata, source files, CSV files, GeoJSON files and the four GeoPackage tables are internally consistent. To repeat
the validation later, upload the ZIP file through **Validate dossier**.

## 5. Minimum dossier review

Before handover, check:

- project and scenario names are unambiguous;
- dossier passport, decision status and retention period are completed;
- export time and source are in `metadata/dossier.json`;
- counts match the review page;
- significant considerations have been recorded;
- map layers open at the expected location;
- raster warnings in `metadata/exportlog.json` have been reviewed;
- `metadata/validatierapport.json` reports `goedgekeurd`;
- the manifest validates without errors;
- `rapport/dossierrapport.html` opens in a browser with the correct considerations;
- storage location, owner and access rights have been assigned.

## 6. Prototype scope

- Tygron object models differ by overlay and measure type. Original JSON is always retained alongside normalised fields.
- Live alerts are derived from warning fields and panel alerts. Organisation-specific alert sources can be added through
  an adapter.
- The 3D scene and interactive behaviour are not reconstructed. The dossier archives results, geometry, indicators and
  context for 2D GIS.
- Built-in validation checks technical structure and counts. A content sample in the organisation's current QGIS and
  ArcGIS environment remains part of acceptance.
- Long-term preservation is also an organisational process. This prototype does not replace a DMS, digital archive,
  retention schedule, authorisation model or formal information management.
