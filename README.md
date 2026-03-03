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

# OpenAI translation
a `.env` file needs to be created with the following line in order for the AI translation to work. 
```OPENAI_API_KEY=you_key_here```

# Google Auth
Add the following lines to your `.env` file to allow Google Auth to work. 
```
GOOGLE_CLIENT_ID=424868674257-li6oqpdtmk1md5oo385k3k9poqs3h4mg.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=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
FRONTEND_ROOT=http://localhost:5173
SECRET_KEY=refract-user-test-key
```

