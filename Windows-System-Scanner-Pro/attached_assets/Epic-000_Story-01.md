Story 0.1: Initialize Project Foundation
Status: Draft
Story
As a Developer,
I want to initialize the project with a standard structure, core dependencies, and basic application shell
so that development can begin efficiently and consistently for "Windows System Scanner Pro."
Acceptance Criteria (ACs)
A Git repository for "Windows System Scanner Pro" is created and accessible. [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Definitive Tech Stack Selections section]
The standard project directory structure (including src/, src/core_logic/, tests/, docs/, output_files/, log_files/) as defined in the Architecture Document (Version 0.2, "Project Structure" section) is created in the repository. [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Project Structure section]
A Python virtual environment (e.g., .venv) is configured and its setup documented in the README.md. [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Infrastructure and Deployment Overview section]
A requirements.txt file is created and includes pinned versions of core dependencies: Streamlit (~1.20.0), pywin32 (~306), WMI (~1.5.1), lxml (~4.9.3), openpyxl (~3.1.2), Flake8, Black, MyPy, and pytest (or unittest). Dependencies can be successfully installed into the virtual environment. [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Definitive Tech Stack Selections section, Coding Standards section]
A basic Streamlit application shell exists at src/app_gui.py which can be launched using streamlit run src/app_gui.py and displays a title (e.g., "Windows System Scanner Pro"). [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Project Structure section]
An initial src/config.py file is created, containing placeholder structures or default values for WMI and Registry scan options as outlined in the existing wmi_replace_gui_sydi-wrapper_II.py [Source: wmi_replace_gui_sydi-wrapper_II.py] and Architecture Document. [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Configuration Module section]
An initial Streamlit config.toml file is created (even if minimal) for basic application theming settings (e.g., specifying primary color if decided, or just the file itself for future theme settings, as per UI/UX Spec [Source: UX_UI.txt Line 332-335] and Architecture Document [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Project Structure section]).
A basic README.md file is created at the project root, including the project name ("Windows System Scanner Pro"), a brief description (from PRD [Source: PRD.rtf Line 436-443]), and initial instructions for environment setup (Python version, venv creation, pip install -r requirements.txt) and running the application (streamlit run src/app_gui.py). [Source: PRD.rtf Line 1150-1151]
Linters (Flake8) and formatters (Black), and type checker (MyPy) are configured for the project (e.g., via pyproject.toml or specific config files like .flake8) and can be run successfully against the initial project shell without errors. [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Coding Standards section]
Basic application logging is configured using the Python logging module to output INFO level messages to the console (and thus Streamlit UI) and to a designated log file (e.g., in log_files/app.log) as per the Architecture Document's "Error Handling Strategy." [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Error Handling Strategy section]
Tasks / Subtasks
[ ] Task 1: Initialize Git Repository (AC: 1)
[ ] 1.1. Create a new Git repository named windows-system-scanner-pro (or similar).
[ ] 1.2. Add a .gitignore file with common Python and OS-specific ignores (e.g., .venv/, __pycache__/, *.pyc, output_files/*, log_files/* initially, though log/output might be versioned if small examples are kept).
[ ] Task 2: Create Project Directory Structure (AC: 2)
[ ] 2.1. Create the main src/ directory.
[ ] 2.2. Inside src/, create core_logic/ and assets/ (if any planned for MVP).
[ ] 2.3. Create tests/ (with unit/ and integration/ subdirectories), docs/, output_files/, and log_files/ at the project root.
[ ] Task 3: Setup Python Virtual Environment & Core Dependencies (AC: 3, 4)
[ ] 3.1. Create a Python virtual environment (e.g., python -m venv .venv).
[ ] 3.2. Create requirements.txt with pinned versions:
streamlit~=1.20.0
pywin32~=306
WMI~=1.5.1
lxml~=4.9.3
openpyxl~=3.1.2
flake8 (latest)
black (latest)
mypy (latest)
pytest (latest, or unittest if preferred)
[ ] 3.3. Install dependencies: pip install -r requirements.txt.
[ ] Task 4: Develop Basic Streamlit App Shell (AC: 5)
[ ] 4.1. Create src/app_gui.py.
[ ] 4.2. Add minimal Streamlit code to display a title (e.g., st.title("Windows System Scanner Pro")).
[ ] 4.3. Ensure it runs via streamlit run src/app_gui.py.
[ ] Task 5: Initialize Configuration Files (AC: 6, 7)
[ ] 5.1. Create src/config.py with basic structure for WMI/Registry options (can be empty lists or dicts initially, or based on config.WMI_OPTIONS / config.REG_OPTIONS from wmi_replace_gui_sydi-wrapper_II.py [Source: wmi_replace_gui_sydi-wrapper_II.py]).
[ ] 5.2. Create config.toml in a .streamlit/ directory at the project root for Streamlit theming (can be minimal, e.g., defining a primary color or just exist for future use).
[ ] Task 6: Draft Initial README.md (AC: 8)
[ ] 6.1. Create README.md at the project root.
[ ] 6.2. Add Project Name, brief description.
[ ] 6.3. Add instructions for setting up the virtual environment and installing dependencies.
[ ] 6.4. Add instructions for running the Streamlit application.
[ ] Task 7: Configure and Run Linters/Formatters/Type Checker (AC: 9)
[ ] 7.1. Configure Flake8 (e.g., .flake8 file or in pyproject.toml).
[ ] 7.2. Configure Black (e.g., in pyproject.toml).
[ ] 7.3. Configure MyPy (e.g., in pyproject.toml or mypy.ini).
[ ] 7.4. Run these tools on the initial codebase and ensure no errors.
[ ] Task 8: Implement Basic Logging Configuration (AC: 10)
[ ] 8.1. In app_gui.py or a utility module, configure Python's logging module.
[ ] 8.2. Ensure logs output to console (for Streamlit UI) and to a file in log_files/.
[ ] 8.3. Set default log level to INFO.
[ ] Task 9: Initial Commit (AC: 1, 2)
[ ] 9.1. Add all created project files to Git.
[ ] 9.2. Make an initial commit with a message like "feat: Initial project structure and foundation for Windows System Scanner Pro."
Dev Technical Guidance
Project Structure: Strictly follow the layout defined in the "Project Structure" section of the Architecture Document (Version 0.2) [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Project Structure section].
Python Version: Use Python approximately 3.9.x (e.g., 3.9.13 or as specified in final requirements.txt). [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Definitive Tech Stack Selections section]
Dependencies: All dependencies must be listed with pinned versions in requirements.txt. [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Definitive Tech Stack Selections section, Coding Standards section]
Streamlit App (src/app_gui.py): For this story, a very basic shell is sufficient:
Python

import streamlit as st
# import logging # (to be configured)
# import src.config as app_config # (to be created)

# Configure logging (basic for now)
# logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    st.set_page_config(page_title="Windows System Scanner Pro", layout="wide")
    st.title("Windows System Scanner Pro")
    st.sidebar.header("Configuration")
    # Placeholder for future inputs
    st.sidebar.info("Scan configuration options will appear here.")
    st.info("Welcome! Configure your scan in the sidebar and click 'Run Scan'.") # Placeholder

if __name__ == "__main__":
    main()
Configuration (src/config.py): Can start as empty dictionaries or lists, or with the structure seen in wmi_replace_gui_sydi-wrapper_II.py [Source: wmi_replace_gui_sydi-wrapper_II.py] for WMI_OPTIONS and REG_OPTIONS.
Python

# Example src/config.py
WMI_OPTIONS = {
    # "OptionKey": {"description": "Description", "default_enabled": True/False}, ...
    # (Based on wmi_replace_gui_sydi-wrapper_II.py or defined list)
}
REG_OPTIONS = {
    # "OptionKey": {"description": "Description", "default_enabled": True/False}, ...
}
# Other configurations can be added later
README.md Content: Should cover: Project Title, Brief Description, Prerequisites (Python version, OS considerations if any for running the app server), Setup (venv, pip install), How to Run (streamlit run src/app_gui.py).
Coding Standards: Adhere to PEP 8, Flake8, Black, MyPy, and docstring conventions as outlined in the Architecture Document. [Source: Windows-System-Scanner-Pro_Architecture_v0.2.md Coding Standards section]
Logging Setup: Refer to Python's logging module documentation. Basic setup should include a FileHandler and a StreamHandler (for Streamlit console). Format should include timestamp, log level, and message.
Story Progress Notes
Agent Model Used: <Agent Model Name/Version>
Completion Notes List
{Any notes about implementation choices, difficulties, or follow-up needed}

Change Log
{Populated by Developer Agent upon completion/updates}
This draft for Story 0.1 provides a set of clear, actionable tasks and acceptance criteria, along with technical guidance referencing our approved documents.

Before I mark this story as "Drafted" and we consider moving to the next one (Story 1.1), I'd like to quickly validate this against the story-draft-checklist.md [Source: story-draft-checklist.md]:

1. GOAL & CONTEXT CLARITY:
Story goal/purpose is clearly stated: Yes.
Relationship to epic goals is evident: Yes (Epic 0 Goal).
How the story fits into overall system flow: Yes (it's the starting point).
Dependencies on previous stories: N/A (it's the first).
Business context and value are clear: Yes (enables development).
2. TECHNICAL IMPLEMENTATION GUIDANCE:
Key files to create/modify are identified: Yes.
Technologies specifically needed are mentioned: Yes (Python, Streamlit, Git, etc.).
Critical APIs or interfaces: N/A for this setup story (mostly file/env setup).
Necessary data models or structures: Yes (config.py structure).
Required environment variables: N/A for this story directly (app doesn't use custom env vars yet).
Any exceptions to standard coding patterns: No exceptions noted.
3. REFERENCE EFFECTIVENESS:
References to external documents point to specific relevant sections: Yes (e.g., "Architecture Document (Version 0.2, 'Project Structure' section)").
Critical information from previous stories is summarized: N/A.
Context is provided for why references are relevant: Yes.
References use consistent format: Yes.
4. SELF-CONTAINMENT ASSESSMENT:
Core information needed is included: Yes, it's quite self-contained for a setup story.
Implicit assumptions are made explicit: Tried to be explicit.
Domain-specific terms or concepts are explained: N/A for this level.
Edge cases or error scenarios are addressed: Mostly about successful setup. Error handling for dev setup is developer's responsibility.
5. TESTING GUIDANCE:
Required testing approach is outlined: ACs define what success looks like (e.g., app runs, linters pass).
Key test scenarios are identified: Implicit in ACs.
Success criteria are defined: Yes, via ACs.
Special testing considerations: N/A.