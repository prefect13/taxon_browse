# Taxonomy Browser Setup Guide

Welcome to the Taxonomy Browser! This guide provides step-by-step instructions for anyone to install, configure, and run this bioinformatics platform on their local machine.

## Prerequisites

Before starting, ensure you have the following installed on your system:
- **Python 3.10+**: You can download it from [python.org](https://www.python.org/downloads/).
- **Git** (optional, for cloning the repository): Download from [git-scm.com](https://git-scm.com/).

---

## Step 1: Obtain the Source Code

If you haven't already, download the project files to your local machine.

```bash
git clone <repository_url>
cd taxonomy_app_learning_materials
```

## Step 2: Set Up a Virtual Environment

It is highly recommended to use a Python virtual environment to keep dependencies isolated from your system packages.

```bash
# Create a virtual environment named 'venv'
python3 -m venv venv

# Activate the virtual environment
# On Linux/macOS:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

## Step 3: Install Dependencies

With your virtual environment active, install the required packages using the provided `requirements.txt` file:

```bash
pip install -r requirements.txt
```

## Step 4: Download Raw Taxonomy Data (NCBI)

This application relies on the NCBI Taxonomy database. The raw data files are too large to be included in standard code repositories, so you must download them manually.

1. Navigate to the NCBI Taxonomy FTP server: [ftp://ftp.ncbi.nlm.nih.gov/pub/taxonomy/](ftp://ftp.ncbi.nlm.nih.gov/pub/taxonomy/)
2. Download the `taxdump.tar.gz` archive.
3. Extract the archive.
4. Locate `nodes.dmp` and `names.dmp` from the extracted files.
5. Move both `nodes.dmp` and `names.dmp` directly into the root folder of this project (`taxonomy_app_learning_materials/`).

## Step 5: Initialize the Local Database

Before running the app, you need to parse the raw `.dmp` files into an optimized local SQLite database (`taxonomy_learning.db`). This ensures lightning-fast queries.

Run the database initialization script:

```bash
python3 database.py
```
*Note: This process may take a few minutes as it parses and maps millions of biological records.*

## Step 6: Launch the Application

Once the database is ready, you can start the application server. This script runs both the FastAPI backend and the Dash frontend simultaneously.

```bash
python3 main.py
```

## Step 7: Access the Platform

Open your preferred web browser and navigate to the following local address:

**[http://127.0.0.1:8050](http://127.0.0.1:8050)**

You can now search for organisms, explore their taxonomic lineages, and interact with the dynamically generated network graphs!

---

## Troubleshooting

- **Port in Use Error**: If you receive a warning that port 8000 or 8050 is in use, the application will automatically attempt to terminate orphaned processes. If this fails, ensure no other programs are using those ports.
- **Missing Images**: The application fetches organism images in the background automatically. If images do not appear immediately, give the background thread a few moments to fetch them securely without hitting API rate limits.
- **ImportErrors**: Ensure your virtual environment is active (`source venv/bin/activate`) before running any scripts.

## Academic Citation

In adherence to academic integrity guidelines and APA 7th edition formatting, the following citation documents the use of generative AI in the development, refactoring, and code organization of this platform:

Google DeepMind. (2026). *Antigravity* [Large language model]. Google.

*Note: Code generation and refactoring (including edge-case handling, parameter validation, and robust exception management) was performed with assistance from Antigravity (Google DeepMind, 2026).*
