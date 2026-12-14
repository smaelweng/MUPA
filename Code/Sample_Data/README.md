# Fake Microsoft 365 Unified Audit Log (UAL) dataset

Everything here is synthetic. The tenant (`fabrikamlogistics.com`), people, GUIDs, SIDs and IPs are invented. The IPs come from the documentation ranges (`203.0.113.0/24`, `198.51.100.0/24`, `192.0.2.0/24`, `2001:db8::/32`), so they will never match a real host. The consumer domains (gmail.com, yahoo.com, hotmail.com, outlook.com) are real domain names, but every mailbox on them is made up.

## Files

| File | What it is |
|---|---|
| `UAL_fabrikamlogistics_2026-11-09_to_2026-11-29.csv` | Main export: 1,000 rows, 9 to 29 Nov 2026 (UTC), current Purview "Audit (new search)" layout |
| `UAL_legacy_layout_sample.csv` | The first 150 rows again, in the older 4-column layout, so you can test that your parser handles both layouts |

### Columns (main file)
`RecordId, CreationDate, RecordType, Operation, UserId, AuditData, AssociatedAdminUnits, AssociatedAdminUnitsNames`

### Columns (legacy file)
`CreationDate, UserIds, Operations, AuditData`

## The storylines to find (spoilers, so stop here if you want to hunt blind)

<details><summary>Show the answers</summary>

**A. Password spray, then account takeover and BEC (Priya Raman, Finance)**
- 17 Nov, 14:02 to 14:22 UTC: `UserLoginFailed` against 6 users from `192.0.2.x` (errors 50126, 50053, and 50034 for a nonexistent `finance@` account).
- 14:31: `UserLoggedIn` for priya.raman from `192.0.2.66` on an unmanaged Linux/Chrome device.
- 14:35: `Update user.` registers a new authenticator app ("Pixel 6a"). The new value is a JSON string inside the JSON.
- 14:40: `Consent to application.` for "Mail Sync Pro" (Mail.ReadWrite, Mail.Send).
- 14:52: `New-InboxRule` named `..` that moves mail containing invoice/payment/bank keywords to RSS Feeds and marks it as read.
- 14:55: `Set-Mailbox` forwards her mail to `priya.raman.payments@outlook.com`.
- 15:00 to 15:24: bulk `MailItemsAccessed` (Sync/Bind, multiple folders, one throttled) plus `FileDownloaded` of *Vendor Master List.xlsx* from the attacker IP.
- 18 Nov, 15:10: `Send` with the subject "Updated remittance details – Invoice #INV-20431", then `MoveToDeletedItems`, `SoftDelete` and `HardDelete` to cover the attacker's tracks.
- 19 Nov, 16:02: the attacker returns over IPv6 `2001:db8:4f2a::17`.
- 20 Nov, about 01:20: IT (José Álvarez) removes the rule, clears the forwarding, resets the password and removes the app's permission.

**B. A departing salesperson exfiltrates data (Daniel Okafor, Sales)**
- 24 and 25 Nov, after 13:40 UTC (about 21:40 in UTC+8): 72 `FileDownloaded` from SalesHub (73 rows, because one is the duplicate record) to an unmanaged Mac (`IsManagedDevice: false`, `DeviceDisplayName: null`), from home IP `198.51.100.77`.
- 25 Nov: `SharingInvitationCreated` for the Contracts folder to `dan.okafor88@gmail.com`, plus `AnonymousLinkCreated` on the pricing file.
- 26 Nov: 12 × `FileSyncDownloadedFull` (OneDrive sync client), `FileUploaded` to his own OneDrive, a Teams `MessageSent` to `dan_okafor@yahoo.com`, and a `CopilotInteraction` that read the customer and pricing files.
- 27 Nov: IT runs `Disable account.`

**Red herrings (benign external activity)**
- 12 Nov: HR chats in Teams with a job candidate who is a guest on hotmail.com.
- 13 Nov: Finance shares an audit folder with an external auditor domain.
- Some users sign in from personal iPhones (unmanaged) during normal hours.

</details>

## Edge cases your parser will meet

- **UTF-8 with BOM.** If you open the file without `utf-8-sig`, the first header comes out as `﻿RecordId`.
- **Every field quoted, quotes doubled.** In the main file, JSON quotes appear in the CSV as `""`. The legacy file quotes only where it needs to.
- **Lists of dicts, three shapes:**
  - `{Name, Value}`: `ExtendedProperties`, `DeviceProperties`, `Parameters`, `OperationProperties`
  - `{Name, NewValue, OldValue}`: `ModifiedProperties`
  - `{Key, Value}`: Teams `ExtraProperties`
