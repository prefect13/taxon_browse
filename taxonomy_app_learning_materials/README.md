# Taxonomy Browser Application

An interactive bioinformatics tool designed to query, explore, and visualize taxonomic hierarchies and genomic references. Built with a modern Python tech stack, this application features a lightning-fast RESTful API backbone and a highly aesthetic interactive front-end.

## Core Architecture

1. **Database Models (`models.py`, `database.py`, `generators.py`)** 
   - Powered by `SQLModel` (built on SQLAlchemy and Pydantic) using a SQLite backend (`taxonomy_learning.db`).
   - Recursively structures and caches hierarchical parent/child organism classifications dynamically using native self-referential relationships.
   - Includes scalable population scripts to map large raw datasets (`nodes.dmp`, `names.dmp`) effortlessly via iterative parsing arrays.

2. **Backend API (`api.py`, `external_apis.py`)**
   - Built on `FastAPI`, it provides isolated, high-performance RESTful endpoints cleanly.
   - `GET /taxa`: Searches detailed individual species metrics, nested children paths, and Wikipedia/Genbank nomenclature endpoints.
   - `GET /search`: Paginated bounds-limits querying (`starts_with`, `ends_with`, `contains`) for fast nomenclature access.

3. **Frontend Client (`main.py`, `layout.py`, `callbacks.py`)**
   - Configured with `Dash`, wrapping React.js and Cytoscape visually without touching vanilla JavaScript.
   - Decoupled modern frosted-glass stylings (`layout.py`) isolated from logic chains (`callbacks.py`) to maintain optimal performance and thread isolation.

## Setup and Installation

### Dependencies
Ensure you have **Python 3.10+** installed along with the following primary dependency libraries:
```bash
pip install fastapi uvicorn sqlmodel dash dash-cytoscape httpx pandas requests
```

### Initializing the Software

1. **Populate the SQL Database**
   Ensure you have the required NCBI taxonomy file dumps (`nodes.dmp` and `names.dmp`) positioned securely in the root repository. Wait for the population script to read the dumps and configure the local `.db` file instance:
   ```bash
   python3 database.py
   ```

2. **Launch the Core Application**
   Run the master orchestrator to spin up both the FastAPI application and the Dash network safely:
   ```bash
   python3 main.py
   ```
   *Note: This script will perform built-in port sanitization tools to ensure that stray or orphaned `8000` and `8050` processes are automatically cleaned safely using `fuser` bounds checks.*

3. **Interact and Visualize**
   Open your target web browser precisely to:
   **[http://127.0.0.1:8050](http://127.0.0.1:8050)**

   The application integrates seamless REST API endpoints from `http://127.0.0.1:8000` via backend threading to provide immediate node interaction and visual hierarchy deployments!

## Academic Citation

In adherence to academic integrity guidelines and APA 7th edition formatting, the following citation documents the use of generative AI in the development, refactoring, and code organization of this platform:

Google DeepMind. (2026). *Antigravity* [Large language model]. Google.

*Note: Code generation and refactoring (including edge-case handling, parameter validation, and robust exception management) was performed with assistance from Antigravity (Google DeepMind, 2026).*
