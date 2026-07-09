import pandas as pd


class DataCleaner:

    def clean_dataframe(self, df):

        # Remove empty rows
        df = df.dropna(how="all")

        # Remove duplicate rows
        df = df.drop_duplicates()

        # Replace #UNPARSEABLE with None
        df = df.replace("#UNPARSEABLE", pd.NA)

        # Convert date columns
        date_columns = [
            "Start Date",
            "End Date",
            "Baseline Start",
            "Baseline Finish",
            "Start",
            "Finish",
        ]

        for col in date_columns:

            if col in df.columns:

                df[col] = pd.to_datetime(df[col], errors="coerce")

        # Convert percentage column

        if "% Complete" in df.columns:

            df["% Complete"] = pd.to_numeric(
                df["% Complete"],
                errors="coerce"
            )

        # Fill missing text

        text_columns = [
            "Status",
            "Priority",
            "Comments",
            "Status Comment",
            "Owner",
            "Assigned To"
        ]

        for col in text_columns:

            if col in df.columns:

                df[col] = df[col].fillna("Unknown")

        return df