# DIT Study Hub

A clean, full-stack implementation of the Study Partner Finder application using Python (Flask) and SQLite.

## Prerequisites

- Python 3.x
- pip

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Initialize Database**:
    The database will be automatically initialized on the first run, but you can manually reset it by running:
    ```bash
    python database.py
    ```

3.  **Run the Application**:
    ```bash
    python app.py
    ```

4.  **Access the App**:
    Open your browser and navigate to `http://localhost:3000`.

## Features

-   **Authentication**: Login and Sign up (Student Email & Password).
-   **Dashboard**: View active study groups and stats.
-   **Create Group**: Modal form to create new study groups linked to courses.
-   **Join/Leave**: Interaction with groups.
-   **Search**: Real-time filtering of groups.
-   **UI**: "Sci-fi" themed responsive design with exact animations and styling.

## Project Structure

-   `app.py`: Main Flask application and routes.
-   `database.py`: Database connection and initialization logic.
-   `schema.sql`: Database schema definition.
-   `templates/`: HTML templates (Jinja2).
-   `static/`: CSS and client-side assets.
-   `legacy_backup/`: (Optional) Backup of the original project files.
