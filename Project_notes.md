MUPA = M365 UAL Parser and Analyser
======
**08.12.26**
TUI libraries: 
- Textual 
- Questionary (probably this)

Program flow: 
Load --> Parse --> Flatten --> Enrich --> Export 

Functions: 
- Basic summary report:
	- Date range of the UAL
	- The user IDs inside
	- Hash of input file
- LocalTime Creator (add in local time column next to UTC column)
- Date range selector (select a date range for simple analysis)
- Lists all the operations where an external email domain is detected (e.g. gmail, yahoo, Hotmail, etc) 
- Suspicious operations flag 
	- Lists all the operations where the user signs in with a non-managed device 
	- Lists all the operations where the user downloads files to a non-managed device 
	- Sign-in failures
	- Sharing activity summary
- For a selected date range, produce a chart counting the number of FileDownloaded operations (or other specified operation(s)) in a day. Perhaps be able to export this data into a csv.
- Per user timeline? 
	- TUI to show all UserIDs in UAL for user to select for output
	- Separates the UALs into different sheets
- Column presets (choose which columns to present in output; can include dropping all empty columns) --> Consider being able to ingest a csv/json to load presets.
- Persistence?