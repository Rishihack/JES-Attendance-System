import os
import pandas as pd
import glob
from datetime import datetime

def generate_monthly_report():
    print("="*50)
    print(" 📊 JES ELITE - MONTHLY ATTENDANCE GENERATOR")
    print("="*50)

    record_dir = "Attendance_Records"
    
    if not os.path.exists(record_dir):
        print("❌ ERROR: No 'Attendance_Records' folder found!")
        return

    # 1. Find all daily LogBook excel files
    all_files = glob.glob(os.path.join(record_dir, "LogBook_*.xlsx"))
    
    if not all_files:
        print("❌ ERROR: No daily log files found to merge.")
        return

    print(f"📂 Found {len(all_files)} daily record files. Merging...")

    # 2. Read all files into one giant master list
    df_list = []
    for file in all_files:
        try:
            # Force Name to be string to prevent the 1068 integer bug!
            df = pd.read_excel(file, dtype={'Name': str, 'Date': str})
            df_list.append(df)
        except Exception as e:
            print(f"⚠️ Could not read {file}: {e}")

    if not df_list:
        return

    master_df = pd.concat(df_list, ignore_index=True)

    # 3. Create a professional grid (Rows = Name, Columns = Date)
    print("⚙️ Calculating attendance grid...")
    pivot_df = master_df.pivot_table(
        index='Name', 
        columns='Date', 
        values='Status', 
        aggfunc='first' # Grabs the text status
    )

    # 4. Fill completely empty days with "ABSENT"
    pivot_df = pivot_df.fillna("ABSENT")

    # 5. Calculate Total Days Present
    # This counts how many days they got COMPLETE, LATE, or PARTIAL
    def count_present(row):
        return sum((row == 'COMPLETE') | (row == 'LATE') | (row == 'PARTIAL'))
        
    pivot_df['Total_Days_Present'] = pivot_df.apply(count_present, axis=1)

    # 6. Save the final Master File
    current_month = datetime.now().strftime("%B_%Y")
    output_filename = f"Master_Report_{current_month}.xlsx"
    
    pivot_df.to_excel(output_filename)
    print(f"\n🎉 SUCCESS! Master report saved as: {output_filename}")
    print("Open this file to see the full grid of every student's attendance!")

if __name__ == "__main__":
    generate_monthly_report()