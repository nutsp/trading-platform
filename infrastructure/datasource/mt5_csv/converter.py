import pandas as pd


class MT5CsvConverter:
    DATE_COLUMN = "<DATE>"
    TIME_COLUMN = "<TIME>"

    def convert(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        if self.DATE_COLUMN not in raw_df.columns or self.TIME_COLUMN not in raw_df.columns:
            raise ValueError("MT5 CSV must contain <DATE> and <TIME> columns")

        result = raw_df.copy()
        result["time"] = pd.to_datetime(
            result[self.DATE_COLUMN] + " " + result[self.TIME_COLUMN],
            format="%Y.%m.%d %H:%M:%S",
        )

        result = result.rename(
            columns={
                "<OPEN>": "open",
                "<HIGH>": "high",
                "<LOW>": "low",
                "<CLOSE>": "close",
                "<TICKVOL>": "volume",
            }
        )

        return result[["time", "open", "high", "low", "close", "volume"]]
