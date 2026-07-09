import os
import pandas as pd
from src.cleaner import DataCleaner


class ExcelParser:

    def __init__(self, data_folder="data"):
        self.data_folder = data_folder

    def get_excel_files(self):
        return [
            os.path.join(self.data_folder, file)
            for file in os.listdir(self.data_folder)
            if file.endswith(".xlsx")
        ]

    def read_all_files(self):

        projects = {}

        for file in self.get_excel_files():

            print("\n" + "=" * 80)
            print(f"FILE : {os.path.basename(file)}")
            print("=" * 80)

            excel = pd.ExcelFile(file)

            sheets = {}

            for sheet in excel.sheet_names:

                df = pd.read_excel(file, sheet_name=sheet)

                cleaner = DataCleaner()
                df = cleaner.clean_dataframe(df)

                sheets[sheet] = df

                print(f"\nSheet : {sheet}")

                print(f"Rows : {df.shape[0]}")

                print(f"Columns : {df.shape[1]}")

                print("\nColumn Names")

                for col in df.columns:
                    print("-", col)

            projects[file] = sheets

        return projects