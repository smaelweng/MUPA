import pandas as pd
import hashlib
import json
import os

class Dataset:

    def __init__(self, path):
        self.path = path    # Path of raw file
        self.raw = None
        self.parsed = None 
        self.hash = None
        self.df = None
        self.layout = None
        self.errors = []
        self.duplicates = None

    def load_file(self):
        '''
        Loads the UAL CSV into a dataframe via Pandas
        Converts legacy UAL terms into current ones; sets layout info to "Current" or "Legacy"
        Raises a ValueError if the file is not a UAL.
        '''
        self.raw = pd.read_csv(self.path, encoding = "utf-8-sig", dtype=str)
        if "Operation" in self.raw.columns:
            self.layout = "current"
        elif "Operations" in self.raw.columns:
            self.layout = "legacy"
            self.raw = self.raw.rename(columns=
                                       {"Operations": "Operation",
                                        "UserIds": "UserId",
                                        })
        else:
            raise ValueError(f"Unrecognised UAL layout: {list(self.raw.columns)}")

    def hash_file(self):    # Move to Analyser?
        '''
        Hashes the raw UAL file.
        Returns: MD5 and SHA256 hash of the file. (Tuple)
        '''
        with open(self.path, "rb") as file:
            raw_ual = file.read()
            
        md5 = hashlib.md5(raw_ual).hexdigest()
        sha256 = hashlib.sha256(raw_ual).hexdigest()

        return (md5,sha256)

    def parse(self):
        '''
        Parses the AuditData portion of "self.raw".
        Converts string into a dictionary, then normalizes it. 
        Produces "self.parsed".
        '''
        results = {}
        for idx, text in self.raw["AuditData"].items(): # Convert the string into a dict
            try:
                if pd.isna(text):
                    text = "{}" # If empty row, stores an empty dict
                results[idx] = json.loads(text) # Embeds the converted dict in another dict
            except json.JSONDecodeError as error: 
                self.errors.append((idx,str(error)))
                results[idx] = {} # If error, stores an empty dict

        data = list(results.values()) 
        normalized = pd.json_normalize(data) # Normalizes AuditData (Extracts the JSON into columns)
        self.parsed = pd.concat([self.raw.copy(), normalized], axis=1) # Combine the fully parsed and normalized DF to the original
        self.parsed = self.parsed.drop(columns=['AuditData'])

    def detect_dups(self):
        '''
        Checks the parsed UAL for duplicates and stores it in "self.duplicates"
        User will check this list before using the dedup function.
        '''
        if self.layout == "current":
            key_col = "RecordId"
        elif self.layout == "legacy":
            key_col = "Id"
        mask = self.parsed.duplicated(subset=key_col, keep=False)
        self.duplicates = self.parsed[mask] # Storing duplcated rows for comparison

    def dedup(self):
        '''
        Takes in "self.parsed" for deduplication. 
        Uses "self.layout" to determine which column to dedup on.
        '''
        if self.layout == "current":
            id = "RecordId"
        elif self.layout == "legacy":
            id = "Id"
        self.parsed = self.parsed.drop_duplicates(subset=id, keep="first") # Drops duplicated rows, keeps the first row only

    def _flatten(self, content, depth=0):
        '''
        Takes in a single cell that contains a nested list/dict.
        Flattens it into a string to be stored within the same cell.
        Recurses on nested lists/dicts.
        '''
        indent = "  " * depth
        lines = []
        if isinstance(content, dict): # For nested/bare dicts
            for key, value in content.items():
                if isinstance(value, (dict, list)):
                    lines.append(f"{indent}{key} :")
                    lines.append(self._flatten(value, depth+1)) # Recurse one level down and append the result to the list
                else: 
                    lines.append(f"{indent}{key} : {value}") 

        elif isinstance(content, list): # For nested/bare lists 
            for item in content:
                if isinstance(item, dict): # Dict within a list
                    if set(item) == {"Name", "Value"}:    # Special case of dict (e.g. [{"Name":"OS", "Value":"Ios"}, {...}])
                        lines.append(f"{indent}{item['Name']} : {item['Value']}")
                    elif all(not isinstance(value, (dict, list)) for value in item.values()): # If contents of the dict is not a list or dict
                            sub_line = [f"{key} : {value}" for key, value in item.items()]
                            lines.append(indent + " | ".join(sub_line))
                    else:
                        lines.append(self._flatten(item, depth)) # 
                else:  
                    lines.append(f"{indent}{item}") 
        else:
            lines.append(f"{indent}{content}")

        joined_lines = "\n".join(lines) # Join the list of strings with \n
        return joined_lines


    def flatten_cells(self):
        cols_to_flatten = []
        for column in self.parsed.columns:
            col_check = self.parsed[column].dropna()
            if any(isinstance(cell, (dict, list)) for cell in col_check):
                cols_to_flatten.append(column)

        self.parsed[cols_to_flatten] = self.parsed[cols_to_flatten].map(self._flatten, na_action="ignore")