- **Deep nesting.** `Folders[].FolderItems[]` (a list inside a list), `AffectedItems[].ParentFolder{}`, `CopilotEventData{}.AccessedResources[]`, `Item{}.ParentFolder{}`, `AppAccessContext{}`, `ParticipantInfo{}`.
- **Lists of plain values.** `ParticipantInfo.ParticipatingDomains`, which is sometimes empty.
- **Empty lists.** `ModifiedProperties: []`, `ArtifactsShared: []`, `Contexts: []`.
- **Nulls.** `DeviceDisplayName`, `BrowserName`, `ListItemUniqueId`, `DestFolder`, `SensitivityLabelId`, and a `Parameters` entry with `"Value": null`.
- **Empty strings.** For example `ClientIP: ""`, `ResultStatus: ""` and `Attachments: ""`.
- **JSON stored as a string inside JSON.** Look in `ModifiedProperties[].NewValue` and `ExtendedProperties[].Value` (`additionalDetails`).
- **Messy text values.** XML-like strings in `EventData` (`<Type>Edit</Type>…`) and bracket soup in `ConsentAction.Permissions`.
- **Unicode.** Zoë Müller, José Álvarez, Søren Lindqvist, 李伟, a Chinese filename, an emoji subject, and en/em dashes.
- **Commas and quotes inside values.** `Proposal - "Project Seahorse".docx`, `Customer contract 0001, signed.pdf`, `Harbour, Lim & Co`.
- **An escaped newline (`\n`) in a JSON value.** It sits in a Send subject. It becomes a real line break only after `json.loads`.
- **Inconsistent types.**
  - Booleans: `IsManagedDevice: false` is a real boolean, while `IsCompliantAndManaged: "False"` and `MarkAsRead: "True"` are strings.
  - `ErrorNumber: "50126"` is a string. `RecordType: 6` is an integer.
  - `ResultStatus` can be `Succeeded`, `Success`, `Failed`, `True` or `""`.
- **Different keys for each workload.** Columns appear and disappear between rows: `ClientIP` and `ClientIPAddress`, `UserId` and `MailboxOwnerUPN`.
- **IP formats.**
  - `ClientIP` carries a port in ExchangeAdmin rows (`203.0.113.10:51234`).
  - The attacker's second visit uses IPv6 (`2001:db8:4f2a::17`).
  - Some `ClientIP` values are blank.
- **Timestamps in two formats.**
  - The CSV column `CreationDate` has 7-digit fractional seconds and a `Z` (`2026-11-17T14:31:47.0000000Z`).
  - `AuditData.CreationTime` has no timezone marker (`2026-11-17T14:31:47`), but it is still UTC.
  - The legacy file uses `2026-11-17 14:31:47`.
- **Non-human user IDs.** `SHAREPOINT\system`, `NT AUTHORITY\SYSTEM (Microsoft.Exchange.ServiceHost)`, and guest UPNs like `…_hotmail.com#EXT#@…onmicrosoft.com`.
- **One exact duplicate record**, with the same RecordId. Real UAL exports do contain duplicates.
- **Roughly newest-first order with a few rows out of sequence**, so sort the rows yourself.
- **AssociatedAdminUnits** is blank on almost every row and filled on one.
- **Large cells.** Some `MailItemsAccessed` AuditData values run to tens of KB. Excel's limit is 32,767 characters per cell, which is something to think about for your output.

## Guessed or simplified formats

These are my best guesses. Check them against a real export before relying on them.

- **Column set and order of the new-search export.** The 8 columns come from Microsoft's export docs ([Export, configure, and view audit log records](https://learn.microsoft.com/purview/audit-log-export-records)), but the exact order is my guess.
- **`RecordType` column contents.** I put the type *name* (for example `SharePointFileOperation`) in the CSV column and the *number* in `AuditData.RecordType`. Real exports may differ.
- **`CreationDate` format.** The 7-digit fraction plus `Z` is a guess, and so is the legacy file's space-separated format.
- **Every field quoted, and the BOM.** I believe exports work this way but have not confirmed it.
- **`ResultStatus` values per workload, `UserKey` formats and `OriginatingServer` strings** are plausible but simplified.
- **The `ExtendedProperties` and `DeviceProperties` field sets** are realistic but trimmed. `IsCompliantAndManaged` appears on unmanaged devices too, which is not always the case in real data.
- **`CopilotInteraction` (RecordType 261)** is loosely modelled on Microsoft's documented schema.
- **`ConsentAction.Permissions` text and the `Folders`/`FolderItems` shape** are modelled on real samples, not copied from them.
- **IPs carry no geolocation.** Real UAL also lacks geo for most workloads, so you would enrich IPs yourself.
- **`Send` events carry no recipient addresses.** That matches real UAL, where recipients come from message trace, not the UAL. External domains therefore show up through forwarding rules, sharing, Teams members and guest UPNs.
