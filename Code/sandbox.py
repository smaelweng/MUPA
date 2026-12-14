from dataset import Dataset
import json
import pandas as pd 

legacy = r"C:\Users\samue\OneDrive\Desktop\Python Projects\261208 M365 UAL Parser\Code\Sample_Data\UAL_legacy_layout_sample.csv"
current = r"C:\Users\samue\OneDrive\Desktop\Python Projects\261208 M365 UAL Parser\Code\Sample_Data\UAL_fabrikamlogistics_2026-11-09_to_2026-11-29.csv"
ds = Dataset(current)

ds.load_file()
ds.parse()
# print(len(ds.parsed))
ds.detect_dups()
# print(ds.duplicates)
ds.dedup()
ds.flatten_cells()

ds.parsed.to_excel("test_out.xlsx", sheet_name="test_results", index = False)

# ds.dedup()
# print(len(ds.parsed))
# print(ds.parsed.columns.to_list())
# df = ds.parsed
# df.to_csv("./test.csv")


# TO DO:
# Look into the Folders column - Seems to be structured differently
