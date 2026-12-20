# Dataset

[Project overview](README.md) · [Training](Training.md) · [Testing and metrics](Test_and_Metrics.md)

The task is to identify the brand on a wrapper. Flavor, size and pack count can vary. The seven folder names below are the class labels.

| Folder | Train | Validation | Phone test |
|---|---:|---:|---:|
| bounty | 64 | 22 | 30 |
| kinder_bueno | 103 | 34 | 30 |
| kitkat | 99 | 33 | 30 |
| mars | 77 | 26 | 30 |
| milky_way | 85 | 29 | 30 |
| snickers | 100 | 33 | 30 |
| twix | 104 | 34 | 30 |
| **Total** | **632** | **211** | **210** |

The repository includes the [phone photos](data/test/), [split assignments](data/splits.csv) and [web source pages](data/web_sources.csv). The downloaded web images and raw search logs are local. Search rankings change, so a fresh download will produce a different collection. To recreate the original split exactly, use the original files and check their SHA-256 values against the split table.

## Build a web dataset

Use the [project environment](README.md#setup). For a new study, work in a separate copy. Archive the original `data/splits.csv`, `data/web_sources.csv`, `duplicate_pairs.csv` and generated train and validation folders outside that copy before generating replacements. Preserve the published test and results.

### 1. Download candidates

Get a [SerpApi key](https://serpapi.com/) and enter it when prompted, or set `SERPAPI_KEY=your_key` in a local `.env` file. Keep that file private. Check each site's terms, image permissions and robots.txt before collecting images. The downloader does not perform those checks.

```powershell
.\.venv\Scripts\python.exe prepare_bars.py download --per-brand 160 --max-pages 8
```

[prepare_bars.py](prepare_bars.py) uses Google Images through SerpApi. Edit `QUERIES` to change search terms. The key is the folder name. The command aims for 160 candidates per brand across up to eight search pages. To collect more, raise the total target, for example to 220. Availability and API limits can reduce the count.

Each `data/candidates/<brand>/` folder contains JPEGs and a `sources.csv` log with the filename, source page, image URL, query and hash. The downloader hashes dimensions and RGB pixels before JPEG encoding. It skips previously recorded copies still present in that brand folder. Keep the raw logs and copy approved images with their original names.

### 2. Review and label by hand

Copy accepted files into `data/approved/<brand>/`. Check the wrapper itself, since search results can have incorrect labels.

| Example | Decision |
|---|---|
| Twix Original, Twix White or a display box of Twix Minis | `twix` |
| Several Bounty wrappers in a promotional photo | `bounty` |
| Kinder Bueno White | `kinder_bueno` |
| Kinder Chocolate | Exclude, outside the Bueno class |
| [A tilted Milky Way wrapper](data/test/milky_way/milky_way_14.jpg) | `milky_way` |
| Several brands, no identifiable wrapper or an uncertain label | Exclude |

Glare, angles and partial cover are acceptable when the brand is clear. Exclude personal information and recognizable faces. If using synthetic training examples, mark them separately. Use only personally captured real photos for the phone test.

```powershell
.\.venv\Scripts\python.exe prepare_bars.py check
```

This counts `.jpg` files in approved folders. The target of 130 per brand is a collection guideline. For independently collected web images, the splitter still needs `file`, `source_page` (HTTP or HTTPS) and `image_url` in each brand's source log.

### 3. Check duplicates

```powershell
.\.venv\Scripts\python.exe check_duplicates.py
Import-Csv .\duplicate_pairs.csv | Format-Table type,distance,brand_1,brand_2
```

[check_duplicates.py](check_duplicates.py) scans approved JPG, JPEG, PNG and WebP files across all classes. It accounts for EXIF orientation, reports unreadable files and replaces [duplicate_pairs.csv](duplicate_pairs.csv) on each run. It never deletes images.

- For `exact`, the decoded RGB pixels and dimensions match. Keep one correctly labeled copy.
- For `visual_candidate`, the pHash Hamming distance is at most 6. Open `file_1` and `file_2` together. Compare folds, reflections and backgrounds to distinguish edits of the same photo from similar wrappers.

Move confirmed duplicates outside `approved`, record decisions separately and repeat the count and scan. I kept all six flagged pairs after manual review. The splitter keeps each pair together. Review related photo series manually too, since pHash can miss them.

### 4. Split and document the images

```powershell
.\.venv\Scripts\python.exe split_data.py
.\.venv\Scripts\python.exe build_metadata.py --table web
```

[split_data.py](split_data.py) groups photos linked by a cleaned source page, image URL or a pair in the duplicate report. It removes tracking parameters such as `srsltid` and `pseudoid` from source pages. The original collection produced 588 groups. Seed 42 controls the group shuffle.

The script copies whole groups into `data/train/<brand>/` and `data/val/<brand>/`, targeting 75% and 25% within each class. It leaves approved files in place. If groups cannot fill the quotas or existing assignments conflict, it stops. Review the conflict before changing anything.

The split manifest stores the split, brand, filename, group ID and SHA-256 of the saved file. Join it to the source-page table by `brand` and `file`. Check overlaps in section 6 of the notebook. The original notebook checks fixed dataset sizes and seven classes. Adapt those checks and the model configuration for a separate study.

## Phone test

I photographed one physical package per brand in 30 conditions. File numbers restart in each class folder. For example, `data/test/twix/twix_14.jpg` is an angled daylight photo on snow.

| Background | Light | Front | Angled | Partially covered |
|---|---|---:|---:|---:|
| Light table | Daylight | 01 | 02 | 03 |
| Light table | Low | 04 | 05 | 06 |
| Dark table | Daylight | 07 | 08 | 09 |
| Dark table | Low | 10 | 11 | 12 |
| Snow | Daylight | 13 | 14 | 15 |
| Snow | Low | 16 | 17 | 18 |
| Velour | Daylight | 19 | 20 | 21 |
| Velour | Low | 22 | 23 | 24 |
| Hand | Daylight | 25 | 26 | 27 |
| Hand | Low | 28 | 29 | 30 |

For each triple, take a direct view, an angled view and a direct view with part of the wrapper covered. Use separate shots. Keep the originals with camera metadata private and remove identifying details from shared copies.

### Verify, extend or rebuild

[build_metadata.py](build_metadata.py) derives the conditions from the numbering scheme. The [test manifest](data/test_metadata.csv) records the file, brand, background, lighting, angle, occlusion flag, package ID and SHA-256. It uses `occluded=1` for partial cover and assumes one package per brand.

```powershell
.\.venv\Scripts\python.exe build_metadata.py --table test --check
.\.venv\Scripts\python.exe build_metadata.py --table web --check
```

The test check needs the split table and 210 photos. The web check also needs the local source logs. Without `--check`, the script creates missing tables and verifies existing ones.

- **Reproduce the study.** Keep files 01–30 and the saved manifests unchanged. The approved-image duplicate scanner does not inspect the phone set. Check for overlap with web images separately.
- **Add photos in your own copy.** Continue with `twix_31.jpg`, for example. The current builder only reads 01–30. Record extra conditions and package IDs yourself. For a quick check, run [the demo](README.md#run-the-demo-on-a-new-photo) on any new file.
- **Rebuild a separate test.** Use the same folder names and numbering in a new copy. Archive its old test manifest, then run `build_metadata.py --table test` with the project Python. If the design changes, update the numbering logic, package IDs and fixed sample counts. Use fresh output paths for the new study so cached predictions cannot be mistaken for new results.
