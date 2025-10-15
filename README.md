# Setup Instructions

Follow these steps to get the project running after cloning the repository:

1. **Clone the repository**

   ```
   git clone <repository-url>
   cd <repository-directory>
   ```

2. **(Optional) Create a Python virtual environment**

   ```
   python3 -m venv venv
   source venv/bin/activate   # On Windows use: venv\Scripts\activate
   ```

3. **Install dependencies**

   ```
   pip install -r requirements.txt
   ```

4. **Initialize the database**

   - The application uses SQLite and requires the schema from `schema.sql`.
   - The database will be initialized automatically when you run the app for the first time, creating the necessary tables and inserting sample data.

5. **Run the application**

   ```
   python main.py
   ```

   The API will be available at `http://localhost:5123/`

**Note:**

- The SQLite database file (`app.db`) will be created in the project directory.
- Make sure `schema.sql` is present in the same directory as `main.py` to initialize the schema and sample data.
