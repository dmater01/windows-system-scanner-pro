# Quick Start Guide - Panel Version

## Installation

```bash
# 1. Navigate to project directory
cd Windows-System-Scanner-Pro

# 2. Install dependencies
pip install -r requirements.txt

# 3. Verify installation
python -c "import panel; print('Panel installed successfully!')"
```

## Running the Application

### Option 1: Quick Start (Recommended)

```bash
python run_panel_app.py --show
```

This will:
- Start the server on port 5000
- Automatically open your browser
- Display the application

### Option 2: Development Mode

```bash
python run_panel_app.py --dev --show
```

This enables:
- Auto-reload on file changes
- Detailed error messages
- Browser auto-open

### Option 3: Custom Configuration

```bash
# Custom port
python run_panel_app.py --port 8080 --show

# Different address
python run_panel_app.py --address 127.0.0.1 --port 8080
```

## Application Features

### ✅ Fully Functional

1. **Scanner Page**
   - Configure WMI and Registry scans
   - Select local or remote targets
   - Upload target files
   - Execute scans with progress tracking

2. **Monitoring Page**
   - Real-time system metrics (CPU, Memory, Disk)
   - Historical trend charts
   - Top processes table
   - Configurable refresh intervals

3. **Database Page**
   - View scan session history
   - Search computer data
   - Export results to JSON
   - Database management and cleanup

### ⚠️ Under Development

4. **Scan History** - View historical scans
5. **Anomaly Detection** - ML-based anomaly detection
6. **Search Results** - Advanced search across scans
7. **Visualizations** - Interactive charts and graphs

## Comparing Streamlit vs Panel

| Feature | Streamlit Command | Panel Command |
|---------|------------------|---------------|
| Run App | `streamlit run src/app_gui.py` | `python run_panel_app.py` |
| Dev Mode | `streamlit run src/app_gui.py` | `python run_panel_app.py --dev` |
| Port | `streamlit run --server.port 8080` | `python run_panel_app.py --port 8080` |

## Testing Individual Components

Each page can be tested independently:

```bash
# Test monitoring page
python src/monitoring_page_panel.py

# Test database page
python src/database_page_panel.py
```

## Troubleshooting

### Problem: Port 5000 already in use

**Solution:**
```bash
python run_panel_app.py --port 8080
```

### Problem: Import errors

**Solution:**
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade

# Verify Python version (requires 3.8+)
python --version
```

### Problem: Module not found

**Solution:**
```bash
# Make sure you're in the correct directory
cd Windows-System-Scanner-Pro

# Verify file structure
ls src/app_gui_panel.py
```

## Key Differences from Streamlit

1. **No Automatic Reruns**: Panel uses callbacks instead of rerunning the entire script
2. **Explicit Layout**: Layouts are created explicitly with `pn.Row()`, `pn.Column()`, etc.
3. **Class-Based**: Main app uses a class structure for better organization
4. **Callbacks**: Widgets use `.on_click()` and `.param.watch()` for events
5. **State**: Use `pn.state.cache` or class attributes instead of `st.session_state`

## Next Steps

1. Explore the application at `http://localhost:5000`
2. Review `PANEL_CONVERSION.md` for detailed documentation
3. Check out the placeholder pages to see planned features
4. Contribute to completing the remaining pages!

## Getting Help

- **Documentation**: See `PANEL_CONVERSION.md`
- **Panel Docs**: https://panel.holoviz.org/
- **Original Streamlit Code**: Reference `src/app_gui.py`

## Summary

The Panel version offers:
- ✅ More control over layout and behavior
- ✅ Better performance (no full page reloads)
- ✅ Advanced features (periodic callbacks, reactive programming)
- ✅ Professional, production-ready architecture
- ✅ Easier customization and extension

Enjoy your Panel-powered Windows System Scanner Pro!
