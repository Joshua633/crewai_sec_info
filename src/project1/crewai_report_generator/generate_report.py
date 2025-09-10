import shutil
import os
from datetime import date, timedelta, datetime
import json
import re

# Define the destination directory once at the top for easy access
DESTINATION_DIR = r"C:\Users\Acer\OneDrive\Desktop\CrewAI\project1\src\project1\crewai_report_generator"


def copy_files_to_destination():
    """
    Copies specified files from a source directory to a destination directory.
    """
    source_dir = r"C:\Users\Acer\OneDrive\Desktop\CrewAI\project1\output"
    
    # Create the destination directory if it doesn't exist
    os.makedirs(DESTINATION_DIR, exist_ok=True)

    files_to_copy = [
        r"graph\daily_tradevalue.png",
        r"graph\weekly_tradevalue.png",
        r"result.txt",
        r"text\merged_analysis.json"
    ]

    for file_name in files_to_copy:
        source_path = os.path.join(source_dir, file_name)
        destination_path = os.path.join(DESTINATION_DIR, os.path.basename(file_name))
        
        try:
            # Copy the file
            shutil.copy2(source_path, destination_path)
            print(f"Successfully copied: {source_path} to {destination_path}")
        except FileNotFoundError:
            print(f"Error: The file {source_path} was not found.")
        except Exception as e:
            print(f"An error occurred while copying {source_path}: {e}")


def find_and_copy_latest_analysis_file():
    """
    Finds the most recent 'form4' analysis file from the last 7 days,
    copies it, and stores the filename in a variable.
    """
    source_dir = r"C:\Users\Acer\OneDrive\Desktop\CrewAI\project1\output\text"
    
    os.makedirs(DESTINATION_DIR, exist_ok=True)

    copied_filename = None
    
    for i in range(7):
        search_date = date.today() - timedelta(days=i)
        date_str = search_date.strftime("%Y-%m-%d")
        file_name = f"form4_{date_str}_enriched_analysis.json"
        source_path = os.path.join(source_dir, file_name)

        if os.path.exists(source_path):
            destination_path = os.path.join(DESTINATION_DIR, os.path.basename(source_path))
            try:
                shutil.copy2(source_path, destination_path)
                print(f"Successfully copied: {source_path} to {destination_path}")
                copied_filename = os.path.basename(source_path)  # Store the filename
                break
            except Exception as e:
                print(f"An error occurred while copying {source_path}: {e}")
                break

    if copied_filename:
        print(f"\nStored filename: {copied_filename}")
        return copied_filename
    else:
        print("No 'form4' analysis file found from the last 7 days.")
        return None


