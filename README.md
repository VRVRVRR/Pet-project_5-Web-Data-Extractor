# Web Content Data Extractor
#
A GUI utility for parsing data from web pages based on a list of URLs from a CSV/XLSX file.

## Requirements
- Python 3.10+
- `pip install -r requirements.txt`

## Run
```bash
python -m src.main

## How to use
0. First, create a table with the following columns:
    id – any identifier convenient for you
    url_link – the URL from which you want to extract data
1. Click the “Select file” button and upload the file containing the links into the application.
2. Add a rule that defines how the program should extract data from a web page.
    Rules:
        tag: str          # e.g. "h3", "div", "p"
        attr_name: str    # e.g. "class", "id"
        attr_value: str   # e.g. "title", "name"
        column_name: str  # column name for the extracted result
3. Add more rules or remove existing ones if needed.
4. When you are ready, start the program by clicking the “Start” button.
5. Wait until the program processes all links.
You can monitor the progress in the progress bar or in the real-time log dialog.
6. Open the result file containing the extracted data.
