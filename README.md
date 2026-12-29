# Roblox 3D Egg Asset Pipeline (GitHub Actions + Headless Blender)

Free cloud-based 3D asset generation pipeline using **GitHub Actions (`ubuntu-latest`)** and **headless Blender 4.2.3** to generate Roblox-ready `.glb` meshes with baked PBR textures (`BaseColor`, `ORM`, `Normal`).

This starter setup generates and validates **one premium test egg** (`celestial_royal_egg.glb`) before scaling to all 50 varieties / 560 eggs.

---

## Project Structure

- `scripts/generate_test_egg.py` — Blender Python script that procedurally builds a watertight manifold egg (`6,016` triangles), bakes `1024x1024` PBR maps via Cycles CPU, verifies topology inside Blender, and exports `.glb`.
- `scripts/validate_glb.py` — Zero-dependency Python 3 validator that inspects the binary GLB 2.0 chunks (`glTF`, `JSON`, `BIN`), triangle count (`<= 20,000`), finite coordinates, non-zero bounding box, UVs/normals, and embedded PNG/JPEG PBR textures.
- `.github/workflows/generate-test-egg.yml` — Free GitHub Actions workflow that runs headless Blender, validates the exported `.glb`, and uploads `test-egg-celestial-royal-glb` as a downloadable artifact.

---

## How to Upload & Run From Android (No PC Required)

### Option A: Push directly from AntiGem / Termux (Recommended)
1. Install GitHub CLI and log in on your phone:
   ```bash
   pkg install gh
   gh auth login
   ```
2. Inside this project folder, create a GitHub repository and push:
   ```bash
   git init -b main
   git add .
   git commit -m "Initial Roblox test egg pipeline"
   gh repo create roblox-egg-pipeline --public --source=. --push
   ```
   *(Public repositories get unlimited free GitHub Actions minutes; private repositories get 2,000 free Linux minutes/month.)*

### Option B: Upload via Android Browser
1. Create a new repository on [github.com](https://github.com) from your mobile browser.
2. Upload the files keeping the exact folder paths (including `.github/workflows/generate-test-egg.yml`).

### Trigger & Download the Verified `.glb`
1. Open your repository on GitHub (mobile browser or GitHub Android app).
2. Go to **Actions → Generate & Validate Test Egg GLB**.
3. If it didn't auto-run on push, tap **Run workflow**.
4. Wait for all steps to pass (including `Validate exported GLB for Roblox compatibility`).
5. Under **Artifacts**, download **`test-egg-celestial-royal-glb`** (contains `celestial_royal_egg.glb` and `celestial_royal_egg.manifest.json`).
