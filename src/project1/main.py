# ===============================
# 0. Imports and setup
# ===============================
import os
import logging
from datetime import datetime
from dotenv import load_dotenv
from pprint import pprint

from src.project1.tools.custom_tool import (
    generate_csv_from_all_json,
    analyze_all_csv_to_text,
    clean_and_generate_graphs,
    merge_analysis_py_files
)
from src.project1.crew import SECCrew


# YouTube RAG
from src.project1.youtube_rag.youtube_tools import generate_company_youtube_rag
from src.project1.crewai_report_generator.generate_report import copy_files_to_destination, htmlrun

# ===============================
# 1. Logging & env
# ===============================
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("logs/app.log", mode="a", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
load_dotenv()

# ===============================
# 2. Main run
# ===============================
def run():
    # Task 1: Fetch Form 4 filings
    logger.info("===== TASK 1: Fetch Insider Trade(form 4) filings for last 7 days =====")
    crew = SECCrew()
    result = crew.run()
    logger.info("Task 1 completed.")
    print("\n--- SUMMARY TASK 1 ---\n")
    pprint(result)

    # Task 2: Convert JSON to CSV
    '''logger.info("===== TASK 2: Extraction and Enrichment of Data  =====")
    try:
        generate_csv_from_all_json(json_dir="output/json", csv_dir="output/csv")
        logger.info("Task 2 completed successfully.")
    except Exception as e:
        logger.error(f"Task 2 failed: {str(e)}")'''

    # Task 3: Analyze CSVs to Python
    logger.info("===== TASK 3: Analyzing of Data =====")
    try:
        analyze_all_csv_to_text(csv_dir="output/csv", text_dir="output/text")
        logger.info("Task 3 completed successfully.")
    except Exception as e:
        logger.error(f"Task 3 failed: {str(e)}")
    # Task 3b: Merge analysis JSON files
    logger.info("===== TASK 3b: Analyse and Designing of Aggregate Week Report  =====")
    try:
        merge_analysis_py_files(text_dir="output/text", merged_file="output/text/merged_analysis.json")
        logger.info("Task 3b completed successfully. Merged JSON created.")
    except Exception as e:
        logger.error(f"Task 3b failed: {str(e)}")


    # Task 4: Generate graphs
    logger.info("===== TASK 4: Generate Graphs =====")
    try:
        clean_and_generate_graphs(text_dir="output/text", graph_dir="output/graph")
        logger.info("Task 4 completed successfully. Graphs ready for RAG.")
    except Exception as e:
        logger.error(f"Task 4 failed: {str(e)}")

    # Task 5: Generate YouTube RAG
    logger.info("===== TASK 5: Generate YouTube RAG for Companies =====")
    try:
        API_KEY = os.getenv("YOUTUBE_API_KEY", "your_api_key")
        DATA_FILE = "output/data.txt"
        OUTPUT_DIR = "output/youtube_rag"
        os.makedirs(OUTPUT_DIR, exist_ok=True)

        generate_company_youtube_rag(API_KEY, DATA_FILE, OUTPUT_DIR)
        logger.info("Task 5 completed successfully. YouTube RAG stored in 'output/youtube_rag'.")
    except Exception as e:
        logger.error(f"Task 5 failed: {str(e)}")

    logger.info("===== TASK 6: HTML FINAL REPORT =====")
    try:
        copy_files_to_destination()
        htmlrun()
    except Exception as e:
        logger.error(f"Task 6 failed: {str(e)}")
# ===============================
# 3. Entry point
# ===============================
if __name__ == "__main__":
    run()