def read_json_file(filename):
    """Read and parse JSON file"""
    # Use the full path to the file in the destination directory
    filepath = os.path.join(DESTINATION_DIR, filename)
    try:
        with open(filepath, 'r', encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Error: File {filepath} not found.")
        return None
    except json.JSONDecodeError:
        print(f"Error: File {filepath} contains invalid JSON.")
        return None


def extract_video_data(text_content):
    """Extract video information from the text content"""
    sections = re.split(r'---\s+(.*?)\s+---', text_content)
    video_data = {}
    
    for i in range(1, len(sections), 2):
        section_name = sections[i]
        content = sections[i+1]
        
        # Extract video entries
        videos = []
        video_pattern = r'(\d+)\. Title: (.*?)\s+Description: (.*?)\s+URL: (.*?)\s+(?=\d+\.|Thoughtful queries|$)'
        matches = re.findall(video_pattern, content, re.DOTALL)
        
        for match in matches:
            videos.append({
                'number': match[0],
                'title': match[1].replace('&#39;', "'").replace('&amp;', '&'),
                'description': match[2].replace('&#39;', "'").replace('&amp;', '&'),
                'url': match[3]
            })
        
        video_data[section_name] = videos
    
    return video_data


def get_top_10_items(data_dict):
    """Get top 10 items from a dictionary sorted by value in descending order"""
    if not data_dict:
        return []
    
    # Convert to list of tuples and sort by value in descending order
    sorted_items = sorted(data_dict.items(), key=lambda x: x[1], reverse=True)
    
    # Return top 10
    return sorted_items[:10]


def generate_html_report(sample_data_24h, sample_data_1week, video_data):
    """Generate the HTML report"""
    # Get current date for the report
    current_date = datetime.now().strftime("%B %d, %Y")
    
    # Get top 10 data for each table
    top_10_shares_24h = get_top_10_items(sample_data_24h.get("Total Shares per Company", {}))
    top_10_trade_value_24h = get_top_10_items(sample_data_24h.get("Total Trade Value per Company", {}))
    top_10_shares_1week = get_top_10_items(sample_data_1week.get("Total Shares per Company", {}))
    top_10_trade_value_1week = get_top_10_items(sample_data_1week.get("Total Trade Value per Company", {}))
    
    # Start building the HTML content
    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SEC Analysis Report</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }}
        
        body {{
            background-color: #f5f8fa;
            color: #333;
            line-height: 1.6;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            border-radius: 10px;
            box-shadow: 0 0 20px rgba(0, 0, 0, 0.1);
            overflow: hidden;
        }}
        
        header {{
            background: linear-gradient(135deg, #1a4b8c, #2c3e50);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        
        .logo {{
            display: flex;
            align-items: center;
            justify-content: center;
            margin-bottom: 20px;
        }}
        
        .logo i {{
            font-size: 36px;
            margin-right: 15px;
        }}
        
        h1 {{
            font-size: 2.5rem;
            margin-bottom: 10px;
        }}
        
        .subtitle {{
            font-size: 1.2rem;
            opacity: 0.9;
        }}
        
        .report-info {{
            display: flex;
            justify-content: space-between;
            background-color: #e8eff5;
            padding: 15px 30px;
            font-size: 0.9rem;
        }}
        
        .content {{
            padding: 30px;
        }}
        
        .section {{
            margin-bottom: 40px;
            padding: 20px;
            background-color: #f9f9f9;
            border-radius: 8px;
            border-left: 4px solid #1a4b8c;
        }}
        
        .section-title {{
            color: #1a4b8c;
            margin-bottom: 20px;
            font-size: 1.5rem;
            display: flex;
            align-items: center;
        }}
        
        .section-title i {{
            margin-right: 10px;
        }}
        
        .data-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        
        .data-table th, .data-table td {{
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        
        .data-table th {{
            background-color: #1a4b8c;
            color: white;
        }}
        
        .data-table tr:nth-child(even) {{
            background-color: #f2f2f2;
        }}
        
        .data-table tr:hover {{
            background-color: #e6f0ff;
        }}
        
        .chart-container {{
            display: flex;
            justify-content: space-around;
            margin: 30px 0;
            flex-wrap: wrap;
        }}
        
        .chart {{
            width: 45%;
            min-width: 300px;
            margin: 10px;
            background: white;
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
        }}
        
        .chart img {{
            width: 100%;
            border-radius: 5px;
        }}
        
        .chart-title {{
            text-align: center;
            margin-bottom: 10px;
            font-weight: bold;
            color: #1a4b8c;
        }}
        
        .video-container {{
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            margin: 20px 0;
        }}
        
        .video-card {{
            flex: 1;
            min-width: 300px;
            background: white;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
        }}
        
        .video-placeholder {{
            position: relative;
            width: 100%;
            height: 0;
            padding-bottom: 56.25%; /* 16:9 aspect ratio */
            background-color: #eee;
        }}
        
        .video-placeholder iframe {{
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            border: none;
        }}
        
        .video-info {{
            padding: 15px;
        }}
        
        .video-title {{
            font-weight: bold;
            margin-bottom: 8px;
            color: #1a4b8c;
        }}
        
        .video-description {{
            font-size: 0.9rem;
            color: #666;
        }}
        
        .footer {{
            text-align: center;
            padding: 20px;
            background-color: #1a4b8c;
            color: white;
            font-size: 0.9rem;
        }}
        
        .time-period {{
            background-color: #e74c3c;
            color: white;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.8rem;
            margin-left: 10px;
        }}
        
        .table-note {{
            font-style: italic;
            color: #666;
            margin-top: 5px;
            font-size: 0.9rem;
        }}
        
        @media (max-width: 768px) {{
            .chart {{
                width: 100%;
            }}
            
            .video-card {{
                min-width: 100%;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="logo">
                <i class="fas fa-chart-line"></i>
                <h1>SEC Analysis Report</h1>
            </div>
            <p class="subtitle">Comprehensive Insider Trading Analysis & Market Insights</p>
        </header>
        
        <div class="report-info">
            <div>Report Date: {current_date}</div>
            <div>Confidential: For Internal Use Only</div>
        </div>
        
        <div class="content">
            <div class="section">
                <h2 class="section-title"><i class="fas fa-building"></i> Executive Summary</h2>
                <p>This report provides a comprehensive analysis of recent insider trading activities across multiple companies. 
                The data reveals significant trading patterns that may indicate executive sentiment about company performance.</p>
                
                <p>Key findings include unusual trading volumes in several technology companies and notable sell-offs in 
                the consumer goods sector. These activities are further analyzed in the context of recent market events 
                and earnings reports.</p>
            </div>
            
            <div class="section">
                <h2 class="section-title"><i class="fas fa-table"></i> Trading Data Analysis</h2>
                
                <h3>Total Shares per Company <span class="time-period">Last 24 Hours</span></h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Rank</th>
                            <th>Company</th>
                            <th>Shares</th>
                        </tr>
                    </thead>
                    <tbody>
"""
    
    # Add top 10 data from sample.json (24h)
    for rank, (company, shares) in enumerate(top_10_shares_24h, 1):
        html_content += f"""
                        <tr>
                            <td>{rank}</td>
                            <td>{company}</td>
                            <td>{shares}</td>
                        </tr>
"""
    
    html_content += """
                    </tbody>
                </table>
                <p class="table-note">Showing top 10 companies by share volume</p>
                
                <h3>Total Trade Value per Company <span class="time-period">Last 24 Hours</span></h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Rank</th>
                            <th>Company</th>
                            <th>Trade Value ($)</th>
                        </tr>
                    </thead>
                    <tbody>
"""
    
    # Add top 10 trade value data (24h)
    for rank, (company, value) in enumerate(top_10_trade_value_24h, 1):
        html_content += f"""
                        <tr>
                            <td>{rank}</td>
                            <td>{company}</td>
                            <td>{value:,.2f}</td>
                        </tr>
"""
    
    html_content += """
                    </tbody>
                </table>
                <p class="table-note">Showing top 10 companies by trade value</p>
                
                <h3>Total Shares per Company <span class="time-period">Last 1 Week</span></h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Rank</th>
                            <th>Company</th>
                            <th>Shares</th>
                        </tr>
                    </thead>
                    <tbody>
"""
    
    # Add top 10 data from sample2.json (1 week)
    for rank, (company, shares) in enumerate(top_10_shares_1week, 1):
        html_content += f"""
                        <tr>
                            <td>{rank}</td>
                            <td>{company}</td>
                            <td>{shares}</td>
                        </tr>
"""
    
    html_content += """
                    </tbody>
                </table>
                <p class="table-note">Showing top 10 companies by share volume</p>
                
                <h3>Total Trade Value per Company <span class="time-period">Last 1 Week</span></h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Rank</th>
                            <th>Company</th>
                            <th>Trade Value ($)</th>
                        </tr>
                    </thead>
                    <tbody>
"""
    
    # Add top 10 trade value data (1 week)
    for rank, (company, value) in enumerate(top_10_trade_value_1week, 1):
        html_content += f"""
                        <tr>
                            <td>{rank}</td>
                            <td>{company}</td>
                            <td>{value:,.2f}</td>
                        </tr>
"""
    
    html_content += """
                    </tbody>
                </table>
                <p class="table-note">Showing top 10 companies by trade value</p>
            </div>
            
            <div class="section">
                <h2 class="section-title"><i class="fas fa-chart-bar"></i> Trading Charts</h2>
                <div class="chart-container">
                    <div class="chart">
                        <div class="chart-title">Daily Trade Value <span class="time-period">Last 24 Hours</span></div>
                        <img src="daily_tradevalue.png" alt="Daily Trade Value Chart">
                    </div>
                    <div class="chart">
                        <div class="chart-title">Weekly Trade Value <span class="time-period">Last 1 Week</span></div>
                        <img src="weekly_tradevalue.png" alt="Weekly Trade Value Chart">
                    </div>
                </div>
            </div>
            
            <div class="section">
                <h2 class="section-title"><i class="fas fa-exclamation-triangle"></i> Risk & Compliance Signals</h2>
"""
    
    # Add risk and compliance data (using 24h data)
    if sample_data_24h and "Risk & Compliance Signals" in sample_data_24h:
        risk_data = sample_data_24h["Risk & Compliance Signals"]
        
        if "Unusual Trades" in risk_data:
            html_content += """
                <h3>Unusual Trades <span class="time-period">Last 24 Hours</span></h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Insider</th>
                            <th>Shares</th>
                            <th>Trade Type</th>
                        </tr>
                    </thead>
                    <tbody>
"""
            # Show only top 10 unusual trades
            for trade in risk_data["Unusual Trades"][:10]:
                html_content += f"""
                        <tr>
                            <td>{trade['Insider']}</td>
                            <td>{trade['Shares']}</td>
                            <td>{trade['Trade Type']}</td>
                        </tr>
"""
            html_content += """
                    </tbody>
                </table>
                <p class="table-note">Showing top 10 unusual trades</p>
"""
    
    html_content += """
            </div>
            
            <div class="section">
                <h2 class="section-title"><i class="fab fa-youtube"></i> Market Insights & Analysis</h2>
                <p>The following videos provide additional context and analysis related to recent market activities and company performance:</p>
"""
    
    # Add video sections
    for section_name, videos in video_data.items():
        html_content += f"""
                <h3>{section_name}</h3>
                <div class="video-container">
"""
        # Add top 2 videos for each section
        for video in videos[:2]:
            # Extract YouTube video ID from URL
            video_id = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11}).*', video['url'])
            if video_id:
                video_id = video_id.group(1)
            else:
                video_id = ""
                
            html_content += f"""
                    <div class="video-card">
                        <div class="video-placeholder">
                            <iframe src="https://www.youtube.com/embed/{video_id}" 
                                        frameborder="0" 
                                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" 
                                        allowfullscreen>
                            </iframe>
                        </div>
                        <div class="video-info">
                            <div class="video-title">{video['title']}</div>
                            <div class="video-description">{video['description'][:100]}...</div>
                        </div>
                    </div>
"""
    
    html_content += """
                </div>
"""
    
    html_content += """
            </div>
        </div>
        
        <div class="footer">
            <p>SEC Analysis Report • Generated on {current_date} • Confidential</p>
            <p>This report is for informational purposes only and does not constitute financial advice.</p>
        </div>
    </div>
</body>
</html>
""".format(current_date=current_date)
    
    return html_content


def htmlrun():
    latest_file_name = find_and_copy_latest_analysis_file()
    if not latest_file_name:
        print("Could not find and copy the latest analysis file. Exiting.")
        return

    # Read the latest 'form4' JSON file
    sample_data_24h = read_json_file(latest_file_name)
    
    # Read the 'merged_analysis' JSON file
    sample_data_1week = read_json_file("merged_analysis.json")
    
    # Read the 'result.txt' file
    text_content = ""
    result_path = os.path.join(DESTINATION_DIR, "result.txt")
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    
    for encoding in encodings:
        try:
            with open(result_path, "r", encoding=encoding) as file:
                text_content = file.read()
            print(f"Successfully read result.txt with {encoding} encoding")
            break
        except UnicodeDecodeError:
            print(f"Failed to read with {encoding} encoding, trying next...")
            continue
        except FileNotFoundError:
            print(f"Error: File {result_path} not found.")
            return
    
    if not text_content:
        print("Error: Could not read result.txt with any encoding")
        return
    
    # Extract video data from the text content
    video_data = extract_video_data(text_content)
    
    # Generate the HTML report
    html_report = generate_html_report(sample_data_24h, sample_data_1week, video_data)
    
    # Write the HTML report to a file
    html_report_path = os.path.join(DESTINATION_DIR, "sec_analysis_report.html")
    with open(html_report_path, "w", encoding='utf-8') as file:
        file.write(html_report)
    
    print(f"SEC Analysis Report generated successfully: {html_report_path}")
    
    # Open the report in the default web browser
    try:
        import webbrowser
        webbrowser.open(html_report_path)
    except:
        print("Could not open the report in a web browser automatically.")
